"""
Spendly Expense Tracker - Application Factory.

Enterprise-grade Flask application with:
- Configuration management (environment-aware)
- Structured logging with correlation IDs
- CSRF protection, rate limiting, JWT auth
- Security headers and session hardening
- Health check and monitoring endpoints
- Blueprint-based modular architecture

Usage:
    from app import create_app
    app = create_app()

    # Or via flask CLI
    flask --app app run
"""

import sentry_sdk
from flask import Flask, redirect, render_template, request

from config import get_config
from extensions import cors, csrf, jwt, limiter


def create_app(config_class_override=None) -> Flask:
    """
    Application factory. Creates and configures the Flask application.

    Args:
        config_class_override: Optional config class to use instead of
            resolving from FLASK_ENV (used by tests).

    Returns:
        Flask: Configured application instance
    """
    config_class = config_class_override or get_config()
    app = Flask(__name__)
    app.config.from_object(config_class)

    # ------------------------------------------------------------------
    # Extension initialization
    # ------------------------------------------------------------------
    csrf.init_app(app)
    jwt.init_app(app)

    # Configure rate limiter storage from config
    if app.config.get("RATELIMIT_STORAGE_URL"):
        limiter.storage_uri = app.config["RATELIMIT_STORAGE_URL"]
    limiter.enabled = app.config.get("RATELIMIT_ENABLED", True)
    limiter.init_app(app)

    # ------------------------------------------------------------------
    # Database initialization
    # ------------------------------------------------------------------
    from database.session import init_app_db

    init_app_db(app)

    # ------------------------------------------------------------------
    # Logging & monitoring
    # ------------------------------------------------------------------
    from logging_config import init_request_logging, setup_logging

    setup_logging(app)
    init_request_logging(app)

    # Sentry error tracking
    if app.config.get("SENTRY_DSN"):
        sentry_sdk.init(
            dsn=app.config["SENTRY_DSN"],
            environment=app.config["FLASK_ENV"],
            traces_sample_rate=0.25,
            profiles_sample_rate=0.10,
        )

    # Prometheus metrics
    if app.config.get("PROMETHEUS_ENABLED"):
        from prometheus_flask_exporter import PrometheusMetrics

        metrics = PrometheusMetrics(app)
        metrics.info("app_info", "Spendly expense tracker", version="1.0.0")

    # ------------------------------------------------------------------
    # Security middleware
    # ------------------------------------------------------------------
    register_security_headers(app)

    # ------------------------------------------------------------------
    # Error handlers
    # ------------------------------------------------------------------
    from exceptions import register_error_handlers

    register_error_handlers(app)

    # ------------------------------------------------------------------
    # Blueprints
    # ------------------------------------------------------------------
    from blueprints.api import api_bp
    from blueprints.auth import auth_bp
    from blueprints.expenses import expenses_bp
    from blueprints.profile import profile_bp
    from health import health_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(expenses_bp)
    app.register_blueprint(api_bp)

    # CORS for the REST API (/api/*). The blueprint-scoped CORS in
    # blueprints/api/__init__.py also applies; this keeps the global
    # ``cors`` extension wired to the same resource pattern.
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})

    # ------------------------------------------------------------------
    # Public routes
    # ------------------------------------------------------------------

    @app.route("/")
    def landing():
        return render_template("landing.html")

    @app.route("/terms")
    def terms():
        return render_template("terms.html")

    @app.route("/privacy")
    def privacy():
        return render_template("privacy.html")

    # ------------------------------------------------------------------
    # Error pages
    # ------------------------------------------------------------------

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith("/api/"):
            return {"error": "Resource not found"}, 404
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.exception("Internal server error")
        if request.path.startswith("/api/"):
            return {"error": "Internal server error"}, 500
        return render_template("500.html"), 500

    # ------------------------------------------------------------------
    # Context processors
    # ------------------------------------------------------------------

    @app.context_processor
    def inject_globals():
        """Inject global variables into all templates."""
        from flask import session

        name = session.get("name", "")
        # Compute initials like the User model (first letter of first + last word)
        parts = [p for p in name.split() if p]
        initials = ""
        if parts:
            initials = (parts[0][0] + (parts[-1][0] if len(parts) > 1 else ""))[:2].upper()

        return {
            "current_user_name": name,
            "current_user_email": session.get("email", ""),
            "current_user_initials": initials or "?",
            "current_user_first_name": parts[0] if parts else "",
            "is_authenticated": "user_id" in session,
            "app_version": "1.0.0",
        }

    app.logger.info("Spendly application initialized", extra={"env": app.config["FLASK_ENV"]})
    return app


def register_security_headers(app: Flask) -> None:
    """
    Register security headers middleware for all responses.

    Implements security best practices:
    - Content-Security-Policy (CSP)
    - X-Content-Type-Options
    - X-Frame-Options
    - Referrer-Policy
    - Permissions-Policy
    - HSTS (when HTTPS)
    """

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' data: https:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            # 'unsafe-eval' is required by the Tailwind Play CDN in dev
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' "
            "https://cdn.jsdelivr.net https://cdn.tailwindcss.com; "
            "connect-src 'self'"
        )

        # HTTP Strict Transport Security (only over HTTPS)
        if request.is_secure:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )

        # Cache-Control for API responses
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"

        return response

    @app.after_request
    def prevent_caching(response):
        """Prevent caching of authenticated pages."""
        from flask import session

        if "user_id" in session and not request.path.startswith("/static/"):
            response.headers.setdefault("Cache-Control", "no-store, no-cache")
        return response


# ------------------------------------------------------------------ #
# Module-level app for WSGI servers (gunicorn, uwsgi)                 #
# ------------------------------------------------------------------ #
app = create_app()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the Spendly development server")
    parser.add_argument("--port", "-p", type=int, default=app.config["PORT"])
    parser.add_argument("--host", type=str, default=app.config["HOST"])
    parser.add_argument("--no-debug", action="store_true")
    args = parser.parse_args()

    print(f"\n  🚀  Spendly running at http://{args.host}:{args.port}\n")
    app.run(
        host=args.host,
        port=args.port,
        debug=not args.no_debug and app.config["DEBUG"],
        use_reloader=True,
    )

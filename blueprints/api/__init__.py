"""
REST API blueprint package for Spendly.

Exposes JSON endpoints under ``/api`` backed by JWT authentication:

- /api/auth/*        token issuance, refresh, profile
- /api/expenses/*    expense CRUD with filtering & pagination
- /api/categories    active expense categories
- /api/budgets       budget CRUD

The API is CSRF-exempt (JWT tokens are used instead of session cookies)
and answers cross-origin requests from configured frontends via CORS.
"""
from flask import Blueprint, jsonify

from extensions import csrf, jwt

api_bp = Blueprint("api", __name__, url_prefix="/api")

# ------------------------------------------------------------------
# CORS for /api/* paths.
# Blueprint-scoped CORS keeps the headers limited to API routes while
# the global ``cors`` extension in extensions.py is also wired in
# app.py with the same resource pattern.
# ------------------------------------------------------------------
from flask_cors import CORS  # noqa: E402

CORS(api_bp)


# ------------------------------------------------------------------
# JWT error callbacks - keep the API error envelope consistent.
# These map flask-jwt-extended's default responses onto the standard
# {"error": ..., "details": ...} shape used across the API.
# ------------------------------------------------------------------

@jwt.unauthorized_loader
def _missing_token_callback(reason):
    """No JWT was found in the request."""
    return jsonify(
        {"error": "Authentication required", "details": {"reason": reason}}
    ), 401


@jwt.invalid_token_loader
def _invalid_token_callback(reason):
    """A JWT was present but invalid/unparseable."""
    return jsonify(
        {"error": "Invalid authentication token", "details": {"reason": reason}}
    ), 401


@jwt.expired_token_loader
def _expired_token_callback(_header, _payload):
    """The presented JWT has expired."""
    return jsonify({"error": "Authentication token has expired"}), 401


@jwt.revoked_token_loader
def _revoked_token_callback(_header, _payload):
    """The presented JWT has been revoked."""
    return jsonify({"error": "Authentication token has been revoked"}), 401


@jwt.needs_fresh_token_loader
def _fresh_token_required_callback(_header, _payload):
    """A fresh (recently issued) JWT is required."""
    return jsonify({"error": "A fresh authentication token is required"}), 401


# ------------------------------------------------------------------
# Sub-blueprints. Imported at the bottom of the package so the JWT
# callbacks and api_bp are fully defined before they are referenced.
# ------------------------------------------------------------------
from .auth import auth_api_bp  # noqa: E402
from .budgets import budgets_api_bp  # noqa: E402
from .categories import categories_api_bp  # noqa: E402
from .expenses import expenses_api_bp  # noqa: E402

# ------------------------------------------------------------------
# CSRF exemption: the API authenticates with JWT bearer tokens in the
# Authorization header (or JWTs in cookies with double-submit CSRF),
# so the session-based CSRFProtect middleware must not block it.
#
# Nested blueprints resolve to dotted names (e.g. "api.api_auth"), so
# each leaf blueprint is exempted directly - exempting the parent api_bp
# alone would not match flask-wtf's exemption check.
# ------------------------------------------------------------------
csrf.exempt(auth_api_bp)
csrf.exempt(budgets_api_bp)
csrf.exempt(categories_api_bp)
csrf.exempt(expenses_api_bp)

api_bp.register_blueprint(auth_api_bp)          # /api/auth
api_bp.register_blueprint(expenses_api_bp)      # /api/expenses
api_bp.register_blueprint(categories_api_bp)    # /api/categories
api_bp.register_blueprint(budgets_api_bp)       # /api/budgets

__all__ = ["api_bp"]

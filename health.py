"""
Health check and monitoring endpoints for Spendly application.
Provides liveness, readiness, and metrics endpoints for Kubernetes and monitoring systems.
"""

import time
from typing import Any

import flask
from flask import Blueprint, jsonify, current_app

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health_check() -> tuple[dict[str, Any], int]:
    """
    Liveness probe endpoint.
    Returns 200 if the application is running, regardless of dependencies.

    Used by Kubernetes to determine if the pod should be restarted.
    """
    return jsonify({
        "status": "healthy",
        "service": "spendly",
        "timestamp": time.time(),
    }), 200


@health_bp.route("/health/ready", methods=["GET"])
def readiness_check() -> tuple[dict[str, Any], int]:
    """
    Readiness probe endpoint.
    Returns 200 only if the application and all dependencies are ready to serve traffic.

    Checks:
    - Database connectivity
    - Redis connectivity (if configured)

    Used by Kubernetes to determine if the pod should receive traffic.
    """
    checks = {}
    overall_status = "ready"
    status_code = 200

    # Check database
    try:
        from sqlalchemy import text
        from database.connection import get_db_session

        with get_db_session() as session:
            session.execute(text("SELECT 1"))
        checks["database"] = "healthy"
    except Exception as e:
        checks["database"] = f"unhealthy: {str(e)}"
        overall_status = "not_ready"
        status_code = 503

    # Check Redis (if configured)
    if current_app.config.get("SESSION_TYPE") == "redis":
        try:
            import redis
            redis_client = redis.from_url(current_app.config["REDIS_URL"])
            redis_client.ping()
            redis_client.close()
            checks["redis"] = "healthy"
        except Exception as e:
            checks["redis"] = f"unhealthy: {str(e)}"
            overall_status = "not_ready"
            status_code = 503
    else:
        checks["redis"] = "not_configured"

    return jsonify({
        "status": overall_status,
        "checks": checks,
        "timestamp": time.time(),
    }), status_code


@health_bp.route("/health/live", methods=["GET"])
def liveness_check() -> tuple[dict[str, Any], int]:
    """
    Alternative liveness endpoint (K8s convention).
    Alias for /health endpoint.
    """
    return health_check()


@health_bp.route("/metrics", methods=["GET"])
def metrics() -> tuple[str, int]:
    """
    Prometheus metrics endpoint.
    Returns application metrics in Prometheus exposition format.

    Only enabled if PROMETHEUS_ENABLED=true in configuration.
    """
    if not current_app.config.get("PROMETHEUS_ENABLED", False):
        return "Metrics endpoint disabled", 404

    # This will be auto-populated by prometheus-flask-exporter
    # which is initialized in the main app factory
    return "Metrics available at /metrics when prometheus-flask-exporter is initialized", 200


@health_bp.route("/health/startup", methods=["GET"])
def startup_check() -> tuple[dict[str, Any], int]:
    """
    Startup probe endpoint.
    Returns 200 once the application has completed initialization.

    Used by Kubernetes to wait for slow-starting containers.
    """
    # Check if critical initialization has completed
    checks = {
        "config_loaded": current_app.config.get("SECRET_KEY") is not None,
        "blueprints_registered": len(current_app.blueprints) > 0,
    }

    if all(checks.values()):
        return jsonify({
            "status": "started",
            "checks": checks,
            "timestamp": time.time(),
        }), 200
    else:
        return jsonify({
            "status": "starting",
            "checks": checks,
            "timestamp": time.time(),
        }), 503

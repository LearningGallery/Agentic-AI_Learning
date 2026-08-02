"""
Centralized logging configuration for Spendly application.
Provides structured JSON logging with rotation, correlation IDs, and integration with monitoring systems.
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Any

import flask
from flask import g, has_request_context, request


class RequestFormatter(logging.Formatter):
    """Custom formatter that adds request context to log records."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record with request context if available."""
        if has_request_context():
            record.url = request.url
            record.method = request.method
            record.ip = request.remote_addr
            record.correlation_id = g.get("correlation_id", "N/A")
            record.user_id = g.get("user_id", "anonymous")
        else:
            record.url = "N/A"
            record.method = "N/A"
            record.ip = "N/A"
            record.correlation_id = "N/A"
            record.user_id = "N/A"

        return super().format(record)


def setup_logging(app: flask.Flask) -> None:
    """
    Configure application logging with structured output and rotation.

    Args:
        app: Flask application instance
    """
    log_level = getattr(logging, app.config["LOG_LEVEL"].upper())
    log_file = Path(app.config["LOG_FILE"])

    # Ensure log directory exists
    log_file.parent.mkdir(parents=True, exist_ok=True)

    # Create formatters
    json_format = (
        '{"time":"%(asctime)s",'
        '"level":"%(levelname)s",'
        '"name":"%(name)s",'
        '"correlation_id":"%(correlation_id)s",'
        '"user_id":"%(user_id)s",'
        '"method":"%(method)s",'
        '"url":"%(url)s",'
        '"ip":"%(ip)s",'
        '"message":"%(message)s"}'
    )

    console_format = (
        "%(asctime)s [%(levelname)s] %(name)s - "
        "%(message)s (%(correlation_id)s)"
    )

    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        filename=log_file,
        maxBytes=app.config["LOG_MAX_BYTES"],
        backupCount=app.config["LOG_BACKUP_COUNT"],
        encoding="utf-8",
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(RequestFormatter(json_format))

    # Console handler for development
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(
        RequestFormatter(console_format) if app.config["DEBUG"]
        else RequestFormatter(json_format)
    )

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    # Configure Flask app logger
    # Disable propagation to avoid duplicate records (root logger has same handlers)
    app.logger.setLevel(log_level)
    app.logger.handlers = []
    app.logger.propagate = False
    app.logger.addHandler(file_handler)
    app.logger.addHandler(console_handler)

    # Reduce noise from third-party libraries
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    app.logger.info(
        "Logging configured",
        extra={
            "log_level": app.config["LOG_LEVEL"],
            "log_file": str(log_file),
            "environment": app.config["FLASK_ENV"],
        },
    )


def init_request_logging(app: flask.Flask) -> None:
    """
    Initialize request/response logging middleware.

    Args:
        app: Flask application instance
    """
    import time
    import uuid

    @app.before_request
    def before_request_logging() -> None:
        """Add correlation ID and start timer for each request."""
        g.correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        g.start_time = time.time()

        # Extract user_id from session if available
        from flask import session
        g.user_id = session.get("user_id", "anonymous")

        app.logger.info(
            f"Request started: {request.method} {request.path}",
            extra={
                "correlation_id": g.correlation_id,
                "user_agent": request.headers.get("User-Agent"),
                "referer": request.headers.get("Referer"),
            },
        )

    @app.after_request
    def after_request_logging(response: flask.Response) -> flask.Response:
        """Log request completion with timing and status."""
        if hasattr(g, "start_time"):
            duration = (time.time() - g.start_time) * 1000  # milliseconds

            app.logger.info(
                f"Request completed: {request.method} {request.path} "
                f"status={response.status_code} duration={duration:.2f}ms",
                extra={
                    "status_code": response.status_code,
                    "duration_ms": duration,
                },
            )

        # Add correlation ID to response headers
        if hasattr(g, "correlation_id"):
            response.headers["X-Correlation-ID"] = g.correlation_id

        return response

    @app.errorhandler(Exception)
    def log_exception(error: Exception) -> tuple[str, int]:
        """Log uncaught exceptions."""
        app.logger.exception(
            f"Unhandled exception: {type(error).__name__}",
            extra={
                "error_type": type(error).__name__,
                "error_message": str(error),
            },
        )
        # Re-raise to let Flask's error handlers deal with it
        raise


class StructuredLogger:
    """
    Structured logger wrapper for consistent log formatting.

    Usage:
        logger = StructuredLogger(__name__)
        logger.info("User logged in", user_id=123, email="user@example.com")
    """

    def __init__(self, name: str):
        self.logger = logging.getLogger(name)

    def _log(self, level: int, message: str, **kwargs: Any) -> None:
        """Internal logging method with structured data."""
        extra = {"extra_data": kwargs} if kwargs else {}
        self.logger.log(level, message, extra=extra)

    def debug(self, message: str, **kwargs: Any) -> None:
        """Log debug message with structured data."""
        self._log(logging.DEBUG, message, **kwargs)

    def info(self, message: str, **kwargs: Any) -> None:
        """Log info message with structured data."""
        self._log(logging.INFO, message, **kwargs)

    def warning(self, message: str, **kwargs: Any) -> None:
        """Log warning message with structured data."""
        self._log(logging.WARNING, message, **kwargs)

    def error(self, message: str, **kwargs: Any) -> None:
        """Log error message with structured data."""
        self._log(logging.ERROR, message, **kwargs)

    def critical(self, message: str, **kwargs: Any) -> None:
        """Log critical message with structured data."""
        self._log(logging.CRITICAL, message, **kwargs)

    def exception(self, message: str, **kwargs: Any) -> None:
        """Log exception with traceback."""
        extra = {"extra_data": kwargs} if kwargs else {}
        self.logger.exception(message, extra=extra)


def get_logger(name: str) -> StructuredLogger:
    """
    Factory function to get a structured logger instance.

    Args:
        name: Logger name (typically __name__ of the module)

    Returns:
        StructuredLogger instance
    """
    return StructuredLogger(name)

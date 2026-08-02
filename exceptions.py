"""
Custom exception hierarchy for Spendly application.
Provides structured error handling with proper HTTP status codes.
"""

from typing import Any


class SpendlyException(Exception):
    """Base exception for all Spendly errors."""

    status_code = 500
    message = "An internal error occurred"

    def __init__(self, message: str | None = None, payload: dict[str, Any] | None = None):
        super().__init__()
        if message is not None:
            self.message = message
        self.payload = payload or {}

    def to_dict(self) -> dict[str, Any]:
        """Convert exception to dictionary for JSON response."""
        result = {"error": self.message}
        if self.payload:
            result["details"] = self.payload
        return result


# Authentication & Authorization Errors

class AuthenticationError(SpendlyException):
    """Base authentication error."""
    status_code = 401
    message = "Authentication required"


class InvalidCredentialsError(AuthenticationError):
    """Invalid username or password."""
    message = "Invalid email or password"


class TokenExpiredError(AuthenticationError):
    """JWT token has expired."""
    message = "Authentication token has expired"


class InvalidTokenError(AuthenticationError):
    """Invalid JWT token."""
    message = "Invalid authentication token"


class AuthorizationError(SpendlyException):
    """User doesn't have permission for this action."""
    status_code = 403
    message = "You don't have permission to perform this action"


class CSRFError(SpendlyException):
    """CSRF token validation failed."""
    status_code = 403
    message = "CSRF token validation failed"


# Validation Errors

class ValidationError(SpendlyException):
    """Input validation failed."""
    status_code = 400
    message = "Validation failed"


class MissingFieldError(ValidationError):
    """Required field is missing."""
    message = "Required field is missing"


class InvalidFieldError(ValidationError):
    """Field value is invalid."""
    message = "Invalid field value"


class EmailAlreadyExistsError(ValidationError):
    """Email address already registered."""
    status_code = 409
    message = "An account with this email already exists"


class WeakPasswordError(ValidationError):
    """Password doesn't meet strength requirements."""
    message = "Password is too weak"


# Resource Errors

class ResourceNotFoundError(SpendlyException):
    """Requested resource doesn't exist."""
    status_code = 404
    message = "Resource not found"


class UserNotFoundError(ResourceNotFoundError):
    """User account doesn't exist."""
    message = "User not found"


class ExpenseNotFoundError(ResourceNotFoundError):
    """Expense record doesn't exist."""
    message = "Expense not found"


class CategoryNotFoundError(ResourceNotFoundError):
    """Category doesn't exist."""
    message = "Category not found"


# Rate Limiting Errors

class RateLimitExceededError(SpendlyException):
    """Too many requests from this client."""
    status_code = 429
    message = "Rate limit exceeded. Please try again later."


# Business Logic Errors

class BusinessLogicError(SpendlyException):
    """Business rule violation."""
    status_code = 422
    message = "Business rule violation"


class InsufficientPermissionsError(BusinessLogicError):
    """User cannot access this resource."""
    status_code = 403
    message = "Insufficient permissions"


class DuplicateResourceError(BusinessLogicError):
    """Resource already exists."""
    status_code = 409
    message = "Resource already exists"


# Database Errors

class DatabaseError(SpendlyException):
    """Database operation failed."""
    status_code = 500
    message = "Database error occurred"


class ConnectionError(DatabaseError):
    """Cannot connect to database."""
    message = "Cannot connect to database"


class IntegrityError(DatabaseError):
    """Database integrity constraint violated."""
    status_code = 409
    message = "Data integrity constraint violated"


# External Service Errors

class ExternalServiceError(SpendlyException):
    """External service call failed."""
    status_code = 502
    message = "External service error"


class EmailServiceError(ExternalServiceError):
    """Email service is unavailable."""
    message = "Email service is currently unavailable"


class StorageServiceError(ExternalServiceError):
    """File storage service error."""
    message = "File storage service error"


# File Upload Errors

class FileUploadError(SpendlyException):
    """File upload failed."""
    status_code = 400
    message = "File upload failed"


class FileTooLargeError(FileUploadError):
    """Uploaded file exceeds size limit."""
    message = "File size exceeds maximum allowed"


class InvalidFileTypeError(FileUploadError):
    """File type not allowed."""
    message = "File type not allowed"


# Configuration Errors

class ConfigurationError(SpendlyException):
    """Application configuration error."""
    status_code = 500
    message = "Configuration error"


def register_error_handlers(app):
    """
    Register error handlers for Flask application.

    Args:
        app: Flask application instance
    """
    from flask import jsonify

    @app.errorhandler(SpendlyException)
    def handle_spendly_exception(error: SpendlyException):
        """Handle custom Spendly exceptions."""
        response = jsonify(error.to_dict())
        response.status_code = error.status_code
        app.logger.warning(
            f"Application error: {error.message}",
            extra={"error_type": type(error).__name__, "payload": error.payload},
        )
        return response

    @app.errorhandler(404)
    def handle_not_found(error):
        """Handle 404 Not Found errors."""
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        """Handle 405 Method Not Allowed errors."""
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def handle_internal_error(error):
        """Handle 500 Internal Server errors."""
        app.logger.exception("Internal server error")
        return jsonify({"error": "Internal server error"}), 500

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        """Handle unexpected exceptions."""
        app.logger.exception(f"Unexpected error: {type(error).__name__}")
        return jsonify({"error": "An unexpected error occurred"}), 500

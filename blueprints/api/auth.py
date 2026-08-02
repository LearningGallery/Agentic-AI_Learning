"""
API authentication blueprint - JWT token endpoints.

Endpoints:
- POST /api/auth/login      issue access + refresh tokens
- POST /api/auth/register   create account + issue tokens
- POST /api/auth/refresh    mint a new access token from a refresh token
- GET  /api/auth/me         current user profile
"""
from flask import Blueprint, current_app, request

from database.queries import (
    create_user,
    get_user_by_email,
    get_user_object,
    get_user_profile,
    record_login,
)
from exceptions import (
    AuthenticationError,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    ValidationError,
    WeakPasswordError,
)
from extensions import limiter
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_jwt_identity,
    jwt_required,
)

from .utils import api_login_required, current_user_id

auth_api_bp = Blueprint("api_auth", __name__, url_prefix="/auth")


def _access_token_expires_in() -> int:
    """Seconds until the access token expires (from app config)."""
    expires = current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES", 900)
    if hasattr(expires, "total_seconds"):
        return int(expires.total_seconds())
    return int(expires)


def _token_response(user) -> dict:
    """
    Build a login/register success payload.

    Args:
        user: User model

    Returns:
        Dict with access_token, refresh_token, token_type, expires_in, user
    """
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    return {
        "data": {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            "expires_in": _access_token_expires_in(),
            "user": get_user_profile(user.id),
        },
        "meta": {},
    }


@auth_api_bp.route("/login", methods=["POST"])
@limiter.limit("10 per hour")
def login():
    """Authenticate a user and issue JWT tokens."""
    data = request.get_json(silent=True) or {}
    email = str(data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        raise ValidationError("Email and password are required")

    user = get_user_by_email(email)

    if user is None or not user.check_password(password):
        raise InvalidCredentialsError()

    record_login(user.id)
    return _token_response(user), 200


@auth_api_bp.route("/register", methods=["POST"])
def register():
    """Create a new user account and issue JWT tokens."""
    data = request.get_json(silent=True) or {}
    name = str(data.get("name") or "").strip()
    email = str(data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or len(name) < 2:
        raise ValidationError("Name must be at least 2 characters")
    if not email or len(email) > 254:
        raise ValidationError("A valid email address is required")
    if not password or len(password) < 8:
        raise WeakPasswordError("Password must be at least 8 characters")

    # Generic duplicate check to avoid leaking account existence
    if get_user_by_email(email) is not None:
        raise EmailAlreadyExistsError()

    try:
        user = create_user(name, email, password)
    except ValueError as exc:
        raise ValidationError(str(exc))

    return _token_response(user), 201


@auth_api_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    """Return a fresh access token from a valid refresh token."""
    user_id = int(get_jwt_identity())
    user = get_user_object(user_id)
    if user is None:
        raise AuthenticationError("User account not found")

    access_token = create_access_token(identity=user.id)
    return {
        "data": {
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": _access_token_expires_in(),
        },
        "meta": {},
    }, 200


@auth_api_bp.route("/me", methods=["GET"])
@api_login_required
def me():
    """Return the current authenticated user's profile."""
    profile = get_user_profile(current_user_id())
    return {"data": profile, "meta": {}}

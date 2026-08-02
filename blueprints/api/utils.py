"""
Shared helpers for the REST API blueprint.

Provides the JWT-based authentication decorator used by every
protected API endpoint, plus small parsing helpers.
"""
from functools import wraps

from flask import g
from flask_jwt_extended import get_jwt_identity, jwt_required

from database.queries import get_user_object
from exceptions import AuthenticationError


def api_login_required(view_func):
    """
    Decorator requiring a valid JWT access token.

    On success the authenticated User is loaded into ``g.current_user``
    and the request proceeds. Raises AuthenticationError if the token's
    subject no longer maps to an active user.

    This is the API equivalent of the session-based ``login_required``
    decorators used by the web blueprints.
    """
    @wraps(view_func)
    @jwt_required()
    def wrapper(*args, **kwargs):
        user_id = int(get_jwt_identity())
        user = get_user_object(user_id)
        if user is None:
            raise AuthenticationError("User account not found")
        g.current_user = user
        return view_func(*args, **kwargs)

    return wrapper


def current_user_id() -> int:
    """
    Get the authenticated user's ID from the current JWT.

    Returns:
        int: User ID
    """
    return int(get_jwt_identity())

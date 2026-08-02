# database/session.py
"""
Session management utilities and decorators.
"""
from functools import wraps
from typing import Callable, TypeVar

from flask import g
from sqlalchemy.orm import Session

from .connection import get_scoped_session, get_session_factory

# Type variable for function decorators
F = TypeVar('F', bound=Callable)


def get_db() -> Session:
    """
    Get database session for Flask request context.

    Returns:
        Database session tied to current request

    Note:
        Session is automatically cleaned up after request.
    """
    if "db_session" not in g:
        g.db_session = get_session_factory()()

    return g.db_session


def close_db_session(exception=None) -> None:
    """
    Close database session at end of request.

    Args:
        exception: Exception that occurred during request, if any
    """
    session = g.pop("db_session", None)

    if session is not None:
        if exception:
            session.rollback()
        session.close()


def init_app_db(app) -> None:
    """
    Initialize database session management for Flask app.

    Args:
        app: Flask application instance
    """
    from .connection import init_db

    # Initialize database engine and session factory
    init_db(app.config)

    # In non-production environments, auto-create tables for a friction-free
    # development experience. Production uses Alembic migrations exclusively.
    if app.config.get("FLASK_ENV", "production") != "production":
        from .connection import get_engine
        from models import Base

        Base.metadata.create_all(get_engine())

    # Register teardown handler
    app.teardown_appcontext(close_db_session)


def with_db_session(func: F) -> F:
    """
    Decorator to inject database session into function.

    The decorated function must accept a 'session' keyword argument.

    Example:
        >>> @with_db_session
        ... def get_user(user_id: int, session: Session = None):
        ...     return session.query(User).get(user_id)
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "session" not in kwargs or kwargs["session"] is None:
            with get_db_session() as session:
                kwargs["session"] = session
                return func(*args, **kwargs)
        else:
            return func(*args, **kwargs)

    return wrapper


def transactional(func: F) -> F:
    """
    Decorator for transactional database operations.

    Automatically commits on success and rolls back on exception.

    Example:
        >>> @transactional
        ... def create_user(name: str, email: str, session: Session = None):
        ...     user = User(name=name, email=email)
        ...     session.add(user)
        ...     return user
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Get or create session
        if "session" in kwargs and kwargs["session"] is not None:
            # Use provided session
            return func(*args, **kwargs)
        else:
            # Create new session with transaction
            session = get_session_factory()()
            kwargs["session"] = session

            try:
                result = func(*args, **kwargs)
                session.commit()
                return result
            except Exception:
                session.rollback()
                raise
            finally:
                session.close()

    return wrapper


# Import to make context manager available
from .connection import get_db_session

__all__ = [
    "get_db",
    "get_db_session",
    "close_db_session",
    "init_app_db",
    "with_db_session",
    "transactional",
]

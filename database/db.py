# database/db.py
"""
Legacy database compatibility layer.

This module provides backward compatibility with the old SQLite-based
database interface. New code should use the ORM models and session
management from database.connection and database.session.

DEPRECATED: This module is kept for backward compatibility only.
Use the following instead:
- database.connection: get_db_session(), init_db()
- database.queries: ORM-based query functions
- models.*: SQLAlchemy models
"""
import warnings
from pathlib import Path

from .connection import get_db_session
from .queries import (
    create_expense,
    create_user,
    get_active_categories,
    get_user_by_email,
)

# Legacy SQLite database path (for reference only)
DB_PATH = Path(__file__).resolve().parent.parent / "spendly.db"

# Legacy categories list
CATEGORIES = [
    "Food",
    "Transport",
    "Bills",
    "Health",
    "Entertainment",
    "Shopping",
    "Other",
]


def get_db():
    """
    Get database session (compatibility wrapper).

    DEPRECATED: Use database.connection.get_db_session() instead.

    Returns:
        Database session
    """
    warnings.warn(
        "get_db() is deprecated. Use database.connection.get_db_session() instead.",
        DeprecationWarning,
        stacklevel=2
    )
    return get_db_session().__enter__()


def init_db():
    """
    Initialize database schema.

    DEPRECATED: Use database.manage.py CLI tool instead:
        python database/manage.py init
        python database/manage.py seed

    This function is kept for backward compatibility but does nothing.
    The new system uses Alembic migrations for schema management.
    """
    warnings.warn(
        "init_db() is deprecated. Use 'python database/manage.py init' instead.",
        DeprecationWarning,
        stacklevel=2
    )
    # No-op: migrations handle schema creation now
    pass


def seed_db():
    """
    Seed database with default data.

    DEPRECATED: Use database.manage.py CLI tool instead:
        python database/manage.py seed

    This function is kept for backward compatibility but does nothing.
    """
    warnings.warn(
        "seed_db() is deprecated. Use 'python database/manage.py seed' instead.",
        DeprecationWarning,
        stacklevel=2
    )
    # No-op: use manage.py seed instead
    pass


# Re-export query functions for compatibility
__all__ = [
    "get_db",
    "init_db",
    "seed_db",
    "get_user_by_email",
    "create_user",
    "create_expense",
    "get_active_categories",
    "DB_PATH",
    "CATEGORIES",
]

# database/__init__.py
"""
Database package initialization.

This module provides database connection, session management,
and ORM utilities for the Spendly expense tracker.
"""
from .connection import (
    close_db,
    create_db_engine,
    get_db_session,
    get_engine,
    get_scoped_session,
    get_session_factory,
    init_db,
)
from .session import (
    close_db_session,
    get_db,
    init_app_db,
    transactional,
    with_db_session,
)

__all__ = [
    # Connection management
    "init_db",
    "close_db",
    "create_db_engine",
    "get_engine",
    "get_session_factory",
    "get_scoped_session",
    "get_db_session",
    # Session management
    "get_db",
    "close_db_session",
    "init_app_db",
    "with_db_session",
    "transactional",
]

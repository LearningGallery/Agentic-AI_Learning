# database/connection.py
"""
Database connection and session management with connection pooling.
"""
from contextlib import contextmanager
from typing import Any, Generator, Mapping

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, scoped_session, sessionmaker
from sqlalchemy.pool import NullPool, QueuePool

from config import Config


def _cfg(config: Mapping[str, Any] | Config, key: str, default: Any = None) -> Any:
    """
    Read a configuration value regardless of config type.

    Supports both Flask's dict-based Config object and the
    attribute-based Config classes from config.py.

    Args:
        config: Configuration object (dict-like or attribute-based)
        key: Configuration key
        default: Value returned if key is missing

    Returns:
        Configuration value or default
    """
    if isinstance(config, Mapping):
        return config.get(key, default)
    return getattr(config, key, default)


def create_db_engine(config: Mapping[str, Any] | Config | None = None) -> Engine:
    """
    Create SQLAlchemy engine with connection pooling.

    Args:
        config: Application configuration (uses default if None)

    Returns:
        Configured SQLAlchemy engine
    """
    if config is None:
        config = Config()

    engine_args = {
        "echo": _cfg(config, "SQLALCHEMY_ECHO", False),
        "future": True,
    }

    flask_env = _cfg(config, "FLASK_ENV", "production")

    # Configure connection pooling
    if flask_env == "production":
        engine_args["poolclass"] = QueuePool
        engine_args["pool_size"] = 10
        engine_args["max_overflow"] = 20
        engine_args["pool_timeout"] = 30
        engine_args["pool_recycle"] = 3600  # Recycle connections after 1 hour
        engine_args["pool_pre_ping"] = True  # Verify connections before use
    elif flask_env == "testing":
        # Use NullPool for testing to avoid connection issues
        engine_args["poolclass"] = NullPool
    else:
        # Development settings
        engine_args["poolclass"] = QueuePool
        engine_args["pool_size"] = 5
        engine_args["max_overflow"] = 10
        engine_args["pool_pre_ping"] = True

    database_uri = _cfg(config, "SQLALCHEMY_DATABASE_URI") or _cfg(config, "DATABASE_URL")
    engine = create_engine(database_uri, **engine_args)

    # Set up SQLite-specific pragmas if using SQLite
    if database_uri.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(dbapi_conn, connection_record):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return engine


# Global engine and session factory
_engine: Engine | None = None
_session_factory: sessionmaker | None = None
_scoped_session: scoped_session | None = None


def init_db(config: Config | None = None) -> None:
    """
    Initialize database engine and session factory.

    Args:
        config: Application configuration
    """
    global _engine, _session_factory, _scoped_session

    _engine = create_db_engine(config)
    _session_factory = sessionmaker(bind=_engine, expire_on_commit=False)
    _scoped_session = scoped_session(_session_factory)


def get_engine() -> Engine:
    """
    Get the global database engine.

    Returns:
        SQLAlchemy engine

    Raises:
        RuntimeError: If database not initialized
    """
    if _engine is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")

    return _engine


def get_session_factory() -> sessionmaker:
    """
    Get the global session factory.

    Returns:
        Session factory

    Raises:
        RuntimeError: If database not initialized
    """
    if _session_factory is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")

    return _session_factory


def get_scoped_session() -> scoped_session:
    """
    Get the global scoped session.

    Returns:
        Scoped session

    Raises:
        RuntimeError: If database not initialized
    """
    if _scoped_session is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")

    return _scoped_session


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """
    Context manager for database sessions with automatic cleanup.

    Yields:
        Database session

    Example:
        >>> with get_db_session() as session:
        ...     user = session.query(User).first()
        ...     session.commit()
    """
    session = get_session_factory()()

    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def close_db() -> None:
    """
    Close database connections and cleanup.
    Should be called on application shutdown.
    """
    global _engine, _session_factory, _scoped_session

    if _scoped_session:
        _scoped_session.remove()
        _scoped_session = None

    if _engine:
        _engine.dispose()
        _engine = None

    _session_factory = None

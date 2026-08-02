"""
Configuration management for Spendly application.
Handles environment-specific settings with validation and type safety.
"""

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class ConfigurationError(Exception):
    """Raised when required configuration is missing or invalid."""
    pass


class Config:
    """Base configuration with defaults."""

    # Application
    FLASK_APP = "app.py"
    FLASK_ENV = os.getenv("FLASK_ENV", "production")
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"
    TESTING = False

    # Security - REQUIRED, no fallback for production safety
    SECRET_KEY = os.getenv("SECRET_KEY")
    if not SECRET_KEY and FLASK_ENV == "production":
        raise ConfigurationError("SECRET_KEY environment variable must be set in production")
    elif not SECRET_KEY:
        SECRET_KEY = "dev-secret-key-change-me"

    # Server
    # Default 5001 to avoid macOS AirPlay Receiver on port 5000
    PORT = int(os.getenv("PORT", "5001"))
    HOST = os.getenv("HOST", "127.0.0.1")

    # Database
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{Path(__file__).parent / 'spendly.db'}"
    )
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = DEBUG

    # Redis (only required/used when explicitly configured)
    REDIS_URL = os.getenv("REDIS_URL", "").strip()

    # Session Configuration
    # Use redis for distributed sessions only when REDIS_URL is set;
    # otherwise fall back to filesystem sessions (dev-friendly).
    SESSION_TYPE = "redis" if REDIS_URL else "filesystem"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "true").lower() == "true"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    PERMANENT_SESSION_LIFETIME = int(os.getenv("PERMANENT_SESSION_LIFETIME", "3600"))

    # CSRF Protection
    WTF_CSRF_ENABLED = os.getenv("CSRF_ENABLED", "true").lower() == "true"
    WTF_CSRF_TIME_LIMIT = None  # Token doesn't expire

    # Rate Limiting
    RATELIMIT_ENABLED = os.getenv("RATELIMIT_ENABLED", "true").lower() == "true"
    RATELIMIT_STORAGE_URL = os.getenv("RATELIMIT_STORAGE_URL", REDIS_URL)
    RATELIMIT_STRATEGY = "fixed-window"
    RATELIMIT_DEFAULT = "200 per day, 50 per hour"

    # JWT Configuration
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", "900"))  # 15 min
    JWT_REFRESH_TOKEN_EXPIRES = int(os.getenv("JWT_REFRESH_TOKEN_EXPIRES", "2592000"))  # 30 days
    JWT_TOKEN_LOCATION = ["headers", "cookies"]
    JWT_COOKIE_SECURE = SESSION_COOKIE_SECURE
    JWT_COOKIE_CSRF_PROTECT = True
    # Allow integer identities (user.id). PyJWT >= 2.10 validates that the
    # "sub" claim is a string unless this is disabled; the API uses
    # ints so get_jwt_identity() returns the user id directly.
    JWT_VERIFY_SUB = False

    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = os.getenv("LOG_FILE", "logs/app.log")
    LOG_MAX_BYTES = int(os.getenv("LOG_MAX_BYTES", "10485760"))  # 10MB
    LOG_BACKUP_COUNT = int(os.getenv("LOG_BACKUP_COUNT", "5"))
    LOG_FORMAT = '{"time":"%(asctime)s","level":"%(levelname)s","name":"%(name)s","msg":"%(message)s"}'

    # Monitoring
    SENTRY_DSN = os.getenv("SENTRY_DSN")
    PROMETHEUS_ENABLED = os.getenv("PROMETHEUS_ENABLED", "false").lower() == "true"

    # Email Configuration
    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "true").lower() == "true"
    MAIL_USE_SSL = os.getenv("MAIL_USE_SSL", "false").lower() == "true"
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "noreply@spendly.com")

    # OAuth Configuration
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
    GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID")
    GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET")

    # File Upload
    UPLOAD_FOLDER = Path(os.getenv("UPLOAD_FOLDER", "uploads"))
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", "5242880"))  # 5MB
    ALLOWED_EXTENSIONS = set(os.getenv("ALLOWED_EXTENSIONS", "jpg,jpeg,png,pdf").split(","))

    # AWS Configuration
    AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
    AWS_S3_BUCKET = os.getenv("AWS_S3_BUCKET")
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

    # Application URLs
    FRONTEND_URL = os.getenv("FRONTEND_URL", f"http://localhost:{PORT}")
    API_BASE_URL = os.getenv("API_BASE_URL", f"{FRONTEND_URL}/api")

    # Feature Flags
    ENABLE_REGISTRATION = os.getenv("ENABLE_REGISTRATION", "true").lower() == "true"
    ENABLE_OAUTH = os.getenv("ENABLE_OAUTH", "false").lower() == "true"
    ENABLE_2FA = os.getenv("ENABLE_2FA", "false").lower() == "true"
    ENABLE_RECEIPT_UPLOAD = os.getenv("ENABLE_RECEIPT_UPLOAD", "false").lower() == "true"

    @classmethod
    def validate(cls) -> None:
        """Validate required configuration values."""
        required_in_production = ["SECRET_KEY"]

        if cls.FLASK_ENV == "production":
            missing = [key for key in required_in_production if not getattr(cls, key)]
            if missing:
                raise ConfigurationError(
                    f"Missing required configuration in production: {', '.join(missing)}"
                )

        # Ensure log directory exists
        log_file = Path(cls.LOG_FILE)
        log_file.parent.mkdir(parents=True, exist_ok=True)

        # Ensure upload directory exists
        cls.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

    @classmethod
    def get_database_engine_options(cls) -> dict[str, Any]:
        """Get SQLAlchemy engine options based on database type."""
        if "postgresql" in cls.DATABASE_URL:
            return {
                "pool_size": 10,
                "max_overflow": 20,
                "pool_pre_ping": True,
                "pool_recycle": 3600,
            }
        elif "sqlite" in cls.DATABASE_URL:
            return {
                "connect_args": {"check_same_thread": False},
            }
        return {}


class DevelopmentConfig(Config):
    """Development environment configuration."""

    FLASK_ENV = "development"
    DEBUG = True
    TESTING = False
    SESSION_COOKIE_SECURE = False
    JWT_COOKIE_SECURE = False
    LOG_LEVEL = "DEBUG"


class TestingConfig(Config):
    """Testing environment configuration."""

    FLASK_ENV = "testing"
    TESTING = True
    DEBUG = True
    WTF_CSRF_ENABLED = False  # Disable CSRF for testing
    RATELIMIT_ENABLED = False

    # Use in-memory SQLite for tests
    DATABASE_URL = "sqlite:///:memory:"
    SQLALCHEMY_DATABASE_URI = DATABASE_URL

    # Disable external services
    SENTRY_DSN = None
    MAIL_SUPPRESS_SEND = True


class ProductionConfig(Config):
    """Production environment configuration."""

    FLASK_ENV = "production"
    DEBUG = False
    TESTING = False

    # Strict security in production
    SESSION_COOKIE_SECURE = True
    JWT_COOKIE_SECURE = True

    @classmethod
    def validate(cls) -> None:
        """Additional production validations."""
        super().validate()

        # Ensure PostgreSQL in production
        if "sqlite" in cls.DATABASE_URL.lower():
            raise ConfigurationError(
                "SQLite is not recommended for production. Use PostgreSQL."
            )

        # Ensure Redis is configured
        if cls.SESSION_TYPE == "filesystem":
            raise ConfigurationError(
                "Redis must be configured for session storage in production."
            )


# Configuration factory
config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config() -> type[Config]:
    """Get configuration based on FLASK_ENV."""
    env = os.getenv("FLASK_ENV", "production")
    config_class = config_by_name.get(env, ProductionConfig)
    config_class.validate()
    return config_class

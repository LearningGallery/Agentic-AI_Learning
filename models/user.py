# models/user.py
"""
User model with authentication and profile management.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates
from werkzeug.security import check_password_hash, generate_password_hash

from .base import BaseModel

if TYPE_CHECKING:
    from .budget import Budget
    from .expense import Expense
    from .recurring_expense import RecurringExpense


class User(BaseModel):
    """User model with authentication and profile fields."""

    __tablename__ = "users"
    __table_args__ = (
        # Portable email check (full regex enforced in Python validator)
        CheckConstraint("email LIKE '%_@_%'", name="valid_email"),
        CheckConstraint("LENGTH(name) >= 2", name="min_name_length"),
        Index("idx_users_email_not_deleted", "email", postgresql_where="deleted_at IS NULL", unique=True),
        {"comment": "Application users with authentication"}
    )

    # Basic Information
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="User's full name"
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        comment="User's email address (unique when not deleted)"
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Hashed password"
    )

    # Profile Information
    avatar_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="URL to user's avatar image"
    )

    bio: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="User biography"
    )

    # Account Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
        comment="Account active status"
    )

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Email verification status"
    )

    email_verified_at: Mapped[datetime | None] = mapped_column(
        nullable=True,
        comment="Email verification timestamp"
    )

    # Role-based Access
    role: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="user",
        index=True,
        comment="User role: user, admin, premium"
    )

    # Security
    last_login_at: Mapped[datetime | None] = mapped_column(
        nullable=True,
        comment="Last successful login timestamp"
    )

    failed_login_attempts: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
        comment="Count of failed login attempts"
    )

    locked_until: Mapped[datetime | None] = mapped_column(
        nullable=True,
        comment="Account lock expiration timestamp"
    )

    # Relationships
    expenses: Mapped[list[Expense]] = relationship(
        "Expense",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan"
    )

    budgets: Mapped[list[Budget]] = relationship(
        "Budget",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan"
    )

    recurring_expenses: Mapped[list[RecurringExpense]] = relationship(
        "RecurringExpense",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan"
    )

    # Validation
    @validates("email")
    def validate_email(self, key: str, email: str) -> str:
        """Validate email format."""
        if not email:
            raise ValueError("Email is required")

        email = email.lower().strip()
        pattern = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'

        if not re.match(pattern, email):
            raise ValueError("Invalid email format")

        return email

    @validates("name")
    def validate_name(self, key: str, name: str) -> str:
        """Validate name."""
        if not name or len(name.strip()) < 2:
            raise ValueError("Name must be at least 2 characters")

        return name.strip()

    @validates("role")
    def validate_role(self, key: str, role: str) -> str:
        """Validate role."""
        valid_roles = {"user", "admin", "premium"}
        if role not in valid_roles:
            raise ValueError(f"Role must be one of: {', '.join(valid_roles)}")

        return role

    # Password Management
    def set_password(self, password: str) -> None:
        """
        Hash and set user password.

        Args:
            password: Plain text password
        """
        if not password or len(password) < 8:
            raise ValueError("Password must be at least 8 characters")

        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """
        Verify password against stored hash.

        Args:
            password: Plain text password to check

        Returns:
            True if password matches, False otherwise
        """
        return check_password_hash(self.password_hash, password)

    # Account Management
    def is_locked(self) -> bool:
        """Check if account is locked."""
        if self.locked_until is None:
            return False

        if datetime.utcnow() > self.locked_until:
            self.locked_until = None
            self.failed_login_attempts = 0
            return False

        return True

    def record_failed_login(self) -> None:
        """Record a failed login attempt and lock if threshold exceeded."""
        self.failed_login_attempts += 1

        # Lock account after 5 failed attempts
        if self.failed_login_attempts >= 5:
            from datetime import timedelta
            self.locked_until = datetime.utcnow() + timedelta(minutes=30)

    def record_successful_login(self) -> None:
        """Record successful login and reset failed attempts."""
        self.last_login_at = datetime.utcnow()
        self.failed_login_attempts = 0
        self.locked_until = None

    # Utility Methods
    @property
    def initials(self) -> str:
        """Get user initials from name."""
        parts = self.name.split()
        if not parts:
            return "?"

        if len(parts) == 1:
            return parts[0][0].upper()

        return (parts[0][0] + parts[-1][0]).upper()

    @property
    def member_since(self) -> str:
        """Get formatted member since date."""
        return self.created_at.strftime("%B %Y")

    def to_dict(self, exclude: set[str] | None = None) -> dict:
        """
        Convert to dictionary, excluding sensitive fields by default.

        Args:
            exclude: Additional fields to exclude

        Returns:
            Dictionary representation
        """
        default_exclude = {"password_hash", "deleted_at", "failed_login_attempts", "locked_until"}
        if exclude:
            default_exclude.update(exclude)

        return super().to_dict(exclude=default_exclude)

    def __repr__(self) -> str:
        """String representation."""
        return f"<User(id={self.id}, email='{self.email}', role='{self.role}')>"

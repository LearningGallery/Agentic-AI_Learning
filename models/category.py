# models/category.py
"""
Category model for expense categorization.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from .base import BaseModel

if TYPE_CHECKING:
    from .budget import Budget
    from .expense import Expense
    from .recurring_expense import RecurringExpense


class Category(BaseModel):
    """Expense category with icon and color."""

    __tablename__ = "categories"
    __table_args__ = (
        CheckConstraint("LENGTH(name) >= 2", name="min_category_name_length"),
        Index("idx_categories_name_not_deleted", "name", postgresql_where="deleted_at IS NULL", unique=True),
        Index("idx_categories_active", "is_active", postgresql_where="deleted_at IS NULL"),
        {"comment": "Expense categories for classification"}
    )

    # Category Information
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Category name (unique when not deleted)"
    )

    slug: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="URL-friendly category identifier"
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Category description"
    )

    # Visual Properties
    icon: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Icon name or emoji"
    )

    color: Mapped[str] = mapped_column(
        String(7),
        nullable=False,
        default="#6B7280",
        comment="Hex color code (e.g., #FF5733)"
    )

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
        comment="Whether category is available for selection"
    )

    is_system: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether category is system-defined (cannot be deleted)"
    )

    # Display Order
    sort_order: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
        comment="Display order (lower numbers first)"
    )

    # Relationships
    expenses: Mapped[list[Expense]] = relationship(
        "Expense",
        back_populates="category",
        lazy="dynamic"
    )

    budgets: Mapped[list[Budget]] = relationship(
        "Budget",
        back_populates="category",
        lazy="dynamic"
    )

    recurring_expenses: Mapped[list[RecurringExpense]] = relationship(
        "RecurringExpense",
        back_populates="category",
        lazy="dynamic"
    )

    # Validation
    @validates("name")
    def validate_name(self, key: str, name: str) -> str:
        """Validate category name."""
        if not name or len(name.strip()) < 2:
            raise ValueError("Category name must be at least 2 characters")

        return name.strip()

    @validates("color")
    def validate_color(self, key: str, color: str) -> str:
        """Validate hex color code."""
        if not color:
            return "#6B7280"

        color = color.strip()

        if not color.startswith("#"):
            color = f"#{color}"

        if len(color) != 7:
            raise ValueError("Color must be a valid hex code (e.g., #FF5733)")

        try:
            int(color[1:], 16)
        except ValueError:
            raise ValueError("Color must be a valid hex code (e.g., #FF5733)")

        return color.upper()

    @validates("slug")
    def validate_slug(self, key: str, slug: str) -> str:
        """Validate slug format."""
        import re

        if not slug:
            raise ValueError("Slug is required")

        slug = slug.lower().strip()

        if not re.match(r'^[a-z0-9-]+$', slug):
            raise ValueError("Slug must contain only lowercase letters, numbers, and hyphens")

        return slug

    # Utility Methods
    @staticmethod
    def generate_slug(name: str) -> str:
        """
        Generate URL-friendly slug from name.

        Args:
            name: Category name

        Returns:
            Slugified name
        """
        import re

        slug = name.lower().strip()
        slug = re.sub(r'[^\w\s-]', '', slug)
        slug = re.sub(r'[\s_]+', '-', slug)
        slug = re.sub(r'-+', '-', slug)

        return slug.strip('-')

    def __repr__(self) -> str:
        """String representation."""
        return f"<Category(id={self.id}, name='{self.name}', color='{self.color}')>"

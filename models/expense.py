# models/expense.py
"""
Expense model for tracking spending transactions.
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from .base import BaseModel

if TYPE_CHECKING:
    from .category import Category
    from .receipt import Receipt
    from .user import User


# Supported currencies for expense tracking.
CURRENCY_SYMBOLS = {
    "INR": "₹",
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
}


def currency_symbol(currency: str | None) -> str:
    """
    Resolve the display symbol for a currency code.

    Args:
        currency: ISO 4217 currency code (e.g., INR, USD)

    Returns:
        Symbol string; falls back to the raw code when unknown
    """
    return CURRENCY_SYMBOLS.get((currency or "INR").upper(), currency or "INR")


class Expense(BaseModel):
    """Expense transaction record."""

    __tablename__ = "expenses"
    __table_args__ = (
        CheckConstraint("amount > 0", name="positive_amount"),
        CheckConstraint("LENGTH(description) <= 500", name="max_description_length"),
        Index("idx_expenses_user_date", "user_id", "date", postgresql_where="deleted_at IS NULL"),
        Index("idx_expenses_category", "category_id", postgresql_where="deleted_at IS NULL"),
        Index("idx_expenses_date", "date", postgresql_where="deleted_at IS NULL"),
        Index("idx_expenses_user_created", "user_id", "created_at"),
        {"comment": "User expense transactions"}
    )

    # Foreign Keys
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Owner user ID"
    )

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Expense category ID"
    )

    # Expense Details
    amount: Mapped[Decimal] = mapped_column(
        Numeric(precision=10, scale=2),
        nullable=False,
        comment="Expense amount"
    )

    date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        comment="Expense date"
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Expense description or notes"
    )

    # Additional Fields
    merchant: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Merchant or vendor name"
    )

    payment_method: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Payment method: cash, credit_card, debit_card, etc."
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
        index=True,
        comment="Currency code: INR, USD, EUR, GBP"
    )

    reference_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Transaction reference or receipt number"
    )

    tags: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Comma-separated tags"
    )

    # Relationships
    user: Mapped[User] = relationship(
        "User",
        back_populates="expenses"
    )

    category: Mapped[Category] = relationship(
        "Category",
        back_populates="expenses"
    )

    receipt: Mapped[Receipt | None] = relationship(
        "Receipt",
        back_populates="expense",
        uselist=False,
        cascade="all, delete-orphan"
    )

    # Validation
    @validates("amount")
    def validate_amount(self, key: str, amount: Decimal | float) -> Decimal:
        """Validate expense amount."""
        if amount is None:
            raise ValueError("Amount is required")

        amount = Decimal(str(amount))

        if amount <= 0:
            raise ValueError("Amount must be greater than 0")

        if amount > Decimal("999999999.99"):
            raise ValueError("Amount exceeds maximum value")

        return amount

    @validates("date")
    def validate_date(self, key: str, expense_date: date) -> date:
        """Validate expense date."""
        if expense_date is None:
            raise ValueError("Date is required")

        if expense_date > date.today():
            raise ValueError("Date cannot be in the future")

        return expense_date

    @validates("payment_method")
    def validate_payment_method(self, key: str, method: str | None) -> str | None:
        """Validate payment method."""
        if method is None:
            return None

        valid_methods = {
            "cash",
            "credit_card",
            "debit_card",
            "bank_transfer",
            "digital_wallet",
            "check",
            "other"
        }

        method = method.lower().strip()

        if method not in valid_methods:
            raise ValueError(f"Payment method must be one of: {', '.join(valid_methods)}")

        return method

    @validates("currency")
    def validate_currency(self, key: str, currency: str) -> str:
        """Validate currency code."""
        if not currency:
            return "INR"

        currency = currency.upper().strip()

        if currency not in CURRENCY_SYMBOLS:
            raise ValueError(f"Currency must be one of: {', '.join(sorted(CURRENCY_SYMBOLS))}")

        return currency

    # Business Logic
    @property
    def formatted_amount(self) -> str:
        """Get formatted amount with currency symbol."""
        symbol = currency_symbol(self.currency)
        return f"{symbol}{self.amount:,.2f}"

    @property
    def tag_list(self) -> list[str]:
        """Get tags as a list."""
        if not self.tags:
            return []

        return [tag.strip() for tag in self.tags.split(",") if tag.strip()]

    def set_tags(self, tags: list[str]) -> None:
        """
        Set tags from a list.

        Args:
            tags: List of tag strings
        """
        if not tags:
            self.tags = None
        else:
            self.tags = ", ".join(t.strip() for t in tags if t.strip())

    def add_tag(self, tag: str) -> None:
        """
        Add a tag to the expense.

        Args:
            tag: Tag to add
        """
        tag = tag.strip()
        if not tag:
            return

        current_tags = self.tag_list
        if tag not in current_tags:
            current_tags.append(tag)
            self.set_tags(current_tags)

    def remove_tag(self, tag: str) -> None:
        """
        Remove a tag from the expense.

        Args:
            tag: Tag to remove
        """
        tag = tag.strip()
        current_tags = self.tag_list

        if tag in current_tags:
            current_tags.remove(tag)
            self.set_tags(current_tags)

    @classmethod
    def calculate_total(cls, expenses: list[Expense]) -> Decimal:
        """
        Calculate total amount for a list of expenses.

        Args:
            expenses: List of expense objects

        Returns:
            Total amount
        """
        return sum((e.amount for e in expenses), Decimal("0"))

    def to_dict(self, exclude: set[str] | None = None) -> dict:
        """
        Convert to dictionary with additional computed fields.

        Args:
            exclude: Fields to exclude

        Returns:
            Dictionary representation
        """
        result = super().to_dict(exclude=exclude)
        result["formatted_amount"] = self.formatted_amount
        result["tag_list"] = self.tag_list

        return result

    def __repr__(self) -> str:
        """String representation."""
        return f"<Expense(id={self.id}, user_id={self.user_id}, amount={self.amount}, date={self.date})>"

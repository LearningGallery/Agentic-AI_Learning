# models/recurring_expense.py
"""
Recurring expense model for automatic expense generation.
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from .base import BaseModel

if TYPE_CHECKING:
    from .category import Category
    from .user import User


class RecurringExpense(BaseModel):
    """Template for recurring expenses."""

    __tablename__ = "recurring_expenses"
    __table_args__ = (
        CheckConstraint("amount > 0", name="positive_recurring_amount"),
        CheckConstraint("frequency IN ('daily', 'weekly', 'biweekly', 'monthly', 'quarterly', 'yearly')", name="valid_frequency"),
        CheckConstraint("interval > 0", name="positive_interval"),
        Index("idx_recurring_user_active", "user_id", "is_active", postgresql_where="deleted_at IS NULL"),
        Index("idx_recurring_next_date", "next_date", "is_active", postgresql_where="deleted_at IS NULL AND is_active = true"),
        {"comment": "Recurring expense templates"}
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
        comment="Recurring expense amount"
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Expense description"
    )

    merchant: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Merchant name"
    )

    # Recurrence Settings
    frequency: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Frequency: daily, weekly, biweekly, monthly, quarterly, yearly"
    )

    interval: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        comment="Interval multiplier (e.g., every 2 weeks)"
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        comment="First occurrence date"
    )

    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment="Last occurrence date (NULL = indefinite)"
    )

    next_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        comment="Next scheduled occurrence"
    )

    last_generated: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment="Last date expense was generated"
    )

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
        comment="Whether recurrence is active"
    )

    # Relationships
    user: Mapped[User] = relationship(
        "User",
        back_populates="recurring_expenses"
    )

    category: Mapped[Category] = relationship(
        "Category",
        back_populates="recurring_expenses"
    )

    # Validation
    @validates("amount")
    def validate_amount(self, key: str, amount: Decimal | float) -> Decimal:
        """Validate amount."""
        if amount is None:
            raise ValueError("Amount is required")

        amount = Decimal(str(amount))

        if amount <= 0:
            raise ValueError("Amount must be greater than 0")

        return amount

    @validates("frequency")
    def validate_frequency(self, key: str, frequency: str) -> str:
        """Validate frequency."""
        valid_frequencies = {"daily", "weekly", "biweekly", "monthly", "quarterly", "yearly"}
        frequency = frequency.lower().strip()

        if frequency not in valid_frequencies:
            raise ValueError(f"Frequency must be one of: {', '.join(valid_frequencies)}")

        return frequency

    @validates("interval")
    def validate_interval(self, key: str, interval: int) -> int:
        """Validate interval."""
        if interval < 1:
            raise ValueError("Interval must be at least 1")

        return interval

    # Business Logic
    def calculate_next_date(self, from_date: date | None = None) -> date:
        """
        Calculate next occurrence date.

        Args:
            from_date: Calculate from this date (defaults to next_date)

        Returns:
            Next occurrence date
        """
        if from_date is None:
            from_date = self.next_date

        if self.frequency == "daily":
            return from_date + timedelta(days=self.interval)
        elif self.frequency == "weekly":
            return from_date + timedelta(weeks=self.interval)
        elif self.frequency == "biweekly":
            return from_date + timedelta(weeks=2 * self.interval)
        elif self.frequency == "monthly":
            # Add months
            month = from_date.month - 1 + self.interval
            year = from_date.year + month // 12
            month = month % 12 + 1
            day = min(from_date.day, self._last_day_of_month(year, month))
            return date(year, month, day)
        elif self.frequency == "quarterly":
            # Add 3 months
            month = from_date.month - 1 + (3 * self.interval)
            year = from_date.year + month // 12
            month = month % 12 + 1
            day = min(from_date.day, self._last_day_of_month(year, month))
            return date(year, month, day)
        elif self.frequency == "yearly":
            year = from_date.year + self.interval
            # Handle leap year edge case
            if from_date.month == 2 and from_date.day == 29:
                if not self._is_leap_year(year):
                    return date(year, 2, 28)
            return date(year, from_date.month, from_date.day)

        return from_date

    def should_generate(self, check_date: date | None = None) -> bool:
        """
        Check if expense should be generated.

        Args:
            check_date: Date to check (defaults to today)

        Returns:
            True if expense should be generated
        """
        if not self.is_active:
            return False

        if check_date is None:
            check_date = date.today()

        if check_date < self.next_date:
            return False

        if self.end_date and check_date > self.end_date:
            return False

        return True

    def mark_generated(self, generated_date: date) -> None:
        """
        Mark expense as generated and calculate next date.

        Args:
            generated_date: Date expense was generated
        """
        self.last_generated = generated_date
        self.next_date = self.calculate_next_date()

        # Deactivate if past end date
        if self.end_date and self.next_date > self.end_date:
            self.is_active = False

    @staticmethod
    def _is_leap_year(year: int) -> bool:
        """Check if year is a leap year."""
        return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)

    @staticmethod
    def _last_day_of_month(year: int, month: int) -> int:
        """Get last day of month."""
        if month in {1, 3, 5, 7, 8, 10, 12}:
            return 31
        elif month in {4, 6, 9, 11}:
            return 30
        else:  # February
            return 29 if RecurringExpense._is_leap_year(year) else 28

    def __repr__(self) -> str:
        """String representation."""
        return f"<RecurringExpense(id={self.id}, user_id={self.user_id}, amount={self.amount}, frequency='{self.frequency}', next_date={self.next_date})>"

# models/budget.py
"""
Budget model for tracking spending limits by category.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from .base import BaseModel

if TYPE_CHECKING:
    from .category import Category
    from .user import User


class Budget(BaseModel):
    """Budget tracking for spending limits."""

    __tablename__ = "budgets"
    __table_args__ = (
        CheckConstraint("amount > 0", name="positive_budget_amount"),
        CheckConstraint("alert_threshold >= 0 AND alert_threshold <= 100", name="valid_alert_threshold"),
        CheckConstraint("period IN ('daily', 'weekly', 'monthly', 'yearly')", name="valid_budget_period"),
        Index("idx_budgets_user_category", "user_id", "category_id", "period", "start_date", postgresql_where="deleted_at IS NULL"),
        Index("idx_budgets_active", "user_id", "start_date", "end_date", postgresql_where="deleted_at IS NULL"),
        {"comment": "User budget limits by category"}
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
        comment="Budget category ID"
    )

    # Budget Details
    amount: Mapped[Decimal] = mapped_column(
        Numeric(precision=10, scale=2),
        nullable=False,
        comment="Budget limit amount"
    )

    period: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Budget period: daily, weekly, monthly, yearly"
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        comment="Budget start date"
    )

    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        comment="Budget end date"
    )

    # Alert Configuration
    alert_threshold: Mapped[int] = mapped_column(
        nullable=False,
        default=80,
        comment="Alert when spending reaches this percentage (0-100)"
    )

    alert_sent: Mapped[bool] = mapped_column(
        nullable=False,
        default=False,
        comment="Whether alert has been sent for current period"
    )

    # Relationships
    user: Mapped[User] = relationship(
        "User",
        back_populates="budgets"
    )

    category: Mapped[Category] = relationship(
        "Category",
        back_populates="budgets"
    )

    # Validation
    @validates("amount")
    def validate_amount(self, key: str, amount: Decimal | float) -> Decimal:
        """Validate budget amount."""
        if amount is None:
            raise ValueError("Amount is required")

        amount = Decimal(str(amount))

        if amount <= 0:
            raise ValueError("Amount must be greater than 0")

        return amount

    @validates("period")
    def validate_period(self, key: str, period: str) -> str:
        """Validate budget period."""
        valid_periods = {"daily", "weekly", "monthly", "yearly"}
        period = period.lower().strip()

        if period not in valid_periods:
            raise ValueError(f"Period must be one of: {', '.join(valid_periods)}")

        return period

    @validates("alert_threshold")
    def validate_alert_threshold(self, key: str, threshold: int) -> int:
        """Validate alert threshold."""
        if threshold < 0 or threshold > 100:
            raise ValueError("Alert threshold must be between 0 and 100")

        return threshold

    @validates("end_date")
    def validate_end_date(self, key: str, end_date: date) -> date:
        """Validate end date is after start date."""
        if hasattr(self, 'start_date') and self.start_date and end_date < self.start_date:
            raise ValueError("End date must be after start date")

        return end_date

    # Business Logic
    def calculate_spent(self, db_session) -> Decimal:
        """
        Calculate total spent in this budget period.

        Args:
            db_session: Database session

        Returns:
            Total amount spent
        """
        from .expense import Expense
        from sqlalchemy import func

        result = db_session.query(
            func.coalesce(func.sum(Expense.amount), 0)
        ).filter(
            Expense.user_id == self.user_id,
            Expense.category_id == self.category_id,
            Expense.date >= self.start_date,
            Expense.date <= self.end_date,
            Expense.deleted_at.is_(None)
        ).scalar()

        return Decimal(str(result))

    def calculate_remaining(self, db_session) -> Decimal:
        """
        Calculate remaining budget amount.

        Args:
            db_session: Database session

        Returns:
            Remaining budget amount
        """
        spent = self.calculate_spent(db_session)
        return self.amount - spent

    def calculate_percentage_used(self, db_session) -> float:
        """
        Calculate percentage of budget used.

        Args:
            db_session: Database session

        Returns:
            Percentage used (0-100+)
        """
        spent = self.calculate_spent(db_session)
        if self.amount == 0:
            return 0.0

        return float((spent / self.amount) * 100)

    def is_exceeded(self, db_session) -> bool:
        """
        Check if budget is exceeded.

        Args:
            db_session: Database session

        Returns:
            True if budget exceeded
        """
        return self.calculate_spent(db_session) > self.amount

    def should_alert(self, db_session) -> bool:
        """
        Check if alert should be sent.

        Args:
            db_session: Database session

        Returns:
            True if alert should be sent
        """
        if self.alert_sent:
            return False

        percentage_used = self.calculate_percentage_used(db_session)
        return percentage_used >= self.alert_threshold

    def to_dict(self, exclude: set[str] | None = None, include_stats: bool = False, db_session=None) -> dict:
        """
        Convert to dictionary with optional spending statistics.

        Args:
            exclude: Fields to exclude
            include_stats: Include spending statistics
            db_session: Database session (required if include_stats is True)

        Returns:
            Dictionary representation
        """
        result = super().to_dict(exclude=exclude)

        if include_stats and db_session:
            result["spent"] = float(self.calculate_spent(db_session))
            result["remaining"] = float(self.calculate_remaining(db_session))
            result["percentage_used"] = self.calculate_percentage_used(db_session)
            result["is_exceeded"] = self.is_exceeded(db_session)

        return result

    def __repr__(self) -> str:
        """String representation."""
        return f"<Budget(id={self.id}, user_id={self.user_id}, category_id={self.category_id}, amount={self.amount}, period='{self.period}')>"

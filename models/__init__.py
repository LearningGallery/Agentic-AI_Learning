# models/__init__.py
"""
SQLAlchemy models for Spendly expense tracker.

This module exports all database models and provides a centralized
model registry for the application.
"""
from .base import Base, BaseModel
from .budget import Budget
from .category import Category
from .expense import Expense
from .receipt import Receipt
from .recurring_expense import RecurringExpense
from .user import User

# Model registry - import order matters for foreign key relationships
__all__ = [
    "Base",
    "BaseModel",
    "User",
    "Category",
    "Expense",
    "Receipt",
    "Budget",
    "RecurringExpense",
]

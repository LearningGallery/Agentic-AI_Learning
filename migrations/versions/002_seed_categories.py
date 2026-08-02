"""Seed default categories

Revision ID: 002
Revises: 001
Create Date: 2026-08-02 08:12:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import table, column


# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Seed default expense categories."""

    # Define categories table for bulk insert
    categories_table = table(
        'categories',
        column('name', sa.String),
        column('slug', sa.String),
        column('description', sa.Text),
        column('icon', sa.String),
        column('color', sa.String),
        column('is_active', sa.Boolean),
        column('is_system', sa.Boolean),
        column('sort_order', sa.Integer),
    )

    # Default categories with icons and colors
    default_categories = [
        {
            'name': 'Food & Dining',
            'slug': 'food-dining',
            'description': 'Groceries, restaurants, cafes, and food delivery',
            'icon': '🍽️',
            'color': '#EF4444',
            'is_active': True,
            'is_system': True,
            'sort_order': 1,
        },
        {
            'name': 'Transport',
            'slug': 'transport',
            'description': 'Public transit, fuel, parking, ride-sharing, and vehicle maintenance',
            'icon': '🚗',
            'color': '#3B82F6',
            'is_active': True,
            'is_system': True,
            'sort_order': 2,
        },
        {
            'name': 'Bills & Utilities',
            'slug': 'bills-utilities',
            'description': 'Electricity, water, gas, internet, phone, and other utility bills',
            'icon': '📄',
            'color': '#F59E0B',
            'is_active': True,
            'is_system': True,
            'sort_order': 3,
        },
        {
            'name': 'Healthcare',
            'slug': 'healthcare',
            'description': 'Medical expenses, pharmacy, insurance, and wellness',
            'icon': '⚕️',
            'color': '#10B981',
            'is_active': True,
            'is_system': True,
            'sort_order': 4,
        },
        {
            'name': 'Entertainment',
            'slug': 'entertainment',
            'description': 'Movies, concerts, streaming services, and leisure activities',
            'icon': '🎬',
            'color': '#8B5CF6',
            'is_active': True,
            'is_system': True,
            'sort_order': 5,
        },
        {
            'name': 'Shopping',
            'slug': 'shopping',
            'description': 'Clothing, electronics, home goods, and personal items',
            'icon': '🛍️',
            'color': '#EC4899',
            'is_active': True,
            'is_system': True,
            'sort_order': 6,
        },
        {
            'name': 'Education',
            'slug': 'education',
            'description': 'Tuition, courses, books, and educational materials',
            'icon': '📚',
            'color': '#6366F1',
            'is_active': True,
            'is_system': True,
            'sort_order': 7,
        },
        {
            'name': 'Housing',
            'slug': 'housing',
            'description': 'Rent, mortgage, property tax, and home maintenance',
            'icon': '🏠',
            'color': '#14B8A6',
            'is_active': True,
            'is_system': True,
            'sort_order': 8,
        },
        {
            'name': 'Personal Care',
            'slug': 'personal-care',
            'description': 'Salon, spa, grooming, and personal hygiene products',
            'icon': '💅',
            'color': '#F43F5E',
            'is_active': True,
            'is_system': True,
            'sort_order': 9,
        },
        {
            'name': 'Travel',
            'slug': 'travel',
            'description': 'Flights, hotels, vacation, and travel expenses',
            'icon': '✈️',
            'color': '#06B6D4',
            'is_active': True,
            'is_system': True,
            'sort_order': 10,
        },
        {
            'name': 'Insurance',
            'slug': 'insurance',
            'description': 'Life, health, vehicle, and other insurance premiums',
            'icon': '🛡️',
            'color': '#84CC16',
            'is_active': True,
            'is_system': True,
            'sort_order': 11,
        },
        {
            'name': 'Gifts & Donations',
            'slug': 'gifts-donations',
            'description': 'Gifts, charity, and charitable donations',
            'icon': '🎁',
            'color': '#A855F7',
            'is_active': True,
            'is_system': True,
            'sort_order': 12,
        },
        {
            'name': 'Savings & Investments',
            'slug': 'savings-investments',
            'description': 'Savings accounts, stocks, bonds, and investment contributions',
            'icon': '💰',
            'color': '#22C55E',
            'is_active': True,
            'is_system': True,
            'sort_order': 13,
        },
        {
            'name': 'Other',
            'slug': 'other',
            'description': 'Miscellaneous expenses that do not fit other categories',
            'icon': '📌',
            'color': '#6B7280',
            'is_active': True,
            'is_system': True,
            'sort_order': 99,
        },
    ]

    # Insert categories
    op.bulk_insert(categories_table, default_categories)


def downgrade() -> None:
    """Remove seeded categories."""
    op.execute(
        """
        DELETE FROM categories
        WHERE is_system = true
        AND slug IN (
            'food-dining', 'transport', 'bills-utilities', 'healthcare',
            'entertainment', 'shopping', 'education', 'housing',
            'personal-care', 'travel', 'insurance', 'gifts-donations',
            'savings-investments', 'other'
        )
        """
    )

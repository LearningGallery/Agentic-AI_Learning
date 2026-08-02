"""Add currency column to expenses

Revision ID: 003
Revises: 002
Create Date: 2026-08-02 12:00:00.000000

Adds multi-currency support to the expenses table. Existing rows
default to 'INR' so no data migration is required.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '003'
down_revision: Union[str, None] = '002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add the currency column with a server default of 'INR'."""
    op.add_column(
        'expenses',
        sa.Column(
            'currency',
            sa.String(length=3),
            nullable=False,
            server_default='INR',
            comment='Currency code: INR, USD, EUR, GBP'
        ),
    )


def downgrade() -> None:
    """Remove the currency column."""
    op.drop_column('expenses', 'currency')

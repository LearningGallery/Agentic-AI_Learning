"""Initial database schema with all tables

Revision ID: 001
Revises:
Create Date: 2026-08-02 08:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all tables with proper indexes and constraints."""

    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, comment='Primary key'),
        sa.Column('name', sa.String(length=255), nullable=False, comment="User's full name"),
        sa.Column('email', sa.String(length=255), nullable=False, comment="User's email address (unique when not deleted)"),
        sa.Column('password_hash', sa.String(length=255), nullable=False, comment='Hashed password'),
        sa.Column('avatar_url', sa.Text(), nullable=True, comment="URL to user's avatar image"),
        sa.Column('bio', sa.Text(), nullable=True, comment='User biography'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true', comment='Account active status'),
        sa.Column('is_verified', sa.Boolean(), nullable=False, server_default='false', comment='Email verification status'),
        sa.Column('email_verified_at', sa.DateTime(timezone=True), nullable=True, comment='Email verification timestamp'),
        sa.Column('role', sa.String(length=50), nullable=False, server_default='user', comment='User role: user, admin, premium'),
        sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True, comment='Last successful login timestamp'),
        sa.Column('failed_login_attempts', sa.Integer(), nullable=False, server_default='0', comment='Count of failed login attempts'),
        sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True, comment='Account lock expiration timestamp'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record creation timestamp'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record last update timestamp'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True, comment='Soft delete timestamp (NULL = active)'),
        sa.Column('created_by', sa.Integer(), nullable=True, comment='User ID who created this record'),
        sa.Column('updated_by', sa.Integer(), nullable=True, comment='User ID who last updated this record'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1', comment='Version number for optimistic locking'),
        sa.CheckConstraint("email LIKE '%_@_%'", name='valid_email'),
        sa.CheckConstraint("LENGTH(name) >= 2", name='min_name_length'),
        sa.PrimaryKeyConstraint('id'),
        comment='Application users with authentication'
    )
    op.create_index('idx_users_email_not_deleted', 'users', ['email'], unique=True, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index(op.f('ix_users_created_at'), 'users', ['created_at'], unique=False)
    op.create_index(op.f('ix_users_deleted_at'), 'users', ['deleted_at'], unique=False)
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=False)
    op.create_index(op.f('ix_users_is_active'), 'users', ['is_active'], unique=False)
    op.create_index(op.f('ix_users_role'), 'users', ['role'], unique=False)

    # Create categories table
    op.create_table(
        'categories',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, comment='Primary key'),
        sa.Column('name', sa.String(length=100), nullable=False, comment='Category name (unique when not deleted)'),
        sa.Column('slug', sa.String(length=100), nullable=False, comment='URL-friendly category identifier'),
        sa.Column('description', sa.Text(), nullable=True, comment='Category description'),
        sa.Column('icon', sa.String(length=50), nullable=True, comment='Icon name or emoji'),
        sa.Column('color', sa.String(length=7), nullable=False, server_default='#6B7280', comment='Hex color code (e.g., #FF5733)'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true', comment='Whether category is available for selection'),
        sa.Column('is_system', sa.Boolean(), nullable=False, server_default='false', comment='Whether category is system-defined (cannot be deleted)'),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0', comment='Display order (lower numbers first)'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record creation timestamp'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record last update timestamp'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True, comment='Soft delete timestamp (NULL = active)'),
        sa.Column('created_by', sa.Integer(), nullable=True, comment='User ID who created this record'),
        sa.Column('updated_by', sa.Integer(), nullable=True, comment='User ID who last updated this record'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1', comment='Version number for optimistic locking'),
        sa.CheckConstraint("LENGTH(name) >= 2", name='min_category_name_length'),
        sa.PrimaryKeyConstraint('id'),
        comment='Expense categories for classification'
    )
    op.create_index('idx_categories_active', 'categories', ['is_active'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_categories_name_not_deleted', 'categories', ['name'], unique=True, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index(op.f('ix_categories_created_at'), 'categories', ['created_at'], unique=False)
    op.create_index(op.f('ix_categories_deleted_at'), 'categories', ['deleted_at'], unique=False)
    op.create_index(op.f('ix_categories_name'), 'categories', ['name'], unique=False)
    op.create_index(op.f('ix_categories_slug'), 'categories', ['slug'], unique=False)

    # Create expenses table
    op.create_table(
        'expenses',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, comment='Primary key'),
        sa.Column('user_id', sa.Integer(), nullable=False, comment='Owner user ID'),
        sa.Column('category_id', sa.Integer(), nullable=False, comment='Expense category ID'),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False, comment='Expense amount'),
        sa.Column('date', sa.Date(), nullable=False, comment='Expense date'),
        sa.Column('description', sa.Text(), nullable=True, comment='Expense description or notes'),
        sa.Column('merchant', sa.String(length=255), nullable=True, comment='Merchant or vendor name'),
        sa.Column('payment_method', sa.String(length=50), nullable=True, comment='Payment method: cash, credit_card, debit_card, etc.'),
        sa.Column('reference_number', sa.String(length=100), nullable=True, comment='Transaction reference or receipt number'),
        sa.Column('tags', sa.Text(), nullable=True, comment='Comma-separated tags'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record creation timestamp'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record last update timestamp'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True, comment='Soft delete timestamp (NULL = active)'),
        sa.Column('created_by', sa.Integer(), nullable=True, comment='User ID who created this record'),
        sa.Column('updated_by', sa.Integer(), nullable=True, comment='User ID who last updated this record'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1', comment='Version number for optimistic locking'),
        sa.CheckConstraint('amount > 0', name='positive_amount'),
        sa.CheckConstraint('LENGTH(description) <= 500', name='max_description_length'),
        sa.ForeignKeyConstraint(['category_id'], ['categories.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        comment='User expense transactions'
    )
    op.create_index('idx_expenses_category', 'expenses', ['category_id'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_expenses_date', 'expenses', ['date'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_expenses_user_created', 'expenses', ['user_id', 'created_at'], unique=False)
    op.create_index('idx_expenses_user_date', 'expenses', ['user_id', 'date'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index(op.f('ix_expenses_category_id'), 'expenses', ['category_id'], unique=False)
    op.create_index(op.f('ix_expenses_created_at'), 'expenses', ['created_at'], unique=False)
    op.create_index(op.f('ix_expenses_date'), 'expenses', ['date'], unique=False)
    op.create_index(op.f('ix_expenses_deleted_at'), 'expenses', ['deleted_at'], unique=False)
    op.create_index(op.f('ix_expenses_user_id'), 'expenses', ['user_id'], unique=False)

    # Create budgets table
    op.create_table(
        'budgets',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, comment='Primary key'),
        sa.Column('user_id', sa.Integer(), nullable=False, comment='Owner user ID'),
        sa.Column('category_id', sa.Integer(), nullable=False, comment='Budget category ID'),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False, comment='Budget limit amount'),
        sa.Column('period', sa.String(length=20), nullable=False, comment='Budget period: daily, weekly, monthly, yearly'),
        sa.Column('start_date', sa.Date(), nullable=False, comment='Budget start date'),
        sa.Column('end_date', sa.Date(), nullable=False, comment='Budget end date'),
        sa.Column('alert_threshold', sa.Integer(), nullable=False, server_default='80', comment='Alert when spending reaches this percentage (0-100)'),
        sa.Column('alert_sent', sa.Boolean(), nullable=False, server_default='false', comment='Whether alert has been sent for current period'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record creation timestamp'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record last update timestamp'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True, comment='Soft delete timestamp (NULL = active)'),
        sa.Column('created_by', sa.Integer(), nullable=True, comment='User ID who created this record'),
        sa.Column('updated_by', sa.Integer(), nullable=True, comment='User ID who last updated this record'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1', comment='Version number for optimistic locking'),
        sa.CheckConstraint('amount > 0', name='positive_budget_amount'),
        sa.CheckConstraint('alert_threshold >= 0 AND alert_threshold <= 100', name='valid_alert_threshold'),
        sa.CheckConstraint("period IN ('daily', 'weekly', 'monthly', 'yearly')", name='valid_budget_period'),
        sa.ForeignKeyConstraint(['category_id'], ['categories.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        comment='User budget limits by category'
    )
    op.create_index('idx_budgets_active', 'budgets', ['user_id', 'start_date', 'end_date'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_budgets_user_category', 'budgets', ['user_id', 'category_id', 'period', 'start_date'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index(op.f('ix_budgets_category_id'), 'budgets', ['category_id'], unique=False)
    op.create_index(op.f('ix_budgets_created_at'), 'budgets', ['created_at'], unique=False)
    op.create_index(op.f('ix_budgets_deleted_at'), 'budgets', ['deleted_at'], unique=False)
    op.create_index(op.f('ix_budgets_end_date'), 'budgets', ['end_date'], unique=False)
    op.create_index(op.f('ix_budgets_start_date'), 'budgets', ['start_date'], unique=False)
    op.create_index(op.f('ix_budgets_user_id'), 'budgets', ['user_id'], unique=False)

    # Create recurring_expenses table
    op.create_table(
        'recurring_expenses',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, comment='Primary key'),
        sa.Column('user_id', sa.Integer(), nullable=False, comment='Owner user ID'),
        sa.Column('category_id', sa.Integer(), nullable=False, comment='Expense category ID'),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False, comment='Recurring expense amount'),
        sa.Column('description', sa.Text(), nullable=True, comment='Expense description'),
        sa.Column('merchant', sa.String(length=255), nullable=True, comment='Merchant name'),
        sa.Column('frequency', sa.String(length=20), nullable=False, comment='Frequency: daily, weekly, biweekly, monthly, quarterly, yearly'),
        sa.Column('interval', sa.Integer(), nullable=False, server_default='1', comment='Interval multiplier (e.g., every 2 weeks)'),
        sa.Column('start_date', sa.Date(), nullable=False, comment='First occurrence date'),
        sa.Column('end_date', sa.Date(), nullable=True, comment='Last occurrence date (NULL = indefinite)'),
        sa.Column('next_date', sa.Date(), nullable=False, comment='Next scheduled occurrence'),
        sa.Column('last_generated', sa.Date(), nullable=True, comment='Last date expense was generated'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true', comment='Whether recurrence is active'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record creation timestamp'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record last update timestamp'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True, comment='Soft delete timestamp (NULL = active)'),
        sa.Column('created_by', sa.Integer(), nullable=True, comment='User ID who created this record'),
        sa.Column('updated_by', sa.Integer(), nullable=True, comment='User ID who last updated this record'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1', comment='Version number for optimistic locking'),
        sa.CheckConstraint('amount > 0', name='positive_recurring_amount'),
        sa.CheckConstraint("frequency IN ('daily', 'weekly', 'biweekly', 'monthly', 'quarterly', 'yearly')", name='valid_frequency'),
        sa.CheckConstraint('interval > 0', name='positive_interval'),
        sa.ForeignKeyConstraint(['category_id'], ['categories.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        comment='Recurring expense templates'
    )
    op.create_index('idx_recurring_next_date', 'recurring_expenses', ['next_date', 'is_active'], unique=False, postgresql_where=sa.text('deleted_at IS NULL AND is_active = true'))
    op.create_index('idx_recurring_user_active', 'recurring_expenses', ['user_id', 'is_active'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index(op.f('ix_recurring_expenses_category_id'), 'recurring_expenses', ['category_id'], unique=False)
    op.create_index(op.f('ix_recurring_expenses_created_at'), 'recurring_expenses', ['created_at'], unique=False)
    op.create_index(op.f('ix_recurring_expenses_deleted_at'), 'recurring_expenses', ['deleted_at'], unique=False)
    op.create_index(op.f('ix_recurring_expenses_is_active'), 'recurring_expenses', ['is_active'], unique=False)
    op.create_index(op.f('ix_recurring_expenses_next_date'), 'recurring_expenses', ['next_date'], unique=False)
    op.create_index(op.f('ix_recurring_expenses_start_date'), 'recurring_expenses', ['start_date'], unique=False)
    op.create_index(op.f('ix_recurring_expenses_user_id'), 'recurring_expenses', ['user_id'], unique=False)

    # Create receipts table
    op.create_table(
        'receipts',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, comment='Primary key'),
        sa.Column('expense_id', sa.Integer(), nullable=False, comment='Associated expense ID'),
        sa.Column('file_name', sa.String(length=255), nullable=False, comment='Original file name'),
        sa.Column('file_path', sa.Text(), nullable=False, comment='Storage path or URL'),
        sa.Column('file_size', sa.BigInteger(), nullable=False, comment='File size in bytes'),
        sa.Column('mime_type', sa.String(length=100), nullable=False, comment='MIME type (e.g., image/jpeg, application/pdf)'),
        sa.Column('thumbnail_path', sa.Text(), nullable=True, comment='Path to thumbnail image'),
        sa.Column('ocr_text', sa.Text(), nullable=True, comment='Extracted text from OCR'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record creation timestamp'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Record last update timestamp'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True, comment='Soft delete timestamp (NULL = active)'),
        sa.Column('created_by', sa.Integer(), nullable=True, comment='User ID who created this record'),
        sa.Column('updated_by', sa.Integer(), nullable=True, comment='User ID who last updated this record'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1', comment='Version number for optimistic locking'),
        sa.CheckConstraint('file_size > 0', name='positive_file_size'),
        sa.CheckConstraint('file_size <= 10485760', name='max_file_size_10mb'),
        sa.ForeignKeyConstraint(['expense_id'], ['expenses.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('expense_id'),
        comment='Receipt attachments for expenses'
    )
    op.create_index('idx_receipts_expense', 'receipts', ['expense_id'], unique=True, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index(op.f('ix_receipts_created_at'), 'receipts', ['created_at'], unique=False)
    op.create_index(op.f('ix_receipts_deleted_at'), 'receipts', ['deleted_at'], unique=False)


def downgrade() -> None:
    """Drop all tables."""
    op.drop_table('receipts')
    op.drop_table('recurring_expenses')
    op.drop_table('budgets')
    op.drop_table('expenses')
    op.drop_table('categories')
    op.drop_table('users')

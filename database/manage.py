#!/usr/bin/env python3
"""
Database management CLI tool.

Provides commands for initializing, migrating, seeding, and managing
the Spendly database.
"""
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

import click
from sqlalchemy import text

from config import Config
from database import close_db, create_db_engine, get_db_session, init_db
from models import Base, Category, Expense, User


@click.group()
def cli():
    """Spendly database management commands."""
    pass


@cli.command()
@click.option('--drop', is_flag=True, help='Drop existing tables before creating')
def init(drop: bool):
    """Initialize database schema (create all tables)."""
    config = Config()
    engine = create_db_engine(config)

    if drop:
        click.confirm(
            '⚠️  This will DROP all existing tables. Are you sure?',
            abort=True
        )
        Base.metadata.drop_all(engine)
        click.echo('✓ Dropped existing tables')

    Base.metadata.create_all(engine)
    click.echo('✓ Database schema initialized')


@cli.command()
def seed():
    """Seed database with default categories and demo data."""
    init_db()

    # Ensure tables exist before seeding
    from models import Base
    from database.connection import get_engine
    Base.metadata.create_all(get_engine())

    with get_db_session() as session:
        # Check if categories already exist
        existing = session.query(Category).filter(
            Category.is_system == True
        ).count()

        if existing > 0:
            click.echo('Categories already seeded. Skipping category seed.')
        else:
            # Seed categories
            categories_data = [
                ('Food & Dining', 'food-dining', '🍽️', '#EF4444', 1),
                ('Transport', 'transport', '🚗', '#3B82F6', 2),
                ('Bills & Utilities', 'bills-utilities', '📄', '#F59E0B', 3),
                ('Healthcare', 'healthcare', '⚕️', '#10B981', 4),
                ('Entertainment', 'entertainment', '🎬', '#8B5CF6', 5),
                ('Shopping', 'shopping', '🛍️', '#EC4899', 6),
                ('Education', 'education', '📚', '#6366F1', 7),
                ('Housing', 'housing', '🏠', '#14B8A6', 8),
                ('Personal Care', 'personal-care', '💅', '#F43F5E', 9),
                ('Travel', 'travel', '✈️', '#06B6D4', 10),
                ('Insurance', 'insurance', '🛡️', '#84CC16', 11),
                ('Gifts & Donations', 'gifts-donations', '🎁', '#A855F7', 12),
                ('Savings & Investments', 'savings-investments', '💰', '#22C55E', 13),
                ('Other', 'other', '📌', '#6B7280', 99),
            ]

            for name, slug, icon, color, sort_order in categories_data:
                category = Category(
                    name=name,
                    slug=slug,
                    icon=icon,
                    color=color,
                    is_active=True,
                    is_system=True,
                    sort_order=sort_order
                )
                session.add(category)

            session.commit()
            click.echo(f'✓ Seeded {len(categories_data)} categories')

        # Check if demo user exists
        demo_user = session.query(User).filter(
            User.email == 'demo@spendly.com',
            User.deleted_at.is_(None)
        ).first()

        if demo_user:
            click.echo('Demo user already exists. Skipping user seed.')
        else:
            # Create demo user
            demo_user = User(
                name='Demo User',
                email='demo@spendly.com',
                is_active=True,
                is_verified=True
            )
            demo_user.set_password('DemoPass123')
            session.add(demo_user)
            session.flush()
            click.echo('✓ Created demo user (email: demo@spendly.com, password: DemoPass123)')

            # Seed sample expenses referencing categories
            from datetime import date, timedelta
            from decimal import Decimal
            import random as rnd

            category_records = session.query(Category).filter(
                Category.is_system == True,
                Category.name.in_([
                    'Food & Dining', 'Transport', 'Bills & Utilities',
                    'Healthcare', 'Entertainment', 'Shopping',
                ])
            ).all()

            if category_records:
                today = date.today()
                category_map = {c.name: c.id for c in category_records}

                sample_data = [
                    ('Food & Dining', 'Groceries',       45.50,  1),
                    ('Transport',      'Bus pass',        12.00,  3),
                    ('Bills & Utilities', 'Electricity bill', 89.99,  5),
                    ('Healthcare',     'Pharmacy',        25.00,  7),
                    ('Entertainment',  'Movie night',     60.00, 10),
                    ('Shopping',       'New shoes',      150.00, 12),
                    ('Food & Dining',  'Coffee',           8.75, 15),
                    ('Food & Dining',  'Lunch out',       32.00, 20),
                ]

                for cat_name, desc, amt, day_offset in sample_data:
                    if cat_name in category_map:
                        exp = Expense(
                            user_id=demo_user.id,
                            category_id=category_map[cat_name],
                            amount=Decimal(str(amt)),
                            date=today - timedelta(days=day_offset),
                            description=desc,
                        )
                        session.add(exp)

                click.echo('✓ Seeded sample expenses')

            session.commit()

    close_db()
    click.echo('✓ Database seeded successfully')


@cli.command()
def reset():
    """Reset database (drop all tables and reinitialize)."""
    click.confirm(
        '⚠️  This will DELETE ALL DATA. Are you sure?',
        abort=True
    )

    config = Config()
    engine = create_db_engine(config)

    Base.metadata.drop_all(engine)
    click.echo('✓ Dropped all tables')

    Base.metadata.create_all(engine)
    click.echo('✓ Recreated schema')

    # Run seed
    ctx = click.get_current_context()
    ctx.invoke(seed)


@cli.command()
def status():
    """Show database connection status and table information."""
    config = Config()
    engine = create_db_engine(config)

    click.echo(f'Database URL: {config.SQLALCHEMY_DATABASE_URI}')
    click.echo(f'Environment: {config.ENV}')
    click.echo()

    try:
        with engine.connect() as conn:
            # Test connection
            result = conn.execute(text("SELECT 1"))
            click.echo('✓ Database connection successful')

            # Get table counts
            click.echo('\nTable Statistics:')
            click.echo('-' * 50)

            for table in ['users', 'categories', 'expenses', 'budgets', 'recurring_expenses', 'receipts']:
                try:
                    result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.scalar()
                    click.echo(f'{table:20} {count:>10} rows')
                except Exception as e:
                    click.echo(f'{table:20} {"Table does not exist":>10}')

    except Exception as e:
        click.echo(f'✗ Database connection failed: {e}')
        sys.exit(1)

    finally:
        engine.dispose()


@cli.command()
@click.argument('email')
@click.argument('password')
@click.option('--name', default='Test User', help='User full name')
@click.option('--admin', is_flag=True, help='Create as admin user')
def create_user(email: str, password: str, name: str, admin: bool):
    """Create a new user."""
    init_db()

    with get_db_session() as session:
        # Check if user exists
        existing = session.query(User).filter(
            User.email == email.lower(),
            User.deleted_at.is_(None)
        ).first()

        if existing:
            click.echo(f'✗ User with email {email} already exists')
            sys.exit(1)

        # Create user
        user = User(
            name=name,
            email=email.lower(),
            is_active=True,
            is_verified=True,
            role='admin' if admin else 'user'
        )
        user.set_password(password)

        session.add(user)
        session.commit()

        click.echo(f'✓ Created user: {email} (ID: {user.id}, Role: {user.role})')

    close_db()


@cli.command()
@click.option('--tables', help='Comma-separated list of tables to clear')
def clear(tables: str | None):
    """Clear data from tables (keeps schema)."""
    init_db()

    if tables:
        table_list = [t.strip() for t in tables.split(',')]
    else:
        table_list = ['receipts', 'recurring_expenses', 'budgets', 'expenses', 'categories', 'users']
        click.confirm(
            f'⚠️  This will clear ALL tables: {", ".join(table_list)}. Continue?',
            abort=True
        )

    with get_db_session() as session:
        for table in table_list:
            try:
                session.execute(text(f'DELETE FROM {table}'))
                click.echo(f'✓ Cleared table: {table}')
            except Exception as e:
                click.echo(f'✗ Error clearing {table}: {e}')

        session.commit()

    close_db()
    click.echo('✓ Tables cleared')


if __name__ == '__main__':
    cli()

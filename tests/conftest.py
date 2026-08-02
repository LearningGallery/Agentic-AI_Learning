"""
Pytest fixtures for Spendly tests.

Provides isolated test database and authentication helpers
for integration tests against the Flask application.
"""
import re
import tempfile
from pathlib import Path

import pytest

from config import TestingConfig
from models import Base, Category, Expense, User
from database.connection import init_db, get_engine, get_session_factory

# Ensure models are registered before metadata operations
from models import *  # noqa: F401,F403


@pytest.fixture()
def app():
    """Create a Flask app configured for testing with an isolated DB."""
    # Use a temp file DB (in-memory with SQLite has connection-isolation issues)
    test_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    test_db.close()

    class _TestConfig(TestingConfig):
        DATABASE_URL = f"sqlite:///{test_db.name}"
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{test_db.name}"
        TESTING = True
        WTF_CSRF_ENABLED = False
        RATELIMIT_ENABLED = False
        SECRET_KEY = "test-secret-key"
        SESSION_COOKIE_SECURE = False

    from app import create_app

    created_app = create_app(config_class_override=_TestConfig)
    yield created_app

    # Cleanup
    Path(test_db.name).unlink(missing_ok=True)


@pytest.fixture()
def client(app):
    """Test client for the application."""
    return app.test_client()


@pytest.fixture()
def runner(app):
    """CLI test runner."""
    return app.test_cli_runner()


@pytest.fixture()
def database(app):
    """Fresh, seeded database session via transaction rollback."""
    with app.app_context():
        yield get_session_factory()()


@pytest.fixture()
def session(database):
    """Alias for database fixture."""
    return database


def _create_categories(sess):
    """Create the standard set of categories."""
    import models as m

    cats = {
        "Food & Dining": ("food-dining", "#EF4444", 1),
        "Transport": ("transport", "#3B82F6", 2),
        "Bills & Utilities": ("bills-utilities", "#F59E0B", 3),
        "Entertainment": ("entertainment", "#8B5CF6", 5),
        "Shopping": ("shopping", "#EC4899", 6),
    }
    objs = {}
    for name, (slug, color, sort_order) in cats.items():
        c = m.Category(
            name=name, slug=slug, color=color, is_active=True,
            is_system=True, sort_order=sort_order,
        )
        sess.add(c)
        objs[name] = c
    sess.commit()
    return objs


@pytest.fixture()
def categories(app, session):
    """Create standard categories in the test DB."""
    with app.app_context():
        return _create_categories(session)


@pytest.fixture()
def demo_user(app, session):
    """Create a demo user in the test database."""
    from models import User

    with app.app_context():
        user = User(name="Demo User", email="demo@spendly.com",
                    is_active=True, is_verified=True)
        user.set_password("DemoPass123")
        session.add(user)
        session.commit()
        user_id = user.id
    return {"id": user_id, "email": "demo@spendly.com", "password": "DemoPass123"}


@pytest.fixture()
def logged_in_client(client, demo_user):
    """Client authenticated as the demo user."""
    client.post("/login", data={
        "email": demo_user["email"],
        "password": demo_user["password"],
    }, follow_redirects=True)
    return client


def create_expense(session, user_id, category, amount, date_str, description):
    """Helper to create an expense record."""
    from datetime import datetime
    from decimal import Decimal

    exp_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    assert category.id
    return Expense(
        user_id=user_id, category_id=category.id,
        amount=Decimal(str(amount)), date=exp_date, description=description,
    )


@pytest.fixture()
def sample_expenses(app, session, demo_user, categories):
    """Seed a set of expenses across two periods for the demo user.

    All dates are in the past relative to today (2026-08-02).
    Group A: July 1-10, Group B: July 20-30.
    Filtering on start_date=2026-07-20 isolates Group B.
    """
    with app.app_context():
        rows = [
            # (category_key, amount, date, description)
            ("Food & Dining",    50.0,  "2026-07-01", "Groceries"),
            ("Transport",        30.0,  "2026-07-05", "Gas"),
            ("Shopping",        100.0,  "2026-07-10", "Clothes"),
            ("Entertainment",    75.0,  "2026-07-20", "Concert"),
            ("Food & Dining",    40.0,  "2026-07-25", "Restaurant"),
            ("Bills & Utilities", 60.0, "2026-07-28", "Internet"),
        ]
        for key, amount, date_str, desc in rows:
            exp = create_expense(
                session, demo_user["id"], categories[key], amount, date_str, desc
            )
            session.add(exp)
        session.commit()
    return rows
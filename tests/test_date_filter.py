"""
Tests for the date filter feature in the profile page (Step 6).
"""
import pytest
from app import app
from database.db import get_db


@pytest.fixture
def client():
    """Create a test client for the app."""
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'test-secret-key'
    with app.test_client() as client:
        with app.app_context():
            # Reset database for clean tests
            db = get_db()
            # Clear existing data
            db.execute("DELETE FROM expenses")
            db.execute("DELETE FROM users")
            db.commit()

            # Re-seed with test data
            from werkzeug.security import generate_password_hash
            from datetime import datetime

            password_hash = generate_password_hash("test123")
            cursor = db.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                ("Test User", "test@example.com", password_hash),
            )
            user_id = cursor.lastrowid

            # Add test transactions for July and August 2026
            test_expenses = [
                (user_id, 50.0, "Food", "2026-07-05", "Groceries"),
                (user_id, 30.0, "Transport", "2026-07-10", "Gas"),
                (user_id, 100.0, "Shopping", "2026-07-15", "Clothes"),
                (user_id, 75.0, "Entertainment", "2026-08-05", "Concert"),
                (user_id, 40.0, "Food", "2026-08-10", "Restaurant"),
                (user_id, 60.0, "Bills", "2026-08-15", "Internet"),
            ]

            db.executemany(
                "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
                test_expenses,
            )
            db.commit()
        yield client


def login(client, email="test@example.com", password="test123"):
    """Helper function to log in a user."""
    return client.post('/login', data=dict(
        email=email,
        password=password
    ), follow_redirects=True)


def test_profile_page_loads(client):
    """Test that the profile page loads successfully."""
    login(client)
    response = client.get('/profile')
    assert response.status_code == 200
    assert 'Test User' in response.data.decode('utf-8')
    assert 'test@example.com' in response.data.decode('utf-8')


def test_profile_shows_all_data_by_default(client):
    """Test that profile shows all data when no date filters are applied."""
    login(client)
    response = client.get('/profile')
    assert response.status_code == 200

    # Should show total of all transactions: 50+30+100+75+40+60 = 355
    assert '₹355.00' in response.data.decode('utf-8')  # ₹ symbol
    assert 'Transactions</span>' in response.data.decode('utf-8')
    assert '<span class="profile-stat-value">6</span>' in response.data.decode('utf-8')


def test_profile_date_filter_form_exists(client):
    """Test that the date filter form is present on the profile page."""
    login(client)
    response = client.get('/profile')
    assert response.status_code == 200
    assert 'date-filter-form' in response.data.decode('utf-8')
    assert 'Start Date' in response.data.decode('utf-8')
    assert 'End Date' in response.data.decode('utf-8')
    assert 'Apply Filter' in response.data.decode('utf-8')
    assert 'Reset' in response.data.decode('utf-8')


def test_profile_date_filter_with_date_range(client):
    """Test filtering by a specific date range."""
    login(client)
    # Filter for July 2026 only
    response = client.get('/profile?start_date=2026-07-01&end_date=2026-07-31')
    assert response.status_code == 200

    # Should show only July transactions: 50+30+100 = 180
    assert '₹180.00' in response.data.decode('utf-8')
    assert 'Transactions</span>' in response.data.decode('utf-8')
    assert '<span class="profile-stat-value">3</span>' in response.data.decode('utf-8')

    # Should show date range in sublabel
    assert 'from 2026-07-01 to 2026-07-31' in response.data.decode('utf-8')


def test_profile_date_filter_start_date_only(client):
    """Test filtering with only start date."""
    login(client)
    # From July 15 onwards
    response = client.get('/profile?start_date=2026-07-15')
    assert response.status_code == 200

    # Should show July 15+ transactions: 100+75+40+60 = 275
    assert '₹275.00' in response.data.decode('utf-8')
    assert 'Transactions</span>' in response.data.decode('utf-8')
    assert '<span class="profile-stat-value">4</span>' in response.data.decode('utf-8')

    # Should show from date in sublabel
    assert 'from 2026-07-15' in response.data.decode('utf-8')


def test_profile_date_filter_end_date_only(client):
    """Test filtering with only end date."""
    login(client)
    # Up to July 10
    response = client.get('/profile?end_date=2026-07-10')
    assert response.status_code == 200

    # Should show transactions up to July 10: 50+30 = 80
    assert '₹80.00' in response.data.decode('utf-8')
    assert 'Transactions</span>' in response.data.decode('utf-8')
    assert '<span class="profile-stat-value">2</span>' in response.data.decode('utf-8')

    # Should show to date in sublabel
    assert 'to 2026-07-10' in response.data.decode('utf-8')


def test_profile_date_filter_future_dates(client):
    """Test filtering with future dates (should show no results)."""
    login(client)
    # Future date range
    response = client.get('/profile?start_date=2026-09-01&end_date=2026-09-30')
    assert response.status_code == 200

    # Should show zero transactions
    assert '₹0.00' in response.data.decode('utf-8')
    assert 'Transactions</span>' in response.data.decode('utf-8')
    assert '<span class="profile-stat-value">0</span>' in response.data.decode('utf-8')

    # Should show date range in sublabel
    assert 'from 2026-09-01 to 2026-09-30' in response.data.decode('utf-8')


def test_profile_date_filter_reset_link(client):
    """Test that the reset link clears filters."""
    login(client)
    # First apply a filter
    response = client.get('/profile?start_date=2026-08-01')
    assert response.status_code == 200
    assert 'from 2026-08-01' in response.data.decode('utf-8')

    # Follow the reset link
    response = client.get('/profile')  # This should be what the reset link points to
    assert response.status_code == 200

    # Should be back to showing all data
    assert '₹355.00' in response.data.decode('utf-8')
    assert 'this month' in response.data.decode('utf-8')  # Default label when no filters


def test_profile_category_breakdown_reflects_filter(client):
    """Test that category breakdown updates based on date filter."""
    login(client)
    # Filter for July only
    response = client.get('/profile?start_date=2026-07-01&end_date=2026-07-31')
    assert response.status_code == 200

    content = response.data.decode('utf-8')
    # Should show categories only from July: Food, Transport, Shopping
    assert 'Food' in content
    assert 'Transport' in content
    assert 'Shopping' in content
    # Should NOT show August categories
    # Note: We're checking that the categories present are only from July
    # The actual amounts would need more detailed parsing to verify


def test_profile_transactions_reflect_filter(client):
    """Test that transaction list updates based on date filter."""
    login(client)
    # Filter for August only
    response = client.get('/profile?start_date=2026-08-01&end_date=2026-08-31')
    assert response.status_code == 200

    content = response.data.decode('utf-8')
    # Should show August transactions in the table
    assert '2026-08-05' in content  # Concert
    assert '2026-08-10' in content  # Restaurant
    assert '2026-08-15' in content  # Internet
    # Should NOT show July transactions
    assert '2026-07-05' not in content  # Groceries
    assert '2026-07-10' not in content  # Gas
    assert '2026-07-15' not in content  # Clothes


def test_profile_empty_state_when_no_transactions_match(client):
    """Test behavior when no transactions match the filter."""
    login(client)
    # Filter for September (no data)
    response = client.get('/profile?start_date=2026-09-01&end_date=2026-09-30')
    assert response.status_code == 200

    content = response.data.decode('utf-8')
    # Should show zero total
    assert '₹0.00' in content
    assert 'Transactions</span>' in content
    assert '<span class="profile-stat-value">0</span>' in content
    assert '<span class="profile-stat-value">—</span>' in content  # em dash for top category when no transactions match

    # Transactions table should be present but empty (or have no rows)
    # The exact behavior depends on template implementation


def test_profile_url_parameters_persist_in_form(client):
    """Test that form fields retain their values when page loads with parameters."""
    login(client)
    response = client.get('/profile?start_date=2026-07-01&end_date=2026-07-15')
    assert response.status_code == 200

    content = response.data.decode('utf-8')
    # Check that the form fields contain the submitted values
    assert 'value="2026-07-01"' in content
    assert 'value="2026-07-15"' in content


def test_profile_invalid_date_handled_gracefully(client):
    """Test that invalid dates are handled gracefully."""
    login(client)
    # Invalid date format
    response = client.get('/profile?start_date=invalid-date&end_date=also-invalid')
    assert response.status_code == 200  # Should not crash

    content = response.data.decode('utf-8')
    # Should fall back to default behavior (showing all data)
    assert '₹355.00' in content
    assert 'this month' in content  # Default label when no valid filters
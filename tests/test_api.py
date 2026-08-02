"""
Tests for the REST API layer (JWT authentication, CRUD, budgets).

Requires conftest fixtures (app, client, demo_user, categories).
"""
import pytest


def _login(client, email="demo@spendly.com", password="DemoPass123"):
    """Log in via the API and return the access token."""
    r = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert r.status_code == 200, f"Login failed: {r.get_data(as_text=True)}"
    return r.get_json()["data"]


@pytest.fixture()
def api_headers(app, client, demo_user, categories):
    """Return an Authorization header for an authenticated API user.

    Seeds a dedicated API user and depends on demo_user/categories so
    the fresh per-test DB has both a user and categories to reference.
    """
    with app.app_context():
        from database.queries import create_user

        try:
            create_user("API User", "api@example.com", "ApiPass123")
        except ValueError:
            pass

    r = client.post(
        "/api/auth/login",
        json={"email": "api@example.com", "password": "ApiPass123"},
    )
    assert r.status_code == 200
    access_token = r.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {access_token}"}


def _first_category_name(client, headers):
    """Return the name of the first seeded category."""
    r = client.get("/api/categories", headers=headers)
    data = r.get_json()["data"]
    assert len(data) > 0, "No categories seeded"
    return data[0]["name"]


# ------------------------------------------------------------------
# Authentication
# ------------------------------------------------------------------

def test_api_login_success(client, demo_user):
    data = _login(client, demo_user["email"], demo_user["password"])["user"]
    assert data["email"] == demo_user["email"]


def test_api_login_bad_password(client, demo_user):
    r = client.post(
        "/api/auth/login",
        json={"email": demo_user["email"], "password": "WrongPassword1"},
    )
    assert r.status_code == 401
    assert "error" in r.get_json()


def test_api_register_valid(client):
    r = client.post(
        "/api/auth/register",
        json={
            "name": "Test New User",
            "email": "new-registered@example.com",
            "password": "SecurePass123",
        },
    )
    assert r.status_code == 201
    assert "access_token" in r.get_json()["data"]


def test_api_register_duplicate_email(client, demo_user):
    r = client.post(
        "/api/auth/register",
        json={"name": "Duplicate", "email": demo_user["email"], "password": "Password123"},
    )
    assert r.status_code == 409


def test_api_register_weak_password(client):
    r = client.post(
        "/api/auth/register",
        json={"name": "Weak", "email": "weak@example.com", "password": "short"},
    )
    assert r.status_code == 400


def test_api_refresh_valid(client, demo_user):
    refresh_token = _login(client, demo_user["email"], demo_user["password"])["refresh_token"]
    r = client.post("/api/auth/refresh", headers={"Authorization": f"Bearer {refresh_token}"})
    assert r.status_code == 200
    assert "access_token" in r.get_json()["data"]


def test_api_me_requires_token(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401


def test_api_me_returns_profile(client, api_headers):
    r = client.get("/api/auth/me", headers=api_headers)
    assert r.status_code == 200
    assert r.get_json()["data"]["email"] == "api@example.com"


# ------------------------------------------------------------------
# Categories
# ------------------------------------------------------------------

def test_api_categories_requires_token(client):
    r = client.get("/api/categories")
    assert r.status_code == 401


def test_api_categories_list(client, api_headers):
    r = client.get("/api/categories", headers=api_headers)
    assert r.status_code == 200
    cats = r.get_json()["data"]
    assert isinstance(cats, list)
    assert len(cats) > 0
    assert "name" in cats[0] and "icon" in cats[0]


# ------------------------------------------------------------------
# Expenses CRUD
# ------------------------------------------------------------------

def test_api_expenses_requires_token(client):
    r = client.get("/api/expenses")
    assert r.status_code == 401


def test_api_expense_create_and_list(client, api_headers):
    first_cat = _first_category_name(client, api_headers)

    r = client.post(
        "/api/expenses",
        headers=api_headers,
        json={"amount": 25.50, "category": first_cat, "date": "2026-07-10", "description": "API test expense"},
    )
    assert r.status_code == 201
    created = r.get_json()["data"]
    assert created["amount"] == 25.5

    r = client.get("/api/expenses?page=1&per_page=10", headers=api_headers)
    assert r.status_code == 200
    body = r.get_json()
    assert body["meta"]["page"] == 1
    assert isinstance(body["data"], list)

    r = client.get(f"/api/expenses/{created['id']}", headers=api_headers)
    assert r.status_code == 200
    assert r.get_json()["data"]["id"] == created["id"]

    r = client.put(
        f"/api/expenses/{created['id']}",
        headers=api_headers,
        json={"description": "Updated description"},
    )
    assert r.status_code == 200
    assert r.get_json()["data"]["description"] == "Updated description"

    r = client.delete(f"/api/expenses/{created['id']}", headers=api_headers)
    assert r.status_code == 200
    assert r.get_json()["data"]["deleted"] is True

    r = client.get(f"/api/expenses/{created['id']}", headers=api_headers)
    assert r.status_code == 404


def test_api_expense_create_missing_amount(client, api_headers):
    r = client.post(
        "/api/expenses",
        headers=api_headers,
        json={"category": "Food & Dining", "date": "2026-07-10"},
    )
    assert r.status_code == 400


def test_api_expense_create_bad_category(client, api_headers):
    r = client.post(
        "/api/expenses",
        headers=api_headers,
        json={"amount": 10, "category": "Not A Real Category", "date": "2026-07-10"},
    )
    assert r.status_code == 400


def test_api_expense_filtering(client, api_headers):
    r = client.get("/api/categories", headers=api_headers)
    categories = r.get_json()["data"]
    assert len(categories) >= 2
    cat_a = categories[0]["name"]
    cat_b = categories[1]["name"]

    client.post("/api/expenses", headers=api_headers,
                json={"amount": 100, "category": cat_a, "date": "2026-07-05", "description": "filter A"})
    client.post("/api/expenses", headers=api_headers,
                json={"amount": 200, "category": cat_b, "date": "2026-08-01", "description": "filter B"})

    r = client.get(f"/api/expenses?category={cat_a.replace(' ', '%20')}", headers=api_headers)
    for item in r.get_json()["data"]:
        assert item["category"] == cat_a

    r = client.get("/api/expenses?sort=amount&order=asc", headers=api_headers)
    amounts = [item["amount"] for item in r.get_json()["data"]]
    assert amounts == sorted(amounts)


def test_api_expense_pagination_validation(client, api_headers):
    r = client.get("/api/expenses?page=0", headers=api_headers)
    assert r.status_code == 400
    r = client.get("/api/expenses?per_page=500", headers=api_headers)
    assert r.status_code == 400


def test_api_expense_ownership(client, api_headers):
    """Another user cannot access a different user's expense."""
    r = client.post(
        "/api/auth/register",
        json={"name": "Owner B", "email": "owner-b@example.com", "password": "SecurePass1"},
    )
    assert r.status_code == 201
    token_b = r.get_json()["data"]["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    cat = _first_category_name(client, api_headers)
    r = client.post("/api/expenses", headers=api_headers,
                    json={"amount": 50, "category": cat, "date": "2026-07-10"})
    expense_id = r.get_json()["data"]["id"]

    r = client.get(f"/api/expenses/{expense_id}", headers=headers_b)
    assert r.status_code == 403


# ------------------------------------------------------------------
# Budgets
# ------------------------------------------------------------------

def test_api_budgets_requires_token(client):
    r = client.get("/api/budgets")
    assert r.status_code == 401


def test_api_budget_crud(client, api_headers):
    cat = _first_category_name(client, api_headers)

    r = client.post(
        "/api/budgets",
        headers=api_headers,
        json={"category": cat, "amount": 1000, "period": "monthly"},
    )
    assert r.status_code in (200, 201)
    budget = r.get_json()["data"]

    r = client.get("/api/budgets", headers=api_headers)
    assert r.status_code == 200
    assert any(b["id"] == budget["id"] for b in r.get_json()["data"])

    r = client.delete(f"/api/budgets/{budget['id']}", headers=api_headers)
    assert r.status_code == 200
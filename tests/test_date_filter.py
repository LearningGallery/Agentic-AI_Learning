"""
Tests for the date-filter feature on the profile page.

Covers:
- Basic profile page rendering
- Date-filter apply (start_date, end_date, both)
- Filter reset (no filters → full month)
- Filter-info banner shown/hidden
- Edge cases (empty DB, invalid date params, out-of-range dates)

All seeded test dates are in July 2026 (well in the past) to avoid
the Expense model's "date cannot be in the future" validation.
"""
import re
from datetime import date

import pytest


# ------------------------------------------------------------------
# Profile rendering
# ------------------------------------------------------------------

def test_profile_page_loads(logged_in_client):
    r = logged_in_client.get("/profile")
    assert r.status_code == 200
    assert "Recent transactions" in r.get_data(as_text=True)


def test_profile_redirects_when_not_logged_in(client):
    r = client.get("/profile", follow_redirects=False)
    assert r.status_code == 302
    assert "/login" in r.headers.get("Location", "")


# ------------------------------------------------------------------
# Date filter – basic behaviour (no expenses yet)
# ------------------------------------------------------------------

def test_profile_empty_db_no_filter(client, demo_user):
    """Profile renders correctly with zero expenses."""
    r = client.post("/login", data=demo_user, follow_redirects=True)
    r = client.get("/profile")
    assert r.status_code == 200
    assert "₹0.00" in r.get_data(as_text=True)


# ------------------------------------------------------------------
# Date filter – with seeded expenses
# ------------------------------------------------------------------

def test_profile_with_sample_expenses(logged_in_client, sample_expenses):
    """Profile shows seeded expense totals and stats."""
    body = logged_in_client.get("/profile").get_data(as_text=True)
    assert "₹" in body
    assert "Total spent" in body


def test_filter_start_date_only(logged_in_client, sample_expenses):
    """Filtering by start_date shows only expenses on/after that date.

    Seeded data: Jul 1, 5, 10 (group A) | Jul 20, 25, 28 (group B)
    start_date=2026-07-20 isolates group B only.
    """
    r = logged_in_client.get("/profile?start_date=2026-07-20")
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert "Filter active" in body
    assert "2026-07-20" in body
    assert "Concert" in body
    assert "Groceries" not in body


def test_filter_end_date_only(logged_in_client, sample_expenses):
    """Filtering by end_date shows only expenses on/before that date.

    end_date=2026-07-10 isolates group A only.
    """
    r = logged_in_client.get("/profile?end_date=2026-07-10")
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert "Filter active" in body
    assert "Groceries" in body
    assert "Concert" not in body


def test_filter_date_range(logged_in_client, sample_expenses):
    """Filtering by both start_date and end_date narrows results."""
    r = logged_in_client.get("/profile?start_date=2026-07-20&end_date=2026-07-28")
    body = r.get_data(as_text=True)
    assert "Filter active" in body
    assert "Concert" in body
    assert "Restaurant" in body
    assert "Internet" in body
    # Group A should NOT appear
    assert "Groceries" not in body


def test_filter_no_results(logged_in_client, sample_expenses):
    """Filtering to a range with no expenses shows zero stats."""
    r = logged_in_client.get("/profile?start_date=2026-08-01&end_date=2026-08-31")
    body = r.get_data(as_text=True)
    assert "₹0.00" in body


def test_filter_reset_button(logged_in_client, sample_expenses):
    """Unfiltered profile shows no Filter-active banner."""
    r = logged_in_client.get("/profile")
    assert r.status_code == 200
    assert "₹" in r.get_data(as_text=True)
    assert "Filter active" not in r.get_data(as_text=True)


# ------------------------------------------------------------------
# Edge cases & invalid input
# ------------------------------------------------------------------

def test_invalid_date_format_ignored(logged_in_client, sample_expenses):
    """Non-YYYY-MM-DD date strings are silently ignored (treated as None)."""
    r = logged_in_client.get("/profile?start_date=not-a-date")
    body = r.get_data(as_text=True)
    assert "Filter active" not in body


def test_malformed_date_params(logged_in_client):
    """Malformed date params don't crash the app."""
    r = logged_in_client.get("/profile?start_date=2026-13-40&end_date=hello")
    assert r.status_code == 200


def test_reversed_date_range(logged_in_client, sample_expenses):
    """When start_date > end_date, they are swapped (start <= end enforced)."""
    # start_date=Jul-28, end_date=Jul-05 → treated as Jul-05 to Jul-28
    r = logged_in_client.get("/profile?start_date=2026-07-28&end_date=2026-07-05")
    body = r.get_data(as_text=True)
    assert "Filter active" in body
    # After swap range is Jul-05 to Jul-28 — includes Gas (Jul 5) and Concert (Jul 20)
    assert "Gas" in body
    assert "Concert" in body
    # Groceries (Jul 01) is outside the swapped range
    assert "Groceries" not in body

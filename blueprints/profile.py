"""
Profile blueprint - user dashboard with expense analytics.

Provides:
- Summary statistics (total spent, transaction count, top category)
- Transaction history with date filtering
- Category breakdown visualization data
- Protected by session authentication
"""

import re
from datetime import date, datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from functools import wraps

from database.queries import (
    get_category_breakdown,
    get_recent_transactions,
    get_summary_stats,
    get_user_by_id,
    get_user_budgets,
)
from logging_config import get_logger

profile_bp = Blueprint("profile", __name__)
logger = get_logger(__name__)

# Compiled regex pattern for date validation (YYYY-MM-DD format)
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Quick-range presets: key -> number of days to look back (inclusive of today).
# "today" is handled separately (start == end == today).
PRESET_DAYS = {
    "7d": 7,
    "15d": 15,
    "1m": 30,
    "3m": 90,
    "6m": 180,
    "1y": 365,
}


def login_required(view_func):
    """
    Decorator that requires a logged-in user.

    Redirects to login page when session is missing user_id.
    """

    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)

    return wrapper


def validate_date(value: str | None) -> str | None:
    """
    Validate a date string in YYYY-MM-DD format.

    Args:
        value: Raw date string from query params

    Returns:
        Validated date string or None if invalid/empty
    """
    if not value or not DATE_PATTERN.match(value):
        return None
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return value
    except ValueError:
        return None


def group_categories(categories: list[dict], max_bars: int = 5) -> list[dict]:
    """
    Keep the top ``max_bars`` categories visible and consolidate the rest
    into a single "Others" bucket so the breakdown stays scannable.

    Args:
        categories: Category breakdown (already sorted by amount desc)
        max_bars: How many real categories to keep before grouping

    Returns:
        A new list capped at ``max_bars + 1`` rows ("Others" last)
    """
    if len(categories) <= max_bars:
        return categories

    top = list(categories[:max_bars])
    tail = categories[max_bars:]
    top.append({
        "name": "Others",
        "amount": round(sum(c["amount"] for c in tail), 2),
        "pct": sum(c["pct"] for c in tail),
    })
    return top


@profile_bp.route("/profile")
@login_required
def index():
    """User profile dashboard with expense analytics."""
    user_id = session["user_id"]
    user = get_user_by_id(user_id)

    # --------------------------------------------------------------
    # Date filter parameters
    # --------------------------------------------------------------
    # A quick-range preset (?range=7d) overrides any custom dates.
    active_range = request.args.get("range", "").strip()
    custom_start = validate_date(request.args.get("start_date"))
    custom_end = validate_date(request.args.get("end_date"))
    preset_active = active_range == "today" or active_range in PRESET_DAYS

    if preset_active:
        if active_range == "today":
            start_date = end_date = date.today().isoformat()
        else:
            today = date.today()
            start_date = (today - timedelta(days=PRESET_DAYS[active_range])).isoformat()
            end_date = today.isoformat()
        show_custom = False
    else:
        # Unknown/absent preset → fall through to the custom date pickers.
        active_range = ""
        start_date = custom_start
        end_date = custom_end
        # Reveal the custom date pickers only when explicitly requested
        # or when a custom range is already in effect.
        show_custom = request.args.get("custom") == "1" or bool(custom_start or custom_end)

    if start_date and end_date and start_date > end_date:
        start_date, end_date = end_date, start_date

    # --------------------------------------------------------------
    # Summary stats
    # --------------------------------------------------------------
    stats_data = get_summary_stats(user_id, start_date, end_date)

    if stats_data["top_category"] == "—":
        top_category_value = "—"
        top_category_sublabel = "₹0.00"
    else:
        top_category_value = stats_data["top_category"]
        top_category_sublabel = f"₹{stats_data['top_category_amount']:.2f}"

    # Determine sublabel for total spent based on filtering
    if start_date or end_date:
        date_range = []
        if start_date:
            date_range.append(f"from {start_date}")
        if end_date:
            date_range.append(f"to {end_date}")
        total_spent_sublabel = " ".join(date_range)
    else:
        total_spent_sublabel = "this month"

    stats = [
        {"label": "Total spent", "value": f"₹{stats_data['total_spent']:.2f}", "sublabel": total_spent_sublabel},
        {"label": "Transactions", "value": str(stats_data["transaction_count"]), "sublabel": "logged"},
        {"label": "Top category", "value": top_category_value, "sublabel": top_category_sublabel},
    ]

    # --------------------------------------------------------------
    # Transaction history & category breakdown
    # --------------------------------------------------------------
    transactions = get_recent_transactions(
        user_id, start_date=start_date, end_date=end_date
    )
    categories = get_category_breakdown(
        user_id, start_date=start_date, end_date=end_date
    )
    categories = group_categories(categories)
    budgets = get_user_budgets(user_id)

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        transactions=transactions,
        categories=categories,
        budgets=budgets,
        start_date=start_date or "",
        end_date=end_date or "",
        active_range=active_range,
        show_custom=show_custom,
    )


@profile_bp.route("/preferences", methods=["GET", "POST"])
@login_required
def preferences():
    """User preferences — appearance and default currency."""
    valid_currencies = ("INR", "USD", "EUR", "GBP")

    if request.method == "POST":
        currency = request.form.get("currency", "INR").strip().upper()
        if currency in valid_currencies:
            session["default_currency"] = currency
            flash("Preferences saved", "success")
        else:
            flash("Invalid currency selected", "error")
        return redirect(url_for("profile.preferences"))

    default_currency = session.get("default_currency", "INR")
    return render_template(
        "preferences.html",
        default_currency=default_currency,
        currencies=list(valid_currencies),
    )

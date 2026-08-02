"""
API budgets blueprint - JSON budget management.

Endpoints:
- GET    /api/budgets         list the user's budgets (with spent amounts)
- POST   /api/budgets         create a budget
- DELETE /api/budgets/<id>    delete a budget
"""
import calendar
from datetime import datetime, timedelta

from flask import Blueprint, request

from database.queries import (
    create_budget,
    delete_budget,
    get_budget_by_id,
    get_budgets,
)
from exceptions import ResourceNotFoundError, ValidationError

from .utils import api_login_required, current_user_id

budgets_api_bp = Blueprint("api_budgets", __name__, url_prefix="/budgets")

_VALID_PERIODS = {"daily", "weekly", "monthly", "yearly"}


def _validate_date(value: str, name: str):
    """
    Validate a date string in YYYY-MM-DD format.

    Args:
        value: Date string
        name: Field name for error messages

    Returns:
        date object

    Raises:
        ValidationError: If the value isn't a valid date
    """
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise ValidationError(f"{name} must be in YYYY-MM-DD format")


def _derive_period_dates(period: str, start_date: str | None, end_date: str | None):
    """
    Derive start/end dates for a budget period.

    Explicit start_date/end_date win; otherwise sensible defaults are
    computed for the given period relative to today.

    Args:
        period: Budget period (daily, weekly, monthly, yearly)
        start_date: Optional explicit start (YYYY-MM-DD)
        end_date: Optional explicit end (YYYY-MM-DD)

    Returns:
        (start_date, end_date) date objects
    """
    today = datetime.utcnow().date()

    if start_date or end_date:
        start = _validate_date(start_date, "start_date") if start_date else None
        end = _validate_date(end_date, "end_date") if end_date else None

        if start is None:
            # Fill in the start of the period the end date belongs to
            if period == "monthly":
                start = end.replace(day=1)
            elif period == "yearly":
                start = end.replace(month=1, day=1)
            elif period == "weekly":
                start = end - timedelta(days=end.weekday())
            else:
                start = end
        if end is None:
            # Fill in the end of the period the start date belongs to
            if period == "monthly":
                end = start.replace(day=calendar.monthrange(start.year, start.month)[1])
            elif period == "yearly":
                end = start.replace(month=12, day=31)
            elif period == "weekly":
                end = start + timedelta(days=6)
            else:
                end = start

        if end < start:
            raise ValidationError("end_date must be on or after start_date")
        return start, end

    # No explicit dates - default to the current period
    if period == "weekly":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
    elif period == "monthly":
        start = today.replace(day=1)
        end = start.replace(day=calendar.monthrange(start.year, start.month)[1])
    elif period == "yearly":
        start = today.replace(month=1, day=1)
        end = today.replace(month=12, day=31)
    else:  # daily
        start = end = today

    return start, end


@budgets_api_bp.route("", methods=["GET"])
@budgets_api_bp.route("/", methods=["GET"])
@api_login_required
def list_budgets():
    """Return the authenticated user's budgets with spending stats."""
    budgets = get_budgets(current_user_id())
    return {"data": budgets, "meta": {}}


@budgets_api_bp.route("", methods=["POST"])
@budgets_api_bp.route("/", methods=["POST"])
@api_login_required
def create():
    """Create a budget for the authenticated user."""
    user_id = current_user_id()
    data = request.get_json(silent=True) or {}

    amount = data.get("amount")
    category_id = data.get("category_id")
    category_name = data.get("category")  # optional name-based fallback
    period = str(data.get("period") or "monthly").lower()
    alert_threshold = data.get("alert_threshold", 80)

    if amount is None:
        raise ValidationError("amount is required")
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        raise ValidationError("amount must be a number")

    if not category_id and not category_name:
        raise ValidationError("category_id or category is required")

    if category_id is not None:
        try:
            category_id = int(category_id)
        except (TypeError, ValueError):
            raise ValidationError("category_id must be an integer")

    if period not in _VALID_PERIODS:
        raise ValidationError("period must be one of: daily, weekly, monthly, yearly")

    try:
        alert_threshold = int(alert_threshold)
    except (TypeError, ValueError):
        raise ValidationError("alert_threshold must be an integer")

    start_date, end_date = _derive_period_dates(
        period, data.get("start_date"), data.get("end_date")
    )

    try:
        budget = create_budget(
            user_id=user_id,
            amount=amount,
            period=period,
            start_date=start_date,
            end_date=end_date,
            category_id=category_id,
            category_name=category_name,
            alert_threshold=alert_threshold,
        )
    except ValueError as exc:
        raise ValidationError(str(exc))

    created = get_budget_by_id(budget.id, user_id)
    return {"data": created, "meta": {}}, 201


@budgets_api_bp.route("/<int:budget_id>", methods=["DELETE"])
@api_login_required
def delete(budget_id):
    """Soft-delete a budget owned by the authenticated user."""
    deleted = delete_budget(budget_id, current_user_id())
    if not deleted:
        raise ResourceNotFoundError("Budget not found")
    return {"data": {"id": budget_id, "deleted": True}, "meta": {}}

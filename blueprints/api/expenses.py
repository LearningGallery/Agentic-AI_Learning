"""
API expenses blueprint - JSON CRUD for expense records.

Endpoints:
- GET    /api/expenses         paginated, filterable list
- POST   /api/expenses         create an expense
- GET    /api/expenses/<id>    single expense
- PUT    /api/expenses/<id>    partial update
- DELETE /api/expenses/<id>    soft delete
"""
from flask import Blueprint, request

from database.queries import (
    create_expense,
    delete_expense,
    get_expense_api,
    get_expenses_paginated,
    update_expense_fields,
)
from exceptions import (
    AuthorizationError,
    ExpenseNotFoundError,
    ValidationError,
)

from .utils import api_login_required, current_user_id

expenses_api_bp = Blueprint("api_expenses", __name__, url_prefix="/expenses")

_VALID_SORT = {"date", "amount"}
_VALID_ORDER = {"asc", "desc"}


def _parse_float_arg(name: str) -> float | None:
    """
    Parse an optional numeric query argument.

    Args:
        name: Query parameter name

    Returns:
        float or None if absent

    Raises:
        ValidationError: If the value is present but not a number
    """
    value = request.args.get(name)
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{name} must be a number")


def _map_expense_value_error(exc: ValueError):
    """Map a ValueError from the expense queries onto a 400 API exception.

    An unknown category in a request body is treated as an input
    validation failure (400), matching the documented API contract.
    """
    raise ValidationError(str(exc))


@expenses_api_bp.route("", methods=["GET"])
@expenses_api_bp.route("/", methods=["GET"])
@api_login_required
def list_expenses():
    """List the authenticated user's expenses with filters & pagination."""
    user_id = current_user_id()

    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)

    if page < 1:
        raise ValidationError("page must be greater than or equal to 1")
    if per_page < 1 or per_page > 100:
        raise ValidationError("per_page must be between 1 and 100")

    category = request.args.get("category") or None
    start_date = request.args.get("start_date") or None
    end_date = request.args.get("end_date") or None
    min_amount = _parse_float_arg("min_amount")
    max_amount = _parse_float_arg("max_amount")

    sort = (request.args.get("sort") or "date").lower()
    order = (request.args.get("order") or "desc").lower()

    if sort not in _VALID_SORT:
        raise ValidationError("sort must be 'date' or 'amount'")
    if order not in _VALID_ORDER:
        raise ValidationError("order must be 'asc' or 'desc'")

    result = get_expenses_paginated(
        user_id=user_id,
        page=page,
        per_page=per_page,
        category=category,
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount,
        max_amount=max_amount,
        sort=sort,
        order=order,
    )

    return {
        "data": result["items"],
        "meta": {
            "page": result["page"],
            "per_page": result["per_page"],
            "total": result["total"],
            "pages": result["pages"],
        },
    }


@expenses_api_bp.route("", methods=["POST"])
@expenses_api_bp.route("/", methods=["POST"])
@api_login_required
def create():
    """Create a new expense for the authenticated user."""
    user_id = current_user_id()
    data = request.get_json(silent=True) or {}

    amount = data.get("amount")
    category = data.get("category")
    expense_date = data.get("date")
    description = data.get("description")

    if amount is None:
        raise ValidationError("amount is required")
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        raise ValidationError("amount must be a number")
    if not category:
        raise ValidationError("category is required")
    if not expense_date:
        raise ValidationError("date is required")

    try:
        expense = create_expense(
            user_id=user_id,
            category_name=category,
            amount=amount,
            date=expense_date,
            description=description,
        )
    except ValueError as exc:
        _map_expense_value_error(exc)

    serialized = get_expense_api(expense.id)
    return {"data": serialized, "meta": {}}, 201


@expenses_api_bp.route("/<int:expense_id>", methods=["GET"])
@api_login_required
def get_expense(expense_id):
    """Return a single expense owned by the authenticated user."""
    user_id = current_user_id()
    expense = get_expense_api(expense_id)

    if expense is None:
        raise ExpenseNotFoundError()
    if expense["user_id"] != user_id:
        raise AuthorizationError("You do not have permission to access this expense")

    return {"data": expense, "meta": {}}


@expenses_api_bp.route("/<int:expense_id>", methods=["PUT"])
@api_login_required
def update(expense_id):
    """Update an existing expense (partial update, all fields optional)."""
    user_id = current_user_id()
    expense = get_expense_api(expense_id)

    if expense is None:
        raise ExpenseNotFoundError()
    if expense["user_id"] != user_id:
        raise AuthorizationError("You do not have permission to update this expense")

    data = request.get_json(silent=True) or {}

    try:
        updated = update_expense_fields(
            expense_id=expense_id,
            amount=data.get("amount"),
            category=data.get("category"),
            date=data.get("date"),
            description=data.get("description"),
            merchant=data.get("merchant"),
            payment_method=data.get("payment_method"),
        )
    except ValueError as exc:
        _map_expense_value_error(exc)

    if updated is None:
        raise ExpenseNotFoundError()

    return {"data": updated, "meta": {}}


@expenses_api_bp.route("/<int:expense_id>", methods=["DELETE"])
@api_login_required
def delete(expense_id):
    """Soft-delete an expense owned by the authenticated user."""
    user_id = current_user_id()
    expense = get_expense_api(expense_id)

    if expense is None:
        raise ExpenseNotFoundError()
    if expense["user_id"] != user_id:
        raise AuthorizationError("You do not have permission to delete this expense")

    delete_expense(expense_id)
    return {"data": {"id": expense_id, "deleted": True}, "meta": {}}

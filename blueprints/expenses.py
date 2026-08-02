"""
Expenses blueprint - CRUD operations and advanced expense features.

Provides:
- Add new expenses with validation (multi-currency)
- Edit existing expenses
- Delete expenses (soft delete)
- List expenses with filters
- CSV export of filtered expenses
- Budget tracking (create, list, delete)
- Recurring expenses (create, list, delete)
- Receipt upload per expense
"""

import csv
import io
import os
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from flask import (
    Blueprint,
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from functools import wraps
from werkzeug.utils import secure_filename

from database.queries import (
    create_budget,
    create_expense,
    create_recurring_expense,
    delete_budget,
    delete_expense,
    delete_recurring_expense,
    get_active_categories,
    get_expense_by_id,
    get_expenses_for_export,
    get_recent_transactions,
    get_recurring_expenses,
    get_user_budgets,
    update_expense,
    upload_receipt,
)
from exceptions import CategoryNotFoundError
from logging_config import get_logger
from models.expense import CURRENCY_SYMBOLS, currency_symbol

expenses_bp = Blueprint("expenses", __name__, url_prefix="/expenses")
logger = get_logger(__name__)

VALID_CURRENCIES = {"INR", "USD", "EUR", "GBP"}
VALID_FREQUENCIES = {"daily", "weekly", "biweekly", "monthly", "quarterly", "yearly"}

# Extension -> MIME type mapping for receipt uploads
EXTENSION_MIME = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "gif": "image/gif",
    "webp": "image/webp",
    "pdf": "application/pdf",
}


def login_required(view_func):
    """Decorator requiring authenticated session."""

    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)

    return wrapper


def _valid_date(value: str | None) -> str | None:
    """
    Validate a date string in YYYY-MM-DD format.

    Args:
        value: Raw date string from query params or form

    Returns:
        Normalized date string or None if invalid/empty
    """
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return None


def _safe_csv_cell(value: str) -> str:
    """
    Neutralize spreadsheet formula-injection characters.

    Cells beginning with =, +, -, or @ can be interpreted as formulas
    when a CSV is opened in Excel/Sheets; prefixing with a single quote
    prevents that.

    Args:
        value: Raw cell value

    Returns:
        Sanitized cell value
    """
    value = str(value)
    if value and value[0] in ("=", "+", "-", "@"):
        return "'" + value
    return value


def validate_expense_input(form):
    """
    Validate expense form input.

    Args:
        form: Flask request form

    Returns:
        tuple: (error_message, validated_data)
    """
    amount = form.get("amount", "").strip()
    category = form.get("category", "").strip()
    date = form.get("date", "").strip()
    description = form.get("description", "").strip()
    currency = form.get("currency", "INR").strip().upper()

    if not amount:
        return "Amount is required", None
    try:
        amount_value = float(amount)
        if amount_value <= 0:
            return "Amount must be greater than zero", None
        if amount_value > 1_000_000:
            return "Amount exceeds maximum limit", None
    except ValueError:
        return "Invalid amount format", None

    if not category:
        return "Category is required", None

    if not date:
        return "Date is required", None

    if len(description) > 500:
        return "Description must be at most 500 characters", None

    if currency not in VALID_CURRENCIES:
        return "Invalid currency", None

    return None, {
        "amount": amount_value,
        "category": category,
        "date": date,
        "description": description,
        "currency": currency,
    }


@expenses_bp.route("/")
@login_required
def list_expenses():
    """List expenses for the current user with optional filters."""
    user_id = session["user_id"]
    limit = min(request.args.get("limit", 100, type=int), 200)

    start_date = _valid_date(request.args.get("start_date"))
    end_date = _valid_date(request.args.get("end_date"))
    category = request.args.get("category") or None

    if start_date and end_date and start_date > end_date:
        start_date, end_date = end_date, start_date

    expenses = get_recent_transactions(
        user_id,
        limit=limit,
        start_date=start_date,
        end_date=end_date,
        category=category,
    )
    categories = get_active_categories()

    return render_template(
        "expenses.html",
        expenses=expenses,
        categories=categories,
        start_date=start_date or "",
        end_date=end_date or "",
        category=category or "",
    )


@expenses_bp.route("/export/csv")
@login_required
def export_csv():
    """Download the user's filtered expenses as a CSV file."""
    user_id = session["user_id"]

    start_date = _valid_date(request.args.get("start_date"))
    end_date = _valid_date(request.args.get("end_date"))
    category = request.args.get("category") or None

    if start_date and end_date and start_date > end_date:
        start_date, end_date = end_date, start_date

    expenses = get_expenses_for_export(
        user_id,
        start_date=start_date,
        end_date=end_date,
        category=category,
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Category", "Description", "Amount"])

    for expense in expenses:
        symbol = currency_symbol(expense["currency"])
        writer.writerow([
            expense["date"],
            _safe_csv_cell(expense["category"]),
            _safe_csv_cell(expense["description"]),
            _safe_csv_cell(f"{symbol}{expense['amount']}"),
        ])

    filename = f"spendly-expenses-{datetime.utcnow().strftime('%Y%m%d')}.csv"
    response = Response(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@expenses_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    """Add a new expense."""
    default_currency = session.get("default_currency", "INR")

    if request.method == "GET":
        return render_template("add_expense.html", default_currency=default_currency)

    error, data = validate_expense_input(request.form)
    if error:
        return render_template(
            "add_expense.html",
            error=error,
            form=request.form,
            default_currency=default_currency,
        ), 400

    user_id = session["user_id"]
    expense_id = create_expense(
        user_id=user_id,
        amount=data["amount"],
        category_name=data["category"],
        date=data["date"],
        description=data["description"],
        currency=data["currency"],
    )

    logger.info("Expense created", user_id=user_id, expense_id=expense_id)
    return redirect(url_for("profile.index"))


@expenses_bp.route("/<int:expense_id>/edit", methods=["GET", "POST"])
@login_required
def edit(expense_id):
    """Edit an existing expense (owner-only)."""
    user_id = session["user_id"]
    expense = get_expense_by_id(expense_id)

    if expense is None or expense["user_id"] != user_id:
        logger.warning("Unauthorized expense access", user_id=user_id, expense_id=expense_id)
        return redirect(url_for("profile.index")), 404

    if request.method == "GET":
        return render_template("edit_expense.html", expense=expense)

    error, data = validate_expense_input(request.form)
    if error:
        return render_template(
            "edit_expense.html", expense=expense, error=error, form=request.form
        ), 400

    update_expense(
        expense_id=expense_id,
        amount=data["amount"],
        category=data["category"],
        date=data["date"],
        description=data["description"],
        currency=data["currency"],
    )

    logger.info("Expense updated", user_id=user_id, expense_id=expense_id)
    return redirect(url_for("profile.index"))


@expenses_bp.route("/<int:expense_id>/delete", methods=["POST"])
@login_required
def delete(expense_id):
    """Delete an expense (owner-only). Uses POST to prevent CSRF deletion."""
    user_id = session["user_id"]
    expense = get_expense_by_id(expense_id)

    if expense is None or expense["user_id"] != user_id:
        logger.warning("Unauthorized expense deletion", user_id=user_id, expense_id=expense_id)
        return redirect(url_for("profile.index")), 404

    delete_expense(expense_id)
    logger.info("Expense deleted", user_id=user_id, expense_id=expense_id)
    return redirect(url_for("profile.index"))


@expenses_bp.route("/<int:expense_id>/receipt", methods=["POST"])
@login_required
def expense_receipt(expense_id):
    """Upload a receipt image/PDF for an expense (owner-only)."""
    user_id = session["user_id"]
    expense = get_expense_by_id(expense_id)

    if expense is None or expense["user_id"] != user_id:
        logger.warning("Unauthorized receipt upload", user_id=user_id, expense_id=expense_id)
        flash("Expense not found", "error")
        return redirect(url_for("expenses.list_expenses"))

    upload = request.files.get("receipt")
    if upload is None or upload.filename == "":
        flash("No file selected", "error")
        return redirect(url_for("expenses.list_expenses"))

    filename = upload.filename
    if "." not in filename:
        flash("File type not allowed", "error")
        return redirect(url_for("expenses.list_expenses"))

    ext = filename.rsplit(".", 1)[1].lower()
    allowed = current_app.config.get("ALLOWED_EXTENSIONS", {"jpg", "jpeg", "png", "pdf"})
    if ext not in allowed:
        flash("File type not allowed. Use JPG, PNG or PDF.", "error")
        return redirect(url_for("expenses.list_expenses"))

    # Validate size (max 5MB)
    upload.seek(0, os.SEEK_END)
    size = upload.tell()
    upload.seek(0)
    max_size = current_app.config.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024)
    if size > max_size:
        flash("File too large. Maximum size is 5MB.", "error")
        return redirect(url_for("expenses.list_expenses"))

    # Store at uploads/receipts/<user_id>/ with a unique, safe name
    upload_root = Path(current_app.config.get("UPLOAD_FOLDER", "uploads"))
    upload_dir = upload_root / "receipts" / str(user_id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    safe_name = secure_filename(filename)
    stored_name = f"{expense_id}_{uuid4().hex}_{safe_name}"
    stored_path = upload_dir / stored_name
    upload.save(str(stored_path))

    mime_type = EXTENSION_MIME.get(ext) or upload.mimetype or "application/octet-stream"

    try:
        upload_receipt(
            expense_id=expense_id,
            file_path=stored_path,
            mime_type=mime_type,
            file_name=filename,
            file_size=size,
        )
    except ValueError as exc:
        logger.warning("Invalid receipt upload", user_id=user_id, expense_id=expense_id, error=str(exc))
        flash(str(exc), "error")
        return redirect(url_for("expenses.list_expenses"))

    logger.info("Receipt uploaded", user_id=user_id, expense_id=expense_id)
    flash("Receipt uploaded successfully", "success")
    return redirect(url_for("expenses.list_expenses"))


# ------------------------------------------------------------------ #
# Budgets                                                             #
# ------------------------------------------------------------------ #

@expenses_bp.route("/budgets", methods=["GET"])
@login_required
def budgets():
    """View all budgets with spending progress."""
    user_id = session["user_id"]
    budgets = get_user_budgets(user_id)
    categories = get_active_categories()
    return render_template("budgets.html", budgets=budgets, categories=categories)


@expenses_bp.route("/budgets", methods=["POST"])
@login_required
def budgets_create():
    """Create a new monthly budget."""
    user_id = session["user_id"]
    category = request.form.get("category", "").strip()
    amount = request.form.get("amount", "").strip()

    if not category:
        flash("Category is required", "error")
        return redirect(url_for("expenses.budgets"))

    try:
        amount_value = float(amount)
        if amount_value <= 0:
            raise ValueError
    except ValueError:
        flash("Amount must be a positive number", "error")
        return redirect(url_for("expenses.budgets"))

    try:
        create_budget(
            user_id=user_id,
            category_name=category,
            amount=amount_value,
            period="monthly",
        )
    except (ValueError, CategoryNotFoundError) as exc:
        logger.warning("Budget creation failed", user_id=user_id, error=str(exc))
        flash(str(exc), "error")
        return redirect(url_for("expenses.budgets"))

    logger.info("Budget created", user_id=user_id, category=category)
    flash("Budget created", "success")
    return redirect(url_for("expenses.budgets"))


@expenses_bp.route("/budgets/<int:budget_id>", methods=["DELETE", "POST"])
@login_required
def budget_delete(budget_id):
    """Delete a budget (owner-only)."""
    user_id = session["user_id"]

    if not delete_budget(budget_id, user_id):
        flash("Budget not found", "error")
    else:
        logger.info("Budget deleted", user_id=user_id, budget_id=budget_id)
        flash("Budget deleted", "success")

    return redirect(url_for("expenses.budgets"))


# ------------------------------------------------------------------ #
# Recurring expenses                                                  #
# ------------------------------------------------------------------ #

@expenses_bp.route("/recurring", methods=["GET"])
@login_required
def recurring():
    """View all recurring expense schedules."""
    user_id = session["user_id"]
    recurring = get_recurring_expenses(user_id)
    categories = get_active_categories()
    return render_template("recurring.html", recurring=recurring, categories=categories)


@expenses_bp.route("/recurring", methods=["POST"])
@login_required
def recurring_create():
    """Create a recurring expense schedule."""
    user_id = session["user_id"]
    category = request.form.get("category", "").strip()
    amount = request.form.get("amount", "").strip()
    frequency = request.form.get("frequency", "monthly").strip().lower()
    day_of_month = request.form.get("day_of_month", "1")

    if not category:
        flash("Category is required", "error")
        return redirect(url_for("expenses.recurring"))

    try:
        amount_value = float(amount)
        if amount_value <= 0:
            raise ValueError
    except ValueError:
        flash("Amount must be a positive number", "error")
        return redirect(url_for("expenses.recurring"))

    if frequency not in VALID_FREQUENCIES:
        flash("Invalid frequency", "error")
        return redirect(url_for("expenses.recurring"))

    try:
        day_value = int(day_of_month)
    except (TypeError, ValueError):
        day_value = 1

    try:
        create_recurring_expense(
            user_id=user_id,
            category_name=category,
            amount=amount_value,
            frequency=frequency,
            day_of_month=day_value,
        )
    except (ValueError, CategoryNotFoundError) as exc:
        logger.warning("Recurring expense creation failed", user_id=user_id, error=str(exc))
        flash(str(exc), "error")
        return redirect(url_for("expenses.recurring"))

    logger.info("Recurring expense created", user_id=user_id, category=category)
    flash("Recurring expense created", "success")
    return redirect(url_for("expenses.recurring"))


@expenses_bp.route("/recurring/<int:recurring_id>", methods=["DELETE", "POST"])
@login_required
def recurring_delete(recurring_id):
    """Delete a recurring expense schedule (owner-only)."""
    user_id = session["user_id"]

    if not delete_recurring_expense(recurring_id, user_id):
        flash("Recurring expense not found", "error")
    else:
        logger.info("Recurring expense deleted", user_id=user_id, recurring_id=recurring_id)
        flash("Recurring expense deleted", "success")

    return redirect(url_for("expenses.recurring"))

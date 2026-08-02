# database/queries.py
"""
Database query utilities using SQLAlchemy ORM.

Refactored from raw SQL to use ORM for better type safety,
relationships, and maintainability.

Query functions accept an optional `session` keyword argument.
When omitted, a session is automatically created and managed
via the @transactional decorator (commit/rollback handled).
"""
from __future__ import annotations

import calendar
import math
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from exceptions import CategoryNotFoundError, ExpenseNotFoundError
from models import Budget, Category, Expense, Receipt, RecurringExpense, User
from models.expense import CURRENCY_SYMBOLS, currency_symbol
from .session import transactional


@transactional
def get_user_by_id(user_id: int, session: Session = None) -> dict | None:
    """
    Get user information by ID.

    Args:
        user_id: User ID
        session: Database session

    Returns:
        User dict with name, email, initials, member_since, or None if not found
    """
    user = session.query(User).filter(
        User.id == user_id,
        User.deleted_at.is_(None)
    ).first()

    if not user:
        return None

    # Calculate initials from name
    initials = "".join(
        part[0] for part in user.name.split() if part
    ).upper()[:2]

    # Format member since date
    member_since = user.created_at.strftime("%B %Y")

    return {
        "name": user.name,
        "email": user.email,
        "initials": initials,
        "member_since": member_since,
    }


@transactional
def get_user_by_email(email: str, session: Session = None) -> User | None:
    """
    Get user by email address.

    Args:
        email: User email
        session: Database session

    Returns:
        User model or None
    """
    return session.query(User).filter(
        User.email == email.lower(),
        User.deleted_at.is_(None)
    ).first()


@transactional
def create_user(name: str, email: str, password: str, session: Session = None) -> User:
    """
    Create a new user.

    Args:
        name: User's full name
        email: User's email address
        password: Plain text password (will be hashed)
        session: Database session

    Returns:
        Created user model

    Raises:
        ValueError: If email already exists
    """
    # Check if email already exists
    existing = get_user_by_email(email, session=session)
    if existing:
        raise ValueError("Email already registered")

    # Create user
    user = User(name=name, email=email.lower())
    user.set_password(password)

    session.add(user)
    session.flush()  # Get ID without committing

    return user


@transactional
def get_summary_stats(
    user_id: int,
    start_date: str | None = None,
    end_date: str | None = None,
    session: Session = None,
) -> dict[str, Any]:
    """
    Get summary statistics for a user.

    Args:
        user_id: User ID
        start_date: Optional start date filter (YYYY-MM-DD)
        end_date: Optional end date filter (YYYY-MM-DD)
        session: Database session

    Returns:
        Dict with total_spent, transaction_count, top_category, top_category_amount
    """
    # Build query with filters
    query = session.query(
        func.coalesce(func.sum(Expense.amount), 0).label("total"),
        func.count(Expense.id).label("count")
    ).filter(
        Expense.user_id == user_id,
        Expense.deleted_at.is_(None)
    )

    if start_date:
        query = query.filter(Expense.date >= start_date)
    if end_date:
        query = query.filter(Expense.date <= end_date)

    result = query.first()
    total_spent = float(result.total) if result.total else 0.0
    transaction_count = int(result.count)

    # Get top category
    top_query = session.query(
        Category.name,
        func.sum(Expense.amount).label("cat_total")
    ).join(
        Expense, Expense.category_id == Category.id
    ).filter(
        Expense.user_id == user_id,
        Expense.deleted_at.is_(None)
    )

    if start_date:
        top_query = top_query.filter(Expense.date >= start_date)
    if end_date:
        top_query = top_query.filter(Expense.date <= end_date)

    top_result = top_query.group_by(Category.name).order_by(
        func.sum(Expense.amount).desc()
    ).first()

    if top_result and top_result.cat_total:
        top_category = top_result.name
        top_category_amount = float(top_result.cat_total)
    else:
        top_category = "—"
        top_category_amount = 0.0

    return {
        "total_spent": total_spent,
        "transaction_count": transaction_count,
        "top_category": top_category,
        "top_category_amount": top_category_amount,
    }


@transactional
def get_recent_transactions(
    user_id: int,
    limit: int = 10,
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    session: Session = None,
) -> list[dict[str, Any]]:
    """
    Get recent expenses for a user.

    Args:
        user_id: User ID
        limit: Maximum number of transactions to return
        start_date: Optional start date filter (YYYY-MM-DD)
        end_date: Optional end date filter (YYYY-MM-DD)
        category: Optional category name filter (case-insensitive)
        session: Database session

    Returns:
        List of expense dicts with id, date, description, category,
        amount, currency, symbol
    """
    query = session.query(
        Expense.id,
        Expense.date,
        Expense.description,
        Category.name.label("category"),
        Expense.amount,
        Expense.currency,
    ).join(
        Category, Expense.category_id == Category.id
    ).filter(
        Expense.user_id == user_id,
        Expense.deleted_at.is_(None)
    )

    if start_date:
        query = query.filter(Expense.date >= start_date)
    if end_date:
        query = query.filter(Expense.date <= end_date)
    if category:
        query = query.filter(func.lower(Category.name) == category.strip().lower())

    expenses = query.order_by(
        Expense.date.desc(),
        Expense.id.desc()
    ).limit(limit).all()

    return [
        {
            "id": exp.id,
            "date": str(exp.date),
            "description": exp.description or "",
            "category": exp.category,
            "amount": f"{float(exp.amount):.2f}",
            "currency": exp.currency or "INR",
            "symbol": currency_symbol(exp.currency),
        }
        for exp in expenses
    ]


@transactional
def get_category_breakdown(
    user_id: int,
    start_date: str | None = None,
    end_date: str | None = None,
    session: Session = None,
) -> list[dict[str, Any]]:
    """
    Get spending breakdown by category with percentages.

    Args:
        user_id: User ID
        start_date: Optional start date filter (YYYY-MM-DD)
        end_date: Optional end date filter (YYYY-MM-DD)
        session: Database session

    Returns:
        List of dicts with name, amount, pct (percentage as int)
    """
    query = session.query(
        Category.name,
        func.sum(Expense.amount).label("total")
    ).join(
        Expense, Expense.category_id == Category.id
    ).filter(
        Expense.user_id == user_id,
        Expense.deleted_at.is_(None)
    )

    if start_date:
        query = query.filter(Expense.date >= start_date)
    if end_date:
        query = query.filter(Expense.date <= end_date)

    results = query.group_by(Category.name).all()

    if not results:
        return []

    # Convert to list of dicts with float amounts
    cat_list = [
        {"name": r.name, "amount": float(r.total)}
        for r in results
    ]

    # Calculate total
    total_amount = sum(item["amount"] for item in cat_list)

    if total_amount == 0:
        # Set first category to 100% if all amounts are zero
        for item in cat_list:
            item["pct"] = 0
        if cat_list:
            cat_list[0]["pct"] = 100
        return cat_list

    # Calculate percentages
    for item in cat_list:
        item["pct_float"] = (item["amount"] / total_amount) * 100
        item["pct"] = int(round(item["pct_float"]))

    # Adjust to make sum exactly 100
    sum_pct = sum(item["pct"] for item in cat_list)
    difference = 100 - sum_pct

    if difference != 0 and cat_list:
        # Add/subtract difference from largest category
        max_idx = max(range(len(cat_list)), key=lambda i: cat_list[i]["amount"])
        cat_list[max_idx]["pct"] += difference
        cat_list[max_idx]["pct"] = max(0, min(100, cat_list[max_idx]["pct"]))

    # Remove temporary field and sort by amount
    for item in cat_list:
        del item["pct_float"]

    cat_list.sort(key=lambda x: x["amount"], reverse=True)

    return cat_list


@transactional
def create_expense(
    user_id: int,
    category_name: str,
    amount: float | Decimal,
    date: str,
    description: str | None = None,
    currency: str = "INR",
    session: Session = None,
) -> Expense:
    """
    Create a new expense.

    Args:
        user_id: User ID
        category_name: Category name
        amount: Expense amount
        date: Expense date (YYYY-MM-DD)
        description: Optional description
        currency: Currency code (INR, USD, EUR, GBP); defaults to INR
        session: Database session

    Returns:
        Created expense model

    Raises:
        ValueError: If category not found or validation fails
    """
    from datetime import datetime as dt

    # Find category by name
    category = session.query(Category).filter(
        Category.name == category_name,
        Category.deleted_at.is_(None),
        Category.is_active == True
    ).first()

    if not category:
        raise ValueError(f"Category '{category_name}' not found")

    # Parse date string to date object
    try:
        expense_date = dt.strptime(date, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        raise ValueError("Date must be in YYYY-MM-DD format")

    currency = (currency or "INR").upper()
    if currency not in CURRENCY_SYMBOLS:
        raise ValueError(f"Unsupported currency: {currency}")

    # Create expense
    expense = Expense(
        user_id=user_id,
        category_id=category.id,
        amount=Decimal(str(amount)),
        date=expense_date,
        description=description,
        currency=currency,
    )

    session.add(expense)
    session.flush()

    return expense


@transactional
def get_active_categories(session: Session = None) -> list[str]:
    """
    Get list of active category names.

    Args:
        session: Database session

    Returns:
        List of category names
    """
    categories = session.query(Category.name).filter(
        Category.deleted_at.is_(None),
        Category.is_active == True
    ).order_by(Category.sort_order, Category.name).all()

    return [cat.name for cat in categories]


@transactional
def get_expense_by_id(
    expense_id: int,
    session: Session = None,
) -> dict[str, Any] | None:
    """
    Get a single expense by ID.

    Args:
        expense_id: Expense ID
        session: Database session

    Returns:
        Expense dict including user_id for ownership checks, or None
    """
    expense = session.query(
        Expense,
        Category.name.label("category"),
    ).join(
        Category, Expense.category_id == Category.id
    ).filter(
        Expense.id == expense_id,
        Expense.deleted_at.is_(None)
    ).first()

    if not expense:
        return None

    expense_model, category_name = expense
    return {
        "id": expense_model.id,
        "user_id": expense_model.user_id,
        "amount": float(expense_model.amount),
        "category": category_name,
        "date": str(expense_model.date),
        "description": expense_model.description or "",
        "currency": expense_model.currency or "INR",
        "symbol": currency_symbol(expense_model.currency),
    }


@transactional
def update_expense(
    expense_id: int,
    amount: float | Decimal,
    category_name: str,
    date: str,
    description: str | None = None,
    currency: str = "INR",
    session: Session = None,
) -> bool:
    """
    Update an existing expense.

    Args:
        expense_id: Expense ID
        amount: New amount
        category_name: New category name
        date: New date (YYYY-MM-DD)
        description: New description
        currency: Currency code (INR, USD, EUR, GBP); defaults to INR
        session: Database session

    Returns:
        True if updated, False if expense not found

    Raises:
        ValueError: If category not found
    """
    expense = session.query(Expense).filter(
        Expense.id == expense_id,
        Expense.deleted_at.is_(None)
    ).first()

    if not expense:
        return False

    # Resolve category
    category = session.query(Category).filter(
        Category.name == category_name,
        Category.deleted_at.is_(None),
        Category.is_active == True
    ).first()

    if not category:
        raise ValueError(f"Category '{category_name}' not found")

    # Parse date string to date object
    from datetime import datetime as dt

    try:
        expense_date = dt.strptime(date, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        raise ValueError("Date must be in YYYY-MM-DD format")

    currency = (currency or "INR").upper()
    if currency not in CURRENCY_SYMBOLS:
        raise ValueError(f"Unsupported currency: {currency}")

    expense.amount = Decimal(str(amount))
    expense.category_id = category.id
    expense.date = expense_date
    expense.description = description
    expense.currency = currency

    return True


@transactional
def delete_expense(expense_id: int, session: Session = None) -> bool:
    """
    Soft-delete an expense by setting deleted_at timestamp.

    Args:
        expense_id: Expense ID
        session: Database session

    Returns:
        True if deleted, False if expense not found
    """
    expense = session.query(Expense).filter(
        Expense.id == expense_id,
        Expense.deleted_at.is_(None)
    ).first()

    if not expense:
        return False

    expense.soft_delete()
    return True


# ------------------------------------------------------------------ #
# Advanced expense features (web)                                     #
# ------------------------------------------------------------------ #

@transactional
def get_expenses_for_export(
    user_id: int,
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    session: Session = None,
) -> list[dict[str, Any]]:
    """
    Get all filtered expenses for CSV export.

    Args:
        user_id: User ID
        start_date: Optional start date filter (YYYY-MM-DD)
        end_date: Optional end date filter (YYYY-MM-DD)
        category: Optional category name filter (case-insensitive)
        session: Database session

    Returns:
        Flat list of dicts with date, category, description, amount, currency
    """
    query = session.query(
        Expense.date,
        Category.name.label("category"),
        Expense.description,
        Expense.amount,
        Expense.currency,
    ).join(
        Category, Expense.category_id == Category.id
    ).filter(
        Expense.user_id == user_id,
        Expense.deleted_at.is_(None)
    )

    if start_date:
        query = query.filter(Expense.date >= start_date)
    if end_date:
        query = query.filter(Expense.date <= end_date)
    if category:
        query = query.filter(func.lower(Category.name) == category.strip().lower())

    rows = query.order_by(Expense.date.desc(), Expense.id.desc()).all()

    return [
        {
            "date": str(row.date),
            "category": row.category,
            "description": row.description or "",
            "amount": f"{float(row.amount):.2f}",
            "currency": row.currency or "INR",
        }
        for row in rows
    ]


@transactional
def get_user_budgets(user_id: int, session: Session = None) -> list[dict[str, Any]]:
    """
    Get a user's budgets with spent amounts for the web UI.

    Each budget dict includes a capped ``progress`` percentage (0-100,
    rounded to the nearest 10) suitable for a CSS progress-bar class.

    Args:
        user_id: User ID
        session: Database session

    Returns:
        List of budget dicts with category, amount, spent, remaining,
        percentage_used, progress, period and date range
    """
    budgets = session.query(Budget).filter(
        Budget.user_id == user_id,
        Budget.deleted_at.is_(None),
    ).order_by(Budget.created_at.desc()).all()

    result = []
    for budget in budgets:
        data = _serialize_budget(budget, session)
        pct = data["percentage_used"] or 0.0
        data["progress"] = max(0, min(100, int(round(pct / 10.0) * 10)))
        data["start_date"] = str(budget.start_date)
        data["end_date"] = str(budget.end_date)
        result.append(data)

    return result


@transactional
def get_recurring_expenses(
    user_id: int,
    session: Session = None,
) -> list[dict[str, Any]]:
    """
    List a user's recurring expense schedules (web).

    Args:
        user_id: User ID
        session: Database session

    Returns:
        List of recurring expense dicts with id, category, amount,
        frequency, interval, description, next_date, is_active
    """
    recurring = session.query(RecurringExpense).join(
        Category, RecurringExpense.category_id == Category.id
    ).filter(
        RecurringExpense.user_id == user_id,
        RecurringExpense.deleted_at.is_(None),
    ).order_by(RecurringExpense.created_at.desc()).all()

    return [
        {
            "id": item.id,
            "category": item.category.name if item.category else None,
            "amount": f"{float(item.amount):.2f}",
            "frequency": item.frequency,
            "interval": item.interval,
            "description": item.description or "",
            "next_date": str(item.next_date),
            "start_date": str(item.start_date),
            "last_generated": str(item.last_generated) if item.last_generated else None,
            "is_active": item.is_active,
        }
        for item in recurring
    ]


@transactional
def create_recurring_expense(
    user_id: int,
    category_name: str,
    amount: float | Decimal,
    frequency: str,
    day_of_month: int = 1,
    description: str | None = None,
    interval: int = 1,
    session: Session = None,
) -> RecurringExpense:
    """
    Create a recurring expense schedule (web).

    For monthly frequency, ``day_of_month`` sets the day each month on
    which the expense recurs; the first occurrence is the next such day
    on or after today. For other frequencies the schedule starts today.

    Args:
        user_id: User ID
        category_name: Category name
        amount: Recurring amount
        frequency: daily, weekly, biweekly, monthly, quarterly, yearly
        day_of_month: Day of month for monthly recurrence (1-28)
        description: Optional description
        interval: Interval multiplier (e.g., every 2 weeks)
        session: Database session

    Returns:
        Created RecurringExpense model

    Raises:
        ValueError: If category not found or validation fails
    """
    category = session.query(Category).filter(
        Category.name == category_name,
        Category.deleted_at.is_(None),
        Category.is_active == True
    ).first()

    if not category:
        raise ValueError(f"Category '{category_name}' not found")

    frequency = frequency.lower().strip()
    today = date.today()

    if frequency == "monthly":
        # Clamp day_of_month to a valid range
        try:
            day_of_month = max(1, min(int(day_of_month), 28))
        except (TypeError, ValueError):
            day_of_month = 1
        start_date = _next_monthly_occurrence(day_of_month, today)
    else:
        start_date = today

    recurring = RecurringExpense(
        user_id=user_id,
        category_id=category.id,
        amount=Decimal(str(amount)),
        frequency=frequency,
        interval=interval,
        start_date=start_date,
        next_date=start_date,
        description=description,
    )

    session.add(recurring)
    session.flush()

    return recurring


@transactional
def delete_recurring_expense(
    recurring_id: int,
    user_id: int | None = None,
    session: Session = None,
) -> bool:
    """
    Soft-delete a recurring expense schedule.

    Args:
        recurring_id: RecurringExpense ID
        user_id: Optional owner user ID used for an ownership check
        session: Database session

    Returns:
        True if deleted, False if not found (or not owned by user_id)
    """
    query = session.query(RecurringExpense).filter(
        RecurringExpense.id == recurring_id,
        RecurringExpense.deleted_at.is_(None),
    )

    if user_id is not None:
        query = query.filter(RecurringExpense.user_id == user_id)

    recurring = query.first()

    if not recurring:
        return False

    recurring.soft_delete()
    return True


@transactional
def generate_due_expenses(
    user_id: int,
    session: Session = None,
) -> list[Expense]:
    """
    Generate expenses from recurring schedules that are due.

    For each active schedule whose next_date is on or before today, one
    Expense is created per missed occurrence (capped to avoid runaway
    catch-up), then the schedule advances to its next occurrence.

    Args:
        user_id: User ID
        session: Database session

    Returns:
        List of created Expense models
    """
    today = date.today()

    due = session.query(RecurringExpense).filter(
        RecurringExpense.user_id == user_id,
        RecurringExpense.is_active == True,
        RecurringExpense.deleted_at.is_(None),
        RecurringExpense.next_date <= today,
    ).all()

    created: list[Expense] = []

    for recurring in due:
        # Cap catch-up generation to one year of occurrences
        guard = 0
        while recurring.should_generate(today) and guard < 366:
            expense = Expense(
                user_id=recurring.user_id,
                category_id=recurring.category_id,
                amount=recurring.amount,
                date=recurring.next_date,
                description=recurring.description or f"Recurring {recurring.frequency} expense",
            )
            session.add(expense)
            created.append(expense)
            recurring.mark_generated(today)
            guard += 1

    return created


@transactional
def upload_receipt(
    expense_id: int,
    file_path: str | Path,
    mime_type: str,
    file_name: str | None = None,
    file_size: int | None = None,
    session: Session = None,
) -> Receipt:
    """
    Attach a receipt to an expense (replaces any existing receipt).

    Args:
        expense_id: Expense ID
        file_path: Stored file path
        mime_type: MIME type (e.g., image/jpeg, application/pdf)
        file_name: Original file name (defaults to basename of file_path)
        file_size: File size in bytes (defaults to on-disk size)
        session: Database session

    Returns:
        Created Receipt model

    Raises:
        ExpenseNotFoundError: If the expense doesn't exist
        ValueError: If the MIME type isn't allowed
    """
    expense = session.query(Expense).filter(
        Expense.id == expense_id,
        Expense.deleted_at.is_(None),
    ).first()

    if not expense:
        raise ExpenseNotFoundError()

    if file_name is None:
        file_name = Path(file_path).name
    if file_size is None:
        file_size = Path(file_path).stat().st_size

    # Soft-delete an existing receipt for this expense before replacing it
    existing = session.query(Receipt).filter(
        Receipt.expense_id == expense_id,
        Receipt.deleted_at.is_(None),
    ).first()
    if existing:
        existing.soft_delete()

    receipt = Receipt(
        expense_id=expense_id,
        file_name=file_name,
        file_path=str(file_path),
        file_size=int(file_size),
        mime_type=mime_type.lower().strip(),
    )

    session.add(receipt)
    session.flush()

    return receipt


def _next_monthly_occurrence(day: int, from_date: date) -> date:
    """
    Compute the next occurrence of ``day`` on or after ``from_date``.

    Handles months with fewer days by clamping to the last day.

    Args:
        day: Day of the month (1-31)
        from_date: Reference date

    Returns:
        The next date matching ``day``
    """
    try:
        candidate = from_date.replace(day=day)
    except ValueError:
        last_day = calendar.monthrange(from_date.year, from_date.month)[1]
        candidate = from_date.replace(day=last_day)

    if candidate < from_date:
        month = from_date.month + 1
        year = from_date.year + (month - 1) // 12
        month = (month - 1) % 12 + 1
        last_day = calendar.monthrange(year, month)[1]
        candidate = date(year, month, min(day, last_day))

    return candidate


def _default_budget_period(period: str, today: date | None = None) -> tuple[date, date]:
    """
    Compute default (start_date, end_date) for a budget period.

    Args:
        period: Budget period (daily, weekly, monthly, yearly)
        today: Reference date (defaults to today)

    Returns:
        Tuple of (start_date, end_date)
    """
    if today is None:
        today = date.today()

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


# ------------------------------------------------------------------ #
# REST API query helpers                                              #
# ------------------------------------------------------------------ #

def _serialize_expense(expense: Expense, category_name: str | None = None) -> dict[str, Any]:
    """
    Serialize an Expense ORM object into an API response dict.

    Args:
        expense: Expense model
        category_name: Pre-joined category name (avoids a lazy load)

    Returns:
        Dict with amounts as floats and category name resolved
    """
    data = expense.to_dict(exclude={"deleted_at", "created_by", "updated_by", "version"})
    data["amount"] = float(expense.amount)
    data["date"] = str(expense.date)
    data["category"] = category_name or (expense.category.name if expense.category else None)
    return data


def _serialize_budget(budget: Budget, session: Session) -> dict[str, Any]:
    """
    Serialize a Budget ORM object into an API response dict.

    Args:
        budget: Budget model
        session: Open database session (used for spending stats)

    Returns:
        Dict with amounts as floats and category name resolved
    """
    data = budget.to_dict(exclude={"deleted_at", "created_by", "updated_by", "version"})
    data["amount"] = float(budget.amount)
    data["category"] = budget.category.name if budget.category else None
    data["spent"] = float(budget.calculate_spent(session))
    data["remaining"] = float(budget.calculate_remaining(session))
    data["percentage_used"] = budget.calculate_percentage_used(session)
    data["is_exceeded"] = budget.is_exceeded(session)
    return data


@transactional
def get_expenses_paginated(
    user_id: int,
    page: int = 1,
    per_page: int = 20,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    min_amount: float | None = None,
    max_amount: float | None = None,
    sort: str = "date",
    order: str = "desc",
    session: Session = None,
) -> dict[str, Any]:
    """
    Get a paginated, filtered list of expenses for a user (API).

    Args:
        user_id: User ID
        page: Page number (1-based)
        per_page: Items per page
        category: Optional category name filter
        start_date: Optional start date filter (YYYY-MM-DD)
        end_date: Optional end date filter (YYYY-MM-DD)
        min_amount: Optional minimum amount filter
        max_amount: Optional maximum amount filter
        sort: Sort column: 'date' or 'amount'
        order: Sort order: 'asc' or 'desc'
        session: Database session

    Returns:
        Dict with items, total, page, per_page, pages
    """
    page = max(1, page)
    per_page = max(1, min(per_page, 100))

    base = session.query(Expense).join(
        Category, Expense.category_id == Category.id
    ).filter(
        Expense.user_id == user_id,
        Expense.deleted_at.is_(None),
    )

    if category:
        base = base.filter(func.lower(Category.name) == category.strip().lower())
    if start_date:
        base = base.filter(Expense.date >= start_date)
    if end_date:
        base = base.filter(Expense.date <= end_date)
    if min_amount is not None:
        base = base.filter(Expense.amount >= min_amount)
    if max_amount is not None:
        base = base.filter(Expense.amount <= max_amount)

    total = base.count()

    if total == 0:
        return {"items": [], "total": 0, "page": page, "per_page": per_page, "pages": 0}

    pages = math.ceil(total / per_page)
    page = min(page, pages)

    sort_col = Expense.amount if sort == "amount" else Expense.date
    if order == "asc":
        query = base.order_by(sort_col.asc(), Expense.id.asc())
    else:
        query = base.order_by(sort_col.desc(), Expense.id.desc())

    expenses = query.options(joinedload(Expense.category)).offset(
        (page - 1) * per_page
    ).limit(per_page).all()

    items = [
        _serialize_expense(exp, exp.category.name if exp.category else None)
        for exp in expenses
    ]

    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": pages,
    }


@transactional
def get_expense_api(expense_id: int, session: Session = None) -> dict[str, Any] | None:
    """
    Get a single expense serialized for the API (with category name).

    Args:
        expense_id: Expense ID
        session: Database session

    Returns:
        Expense dict, or None if not found
    """
    row = session.query(Expense, Category.name.label("category_name")).join(
        Category, Expense.category_id == Category.id
    ).filter(
        Expense.id == expense_id,
        Expense.deleted_at.is_(None),
    ).first()

    if not row:
        return None

    expense, category_name = row
    return _serialize_expense(expense, category_name)


@transactional
def update_expense_fields(
    expense_id: int,
    amount: float | Decimal | None = None,
    category: str | None = None,
    date: str | None = None,
    description: str | None = None,
    merchant: str | None = None,
    payment_method: str | None = None,
    session: Session = None,
) -> dict[str, Any] | None:
    """
    Partially update an existing expense (API).

    Only the fields provided are changed; the model's validators run on
    each assignment and raise ValueError for invalid values.

    Args:
        expense_id: Expense ID
        amount: Optional new amount
        category: Optional new category name
        date: Optional new date (YYYY-MM-DD)
        description: Optional new description
        merchant: Optional new merchant
        payment_method: Optional new payment method
        session: Database session

    Returns:
        Serialized updated expense dict, or None if expense not found

    Raises:
        ValueError: If a provided value is invalid or category is unknown
    """
    expense = session.query(Expense).filter(
        Expense.id == expense_id,
        Expense.deleted_at.is_(None),
    ).first()

    if not expense:
        return None

    if amount is not None:
        expense.amount = Decimal(str(amount))
    if category is not None:
        cat = session.query(Category).filter(
            Category.name == category,
            Category.deleted_at.is_(None),
            Category.is_active == True,
        ).first()
        if not cat:
            raise ValueError(f"Category '{category}' not found")
        expense.category_id = cat.id
    if date is not None:
        try:
            expense_date = datetime.strptime(date, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            raise ValueError("Date must be in YYYY-MM-DD format")
        expense.date = expense_date
    if description is not None:
        expense.description = description
    if merchant is not None:
        expense.merchant = merchant
    if payment_method is not None:
        expense.payment_method = payment_method

    return _serialize_expense(expense)


@transactional
def get_user_profile(user_id: int, session: Session = None) -> dict[str, Any] | None:
    """
    Get a user's full profile serialized via to_dict() (API).

    Args:
        user_id: User ID
        session: Database session

    Returns:
        User dict with all public fields, or None if not found
    """
    user = session.query(User).filter(
        User.id == user_id,
        User.deleted_at.is_(None),
    ).first()

    if not user:
        return None

    return user.to_dict()


@transactional
def get_user_object(user_id: int, session: Session = None) -> User | None:
    """
    Get a User ORM object by ID (for auth decorators).

    Args:
        user_id: User ID
        session: Database session

    Returns:
        User model or None if not found/deleted
    """
    return session.query(User).filter(
        User.id == user_id,
        User.deleted_at.is_(None),
    ).first()


@transactional
def record_login(user_id: int, session: Session = None) -> None:
    """
    Record a successful login (updates last_login_at, resets failures).

    Args:
        user_id: User ID
        session: Database session
    """
    user = session.query(User).filter(
        User.id == user_id,
        User.deleted_at.is_(None),
    ).first()

    if user:
        user.record_successful_login()


@transactional
def get_categories(session: Session = None) -> list[dict[str, Any]]:
    """
    Get all active expense categories (API).

    Args:
        session: Database session

    Returns:
        List of category dicts with id, name, slug, icon, color
    """
    categories = session.query(Category).filter(
        Category.deleted_at.is_(None),
        Category.is_active == True,
    ).order_by(Category.sort_order, Category.name).all()

    return [
        {
            "id": cat.id,
            "name": cat.name,
            "slug": cat.slug,
            "icon": cat.icon,
            "color": cat.color,
            "sort_order": cat.sort_order,
        }
        for cat in categories
    ]


@transactional
def get_budgets(user_id: int, session: Session = None) -> list[dict[str, Any]]:
    """
    Get a user's budgets with spending stats (API).

    Args:
        user_id: User ID
        session: Database session

    Returns:
        List of budget dicts including spent, remaining, percentage_used
    """
    budgets = session.query(Budget).filter(
        Budget.user_id == user_id,
        Budget.deleted_at.is_(None),
    ).order_by(Budget.created_at.desc()).all()

    return [_serialize_budget(b, session) for b in budgets]


@transactional
def get_budget_by_id(
    budget_id: int, user_id: int, session: Session = None
) -> dict[str, Any] | None:
    """
    Get a single budget serialized for the API.

    Args:
        budget_id: Budget ID
        user_id: Owner user ID
        session: Database session

    Returns:
        Budget dict, or None if not found / not owned
    """
    budget = session.query(Budget).filter(
        Budget.id == budget_id,
        Budget.user_id == user_id,
        Budget.deleted_at.is_(None),
    ).first()

    if not budget:
        return None

    return _serialize_budget(budget, session)


@transactional
def create_budget(
    user_id: int,
    amount: float | Decimal,
    period: str,
    start_date=None,
    end_date=None,
    category_id: int | None = None,
    category_name: str | None = None,
    alert_threshold: int = 80,
    session: Session = None,
) -> Budget:
    """
    Create a new budget (API and web).

    Args:
        user_id: User ID
        amount: Budget amount
        period: Budget period (daily, weekly, monthly, yearly)
        start_date: Optional budget start date; defaults to the start of
            the current period when omitted
        end_date: Optional budget end date; defaults to the end of the
            current period when omitted
        category_id: Category ID (one of category_id/category_name required)
        category_name: Category name fallback
        alert_threshold: Alert threshold percentage (0-100)
        session: Database session

    Returns:
        Created Budget model

    Raises:
        CategoryNotFoundError: If the category doesn't exist
        ValueError: If validation fails
    """
    if category_id is not None:
        category = session.query(Category).filter(
            Category.id == category_id,
            Category.deleted_at.is_(None),
            Category.is_active == True,
        ).first()
    elif category_name:
        category = session.query(Category).filter(
            Category.name == category_name,
            Category.deleted_at.is_(None),
            Category.is_active == True,
        ).first()
    else:
        raise ValueError("category_id or category is required")

    if not category:
        raise CategoryNotFoundError("Category not found")

    period = period.lower().strip()

    # Derive missing dates from the current period
    if not start_date or not end_date:
        default_start, default_end = _default_budget_period(period)
        start_date = start_date or default_start
        end_date = end_date or default_end

    budget = Budget(
        user_id=user_id,
        category_id=category.id,
        amount=Decimal(str(amount)),
        period=period,
        start_date=start_date,
        end_date=end_date,
        alert_threshold=alert_threshold,
    )

    session.add(budget)
    session.flush()

    return budget


@transactional
def delete_budget(budget_id: int, user_id: int, session: Session = None) -> bool:
    """
    Soft-delete a budget owned by a user.

    Args:
        budget_id: Budget ID
        user_id: Owner user ID
        session: Database session

    Returns:
        True if deleted, False if not found / not owned
    """
    budget = session.query(Budget).filter(
        Budget.id == budget_id,
        Budget.user_id == user_id,
        Budget.deleted_at.is_(None),
    ).first()

    if not budget:
        return False

    budget.soft_delete()
    return True

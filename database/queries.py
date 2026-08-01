# database/queries.py
from __future__ import annotations
import sqlite3
from datetime import datetime

from .db import get_db  # reuse the existing connection helper

# ----------------------------------------------------------------------
# Helper: format a date stored as TEXT (YYYY-MM-DD) -> "Month YYYY"
# ----------------------------------------------------------------------
def _format_month_year(date_str: str) -> str:
    try:
        # If the string contains a time part, split on space and take the date part
        if " " in date_str:
            date_str = date_str.split()[0]
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%B %Y")
    except ValueError:
        return date_str  # fallback – should not happen with correct data


def get_user_by_id(user_id: int) -> dict | None:
    """
    Return a dict with user info: name, email, initials, member_since.
    """
    conn = get_db()
    try:
        row = conn.execute(
            """
            SELECT name, email, created_at
            FROM users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()
        if row is None:
            return None
        # initials: first letters of each word in name, uppercased
        name = row["name"]
        # simple: take first letter of each word, join, uppercase
        initials = "".join(part[0] for part in name.split() if part).upper()[:2]
        # if only one letter, duplicate it? Not required but we'll keep as is.
        member_since = _format_month_year(row["created_at"])
        return {
            "name": name,
            "email": row["email"],
            "initials": initials,
            "member_since": member_since,
        }
    finally:
        conn.close()


def get_summary_stats(user_id: int) -> dict:
    """
    Return summary statistics for a user:
        total_spent (string with 2 decimals),
        transaction_count (int),
        top_category (string or "—" if no expenses),
        top_category_amount (float, amount for the top category, 0.0 if none)
    """
    conn = get_db()
    try:
        # total spent and count
        agg = conn.execute(
            """
            SELECT
                COALESCE(SUM(amount), 0) AS total,
                COUNT(*) AS cnt
            FROM expenses
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

        total_raw = float(agg["total"]) if agg["total"] is not None else 0.0
        total_spent = f"{total_raw:.2f}"
        transaction_count = int(agg["cnt"])

        # top category – the category with the highest summed amount
        top_row = conn.execute(
            """
            SELECT category, SUM(amount) AS cat_total
            FROM expenses
            WHERE user_id = ?
            GROUP BY category
            ORDER BY cat_total DESC, category
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()

        if top_row and top_row["cat_total"] is not None:
            top_category = top_row["category"]
            top_category_amount = float(top_row["cat_total"])
        else:
            top_category = "—"
            top_category_amount = 0.0

        return {
            "total_spent": total_spent,
            "transaction_count": transaction_count,
            "top_category": top_category,
            "top_category_amount": top_category_amount,
        }
    finally:
        conn.close()


def get_recent_transactions(user_id: int, limit: int = 10) -> list[dict]:
    """
    Return the most recent expenses for a user, newest first.
    Each item: {date, description, category, amount}
    """
    conn = get_db()
    try:
        rows = conn.execute(
            """
            SELECT date, description, category, amount
            FROM expenses
            WHERE user_id = ?
            ORDER BY date DESC, id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        # Convert sqlite3.Row objects to plain dicts for the template
        return [
            {
                "date": r["date"],
                "description": r["description"] or "",
                "category": r["category"],
                "amount": f"{r['amount']:.2f}",  # keep two decimals; template will prepend ₹
            }
            for r in rows
        ]
    finally:
        conn.close()


def get_category_breakdown(user_id: int) -> list[dict]:
    """
    Return a list of categories with their total amount and bar class for width.
    Each item: {name, total (string with 2 decimals), bar_class (e.g., "bar-w-80")}.
    The bar width is based on the proportion of the maximum amount (rounded to nearest 10).
    """
    conn = get_db()
    try:
        # Get raw sums per category
        rows = conn.execute(
            """
            SELECT category, SUM(amount) AS total
            FROM expenses
            WHERE user_id = ?
            GROUP BY category
            """,
            (user_id,),
        ).fetchall()

        if not rows:
            return []  # no expenses → empty list

        # Convert to list of dicts with float totals
        cat_list = [
            {"name": r["category"], "total_raw": float(r["total"])}
            for r in rows
        ]

        # Find the maximum total to scale bar widths
        max_total = max(item["total_raw"] for item in cat_list)
        if max_total == 0:
            # All amounts zero -> set bar width to 10 (minimum visible) or 0? We'll use 10.
            for item in cat_list:
                item["total"] = f"{item['total_raw']:.2f}"
                item["bar_class"] = "bar-w-10"
            return cat_list

        # Build result with total string and bar class
        for item in cat_list:
            # Format total as string with two decimals
            item["total"] = f"{item['total_raw']:.2f}"
            # Compute percentage of max, round to nearest 10, clamp between 10 and 100
            pct_of_max = (item["total_raw"] / max_total) * 100
            # Round to nearest 10
            rounded = int(round(pct_of_max / 10) * 10)
            # Ensure at least 10 (so bar is visible) and at most 100
            if rounded < 10:
                rounded = 10
            if rounded > 100:
                rounded = 100
            item["bar_class"] = f"bar-w-{rounded}"
            # Remove the raw key
            del item["total_raw"]

        # Optional: sort by amount descending for consistent ordering
        cat_list.sort(key=lambda x: float(x["total"]), reverse=True)
        return cat_list
    finally:
        conn.close()
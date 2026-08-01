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


def get_summary_stats(user_id: int, start_date: str = None, end_date: str = None) -> dict:
    """
    Return summary statistics for a user:
        total_spent (float),
        transaction_count (int),
        top_category (string or "—" if no expenses),
        top_category_amount (float, amount for the top category, 0.0 if none)
    """
    conn = get_db()
    try:
        # Build conditions and parameters
        conditions = ["user_id = ?"]
        params = [user_id]

        # Add date filters if provided
        if start_date:
            conditions.append("date >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("date <= ?")
            params.append(end_date)

        where_clause = " AND ".join(conditions)

        # total spent and count
        agg = conn.execute(
            f"""
            SELECT
                COALESCE(SUM(amount), 0) AS total,
                COUNT(*) AS cnt
            FROM expenses
            WHERE {where_clause}
            """,
            params,
        ).fetchone()

        total_spent = float(agg["total"]) if agg["total"] is not None else 0.0
        transaction_count = int(agg["cnt"])

        # top category – the category with the highest summed amount
        top_row = conn.execute(
            f"""
            SELECT category, SUM(amount) AS cat_total
            FROM expenses
            WHERE {where_clause}
            GROUP BY category
            ORDER BY cat_total DESC, category
            LIMIT 1
            """,
            params,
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


def get_recent_transactions(user_id: int, limit: int = 10, start_date: str = None, end_date: str = None) -> list[dict]:
    """
    Return the most recent expenses for a user, newest first.
    Each item: {date, description, category, amount}
    """
    conn = get_db()
    try:
        # Build conditions and parameters
        conditions = ["user_id = ?"]
        params = [user_id]

        # Add date filters if provided
        if start_date:
            conditions.append("date >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("date <= ?")
            params.append(end_date)

        where_clause = " AND ".join(conditions)

        # Add limit parameter
        params.append(limit)

        rows = conn.execute(
            f"""
            SELECT date, description, category, amount
            FROM expenses
            WHERE {where_clause}
            ORDER BY date DESC, id DESC
            LIMIT ?
            """,
            params,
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


def get_category_breakdown(user_id: int, start_date: str = None, end_date: str = None) -> list[dict]:
    """
    Return a list of categories with their total amount and percentage of total.
    Each item: {name, amount (float), pct (int percentage of total, rounded to nearest int)}.
    The pct values sum to 100; uses integer rounding and adjusts the largest category
    to absorb any rounding remainder.
    """
    conn = get_db()
    try:
        # Build conditions and parameters
        conditions = ["user_id = ?"]
        params = [user_id]

        # Add date filters if provided
        if start_date:
            conditions.append("date >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("date <= ?")
            params.append(end_date)

        where_clause = " AND ".join(conditions)

        # Get raw sums per category
        rows = conn.execute(
            f"""
            SELECT category, SUM(amount) AS total
            FROM expenses
            WHERE {where_clause}
            GROUP BY category
            """,
            params,
        ).fetchall()

        if not rows:
            return []  # no expenses → empty list

        # Convert to list of dicts with float totals
        cat_list = [
            {"name": r["category"], "amount": float(r["total"])}
            for r in rows
        ]

        # Calculate total across all categories
        total_amount = sum(item["amount"] for item in cat_list)

        if total_amount == 0:
            # All amounts zero -> set percentage to 0 for all
            for item in cat_list:
                item["pct"] = 0
            # Adjust first category to make sum 100 (if there are categories)
            if cat_list:
                cat_list[0]["pct"] = 100
            return cat_list

        # Calculate initial percentages (as floats)
        for item in cat_list:
            item["pct_float"] = (item["amount"] / total_amount) * 100

        # Get integer percentages by rounding
        for item in cat_list:
            item["pct"] = int(round(item["pct_float"]))

        # Calculate sum of rounded percentages
        sum_pct = sum(item["pct"] for item in cat_list)

        # Adjust to make sum exactly 100
        # Add/subtract the difference from the largest category
        difference = 100 - sum_pct
        if difference != 0 and cat_list:
            # Find index of category with largest amount (to minimize visual impact)
            max_idx = max(range(len(cat_list)), key=lambda i: cat_list[i]["amount"])
            cat_list[max_idx]["pct"] += difference

            # Ensure percentage stays in valid range 0-100
            if cat_list[max_idx]["pct"] < 0:
                cat_list[max_idx]["pct"] = 0
            elif cat_list[max_idx]["pct"] > 100:
                cat_list[max_idx]["pct"] = 100

        # Remove temporary key
        for item in cat_list:
            del item["pct_float"]

        # Sort by amount descending for consistent ordering
        cat_list.sort(key=lambda x: x["amount"], reverse=True)
        return cat_list
    finally:
        conn.close()
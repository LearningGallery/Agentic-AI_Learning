import os
import re

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import create_user, get_db, get_user_by_email, init_db, seed_db
from database.queries import get_user_by_id, get_summary_stats, get_recent_transactions, get_category_breakdown

# Compiled regex pattern for date validation (YYYY-MM-DD format)
DATE_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}$')

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")

with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    if not name:
        return render_template("register.html", error="Name is required"), 400
    if not email:
        return render_template("register.html", error="Email is required"), 400
    if len(password) < 8:
        return render_template(
            "register.html", error="Password must be at least 8 characters"
        ), 400
    if get_user_by_email(email):
        return render_template(
            "register.html", error="An account with this email already exists"
        ), 400

    user_id = create_user(name, email, password)
    session["user_id"] = user_id
    session["name"] = name
    return redirect(url_for("landing"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template(
            "login.html", error="Email and password are required"
        ), 400

    user = get_user_by_email(email)
    if user is None or not check_password_hash(user["password_hash"], password):
        return render_template("login.html", error="Invalid email or password"), 401

    session["user_id"] = user["id"]
    session["name"] = user["name"]
    return redirect(url_for("profile"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    user_id = session["user_id"]

    # --------------------------------------------------------------
    # SubAgent: user info (optional, but we keep here)
    # --------------------------------------------------------------
    user = get_user_by_id(user_id)  # returns dict with name,email,initials,member_since

    # --------------------------------------------------------------
    # SubAgent 2 – Summary stats
    # --------------------------------------------------------------
    # >>> BEGIN SUBAGENT 2 SECTION >>>
    # Get date filter parameters from query string
    start_date = request.args.get('start_date', None)
    end_date = request.args.get('end_date', None)

    # Validate date format (YYYY-MM-DD)
    # If invalid, treat as None to fall back to default behavior
    validated_start_date = start_date if start_date and DATE_PATTERN.match(start_date) else None
    validated_end_date = end_date if end_date and DATE_PATTERN.match(end_date) else None

    stats_data = get_summary_stats(user_id, validated_start_date, validated_end_date)
    if stats_data["top_category"] == "—":
        top_category_value = "—"
        top_category_sublabel = "₹0.00"
    else:
        top_category_value = stats_data["top_category"]
        top_category_sublabel = f"₹{stats_data['top_category_amount']:.2f}"

    # Determine sublabel for total spent based on whether filtering is active
    if validated_start_date or validated_end_date:
        # Show date range in sublabel when filtering is active
        date_range = []
        if validated_start_date:
            date_range.append(f"from {validated_start_date}")
        if validated_end_date:
            date_range.append(f"to {validated_end_date}")
        date_range_str = " ".join(date_range) if date_range else ""
        total_spent_sublabel = date_range_str
    else:
        # Default behavior - show "this month" when no filters applied
        total_spent_sublabel = "this month"

    stats = [
        {"label": "Total spent", "value": f"₹{stats_data['total_spent']:.2f}", "sublabel": total_spent_sublabel},
        {"label": "Transactions", "value": str(stats_data["transaction_count"]), "sublabel": "logged"},
        {"label": "Top category", "value": top_category_value, "sublabel": top_category_sublabel},
    ]
    # <<< END SUBAGENT 2 SECTION <<<

    # --------------------------------------------------------------
    # SubAgent 1 – Transaction history
    # --------------------------------------------------------------
    # >>> BEGIN SUBAGENT 1 SECTION >>>
    transactions = get_recent_transactions(user_id, start_date=validated_start_date, end_date=validated_end_date)
    # <<< END SUBAGENT 1 SECTION <<<

    # --------------------------------------------------------------
    # SubAgent 3 – Category breakdown
    # --------------------------------------------------------------
    # >>> BEGIN SUBAGENT 3 SECTION >>>
    categories = get_category_breakdown(user_id, start_date=validated_start_date, end_date=validated_end_date)
    # <<< END SUBAGENT 3 SECTION <<<

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        transactions=transactions,
        categories=categories,
    )


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)

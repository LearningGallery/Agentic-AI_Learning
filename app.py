import os

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import create_user, get_db, get_user_by_email, init_db, seed_db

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
    return redirect(url_for("profile"))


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

    user = {
        "name": "Demo User",
        "email": "demo@spendly.com",
        "initials": "DU",
        "member_since": "March 2025",
    }

    stats = [
        {"label": "Total spent", "value": "₹421.24", "sublabel": "this month"},
        {"label": "Transactions", "value": "8", "sublabel": "logged"},
        {"label": "Top category", "value": "Shopping", "sublabel": "₹150.00"},
    ]

    transactions = [
        {"date": "2026-07-27", "description": "Groceries", "category": "Food", "amount": "45.50"},
        {"date": "2026-07-25", "description": "Bus pass", "category": "Transport", "amount": "12.00"},
        {"date": "2026-07-23", "description": "Electricity bill", "category": "Bills", "amount": "89.99"},
        {"date": "2026-07-21", "description": "Pharmacy", "category": "Health", "amount": "25.00"},
        {"date": "2026-07-18", "description": "Movie night", "category": "Entertainment", "amount": "60.00"},
        {"date": "2026-07-16", "description": "New shoes", "category": "Shopping", "amount": "150.00"},
        {"date": "2026-07-13", "description": "Coffee", "category": "Food", "amount": "8.75"},
        {"date": "2026-07-10", "description": "Misc", "category": "Other", "amount": "30.00"},
    ]

    categories = [
        {"name": "Shopping", "total": "150.00", "bar_class": "bar-w-100"},
        {"name": "Bills", "total": "89.99", "bar_class": "bar-w-60"},
        {"name": "Entertainment", "total": "60.00", "bar_class": "bar-w-40"},
        {"name": "Food", "total": "54.25", "bar_class": "bar-w-40"},
        {"name": "Other", "total": "30.00", "bar_class": "bar-w-20"},
        {"name": "Health", "total": "25.00", "bar_class": "bar-w-20"},
        {"name": "Transport", "total": "12.00", "bar_class": "bar-w-10"},
    ]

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

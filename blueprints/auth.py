"""
Authentication blueprint - handles registration, login, and logout.

Implements:
- Session-based authentication with password hashing
- CSRF-protected forms
- Rate limiting on auth endpoints
- Input validation with generic error messages (prevents email enumeration)
- Session security hardening
"""

import re

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from database.queries import create_user, get_user_by_email
from extensions import limiter
from logging_config import get_logger

auth_bp = Blueprint("auth", __name__)
logger = get_logger(__name__)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def register():
    """User registration with server-side validation."""
    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    # --- Validation -------------------------------------------------
    if not name or len(name) < 2:
        return render_template(
            "register.html", error="Name must be at least 2 characters"
        ), 400
    if not EMAIL_PATTERN.match(email):
        return render_template(
            "register.html", error="Please enter a valid email address"
        ), 400
    if len(email) > 254:
        return render_template(
            "register.html", error="Email address is too long"
        ), 400
    if len(password) < 8:
        return render_template(
            "register.html", error="Password must be at least 8 characters"
        ), 400
    if len(password) > 128:
        return render_template(
            "register.html", error="Password must be at most 128 characters"
        ), 400
    if password != confirm_password:
        return render_template(
            "register.html", error="Passwords do not match"
        ), 400

    # Use generic message to prevent email enumeration
    existing = get_user_by_email(email)
    if existing:
        logger.info("Registration attempt with existing email", email_hash=hash(email))
        return render_template(
            "register.html", error="Unable to create account with these details"
        ), 409

    user = create_user(name, email, password)

    # Establish session with secure settings
    session.permanent = True
    session["user_id"] = user.id
    session["name"] = user.name
    session["email"] = user.email

    logger.info("New user registered", user_id=user.id)
    return redirect(url_for("profile.index"))


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():
    """User login with rate limiting and generic error messages."""
    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template(
            "login.html", error="Email and password are required"
        ), 400

    user = get_user_by_email(email)

    # Check account lock before password verification
    if user is not None and user.is_locked():
        logger.warning("Login attempt on locked account", user_id=user.id)
        return render_template(
            "login.html", error="Account temporarily locked. Try again later."
        ), 423

    if user is None or not user.check_password(password):
        if user is not None:
            from database.session import get_session_factory

            user.record_failed_login()
            session_factory = get_session_factory()
            with session_factory() as db_session:
                db_session.add(user)
                db_session.commit()

        logger.warning(
            "Failed login attempt",
            email_hash=hash(email) if email else None,
            ip=request.remote_addr,
        )
        return render_template(
            "login.html", error="Invalid email or password"
        ), 401

    # Successful login - record it
    user.record_successful_login()
    from database.session import get_session_factory

    session_factory = get_session_factory()
    with session_factory() as db_session:
        db_session.add(user)
        db_session.commit()

    session.permanent = True
    session["user_id"] = user.id
    session["name"] = user.name
    session["email"] = user.email

    logger.info("User logged in", user_id=user.id)
    return redirect(url_for("profile.index"))


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """User logout. Uses POST to prevent CSRF logout attacks."""
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("landing"))

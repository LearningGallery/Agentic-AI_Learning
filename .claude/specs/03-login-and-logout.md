# Spec: Login and Logout

## Overview
This step wires up real authentication for Spendly. The `/login` route currently only renders a static template with no form handling, and `/logout` is a placeholder stub. This feature adds a `POST /login` handler that looks up the user by email, verifies the password against the stored hash with `werkzeug`, and starts a session — and a working `GET /logout` that clears the session. This is the second half of authentication (after registration in Step 2) and lets an existing user actually sign in and out of Spendly.

## Depends on
- Step 1 (Database Setup) — requires `get_db()`, `init_db()`, and the `users` table with `email` UNIQUE constraint and `password_hash` column.
- Step 2 (Registration) — requires `get_user_by_email(email)` in `database/db.py`, the `session` setup (`app.secret_key`) in `app.py`, and the convention of storing the logged-in user as `session["user_id"]`.

## Routes
- `GET /login` — render the login form (already exists, unchanged) — public
- `POST /login` — validate credentials, start session, redirect to a logged-in page — public
- `GET /logout` — clear the session, redirect to the landing page — logged-in

## Database changes
No database changes. `users` table (id, name, email, password_hash, created_at) from Step 1 and `get_user_by_email()` from Step 2 already support login as-is. Verified against `database/db.py`.

## Templates
- **Create:** none
- **Modify:** `templates/login.html` — no structural change needed; the existing `{% if error %}` block already displays validation/auth errors, same pattern as `register.html`

## Files to change
- `app.py`
  - Add `POST` method to the `/login` route: read `email`/`password` from the form, look up the user with `get_user_by_email`, verify the password with `werkzeug.security.check_password_hash`, and:
    - On success: set `session["user_id"]` to the user's id and redirect to `/profile`
    - On failure (no matching user, or wrong password): re-render `login.html` with a generic `error` (e.g. "Invalid email or password") and an appropriate HTTP status (e.g. 401) — do not reveal whether the email exists
  - Replace the `/logout` placeholder stub with a real handler: clear the session (`session.pop("user_id", None)` or `session.clear()`) and redirect to `/` (landing page)
  - Import `check_password_hash` from `werkzeug.security`

## Files to create
No new files.

## New dependencies
No new dependencies. Use `werkzeug.security.check_password_hash` (already installed) and Flask's built-in `session`.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (verify with `check_password_hash`, never compare raw strings)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Validate: email and password are both non-empty before querying the database
- Use one generic error message for both "no such email" and "wrong password" cases — do not leak which one failed
- On success, store the user's id in `session["user_id"]` and redirect to `/profile` (Step 4 route, currently a placeholder)
- `/logout` must work whether or not a session currently exists (no error if already logged out)
- Do not modify `/register` or the `users`/`expenses` schema in this step — only login and logout

## Definition of done
- [ ] Visiting `/login` and submitting the demo user's correct email/password (`demo@spendly.com` / `demo123`) redirects and sets `session["user_id"]`
- [ ] Submitting a correct email with the wrong password shows a generic error on `/login` and does not set a session
- [ ] Submitting an email that doesn't exist shows the same generic error on `/login` and does not set a session
- [ ] Submitting with a missing email or password shows an error and does not query the database with empty values
- [ ] Visiting `/logout` after logging in clears the session and redirects to `/`
- [ ] Visiting `/logout` while not logged in does not raise an error and redirects to `/`
- [ ] App starts without errors and existing `/register`, `/terms`, `/privacy` routes still work unchanged

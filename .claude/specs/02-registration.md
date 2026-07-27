# Spec: Registration

## Overview
This step wires up real user registration for Spendly. The `/register` route currently only renders a static template with no form handling. This feature adds a `POST /register` handler that validates input, checks for duplicate emails, hashes the password with `werkzeug`, inserts a new row into the `users` table, and starts a session for the new user. This is the first step that lets a real visitor become a Spendly user, and it depends on the SQLite schema and `database/db.py` functions built in Step 1.

## Depends on
- Step 1 (Database Setup) — requires `get_db()`, `init_db()`, and the `users` table with `email` UNIQUE constraint and `password_hash` column.

## Routes
- `GET /register` — render the registration form (already exists, unchanged) — public
- `POST /register` — validate form data, create the user, start session, redirect to a logged-in page — public

## Database changes
No database changes. `users` table (id, name, email, password_hash, created_at) from Step 1 already supports registration as-is. Verified against `database/db.py`.

## Templates
- **Create:** none
- **Modify:** `templates/register.html` — display validation/duplicate-email errors via the existing `{% if error %}` block (already present, no structural change needed unless field-specific errors are added)

## Files to change
- `app.py` — add `POST` method to `/register` route; add form validation, duplicate-email check, password hashing, insert into `users`, session creation, redirect
- `database/db.py` — add a `create_user(name, email, password)` helper function (parameterised insert, returns new user id or raises on duplicate email) and a `get_user_by_email(email)` helper for the duplicate check

## Files to create
No new files.

## New dependencies
No new dependencies. Use `werkzeug.security.generate_password_hash` (already installed) and Flask's built-in `session`.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (`generate_password_hash`)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Validate: name and email are non-empty, email is not already registered, password is at least 8 characters (matches the placeholder text "Min. 8 characters" already in `register.html`)
- On validation failure, re-render `register.html` with `error` set and an appropriate HTTP status (e.g. 400) — do not redirect on error
- On success, store the new user's id in `session["user_id"]` and redirect to `/profile` (Step 4 route, currently a placeholder)
- Do not implement `/login` or `/logout` in this step — only registration

## Definition of done
- [ ] Visiting `/register` and submitting valid name/email/password creates a new row in the `users` table with a hashed password
- [ ] Submitting the same email twice shows an error on `/register` and does not create a duplicate row
- [ ] Submitting with a password under 8 characters shows an error and does not create a user
- [ ] Submitting with a missing name or email shows an error and does not create a user
- [ ] After successful registration, the browser is redirected and `session["user_id"]` is set to the new user's id
- [ ] App starts without errors and existing `/login`, `/terms`, `/privacy` routes still work unchanged

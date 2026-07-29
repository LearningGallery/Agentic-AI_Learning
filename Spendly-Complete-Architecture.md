# Spendly — Complete Architecture Document

> **Project:** expense-tracker (Spendly)  
> **Type:** Personal Expense Tracking Web Application  
> **Purpose:** Step-by-step learning exercise for agentic AI development  
> **Generated:** 2026-07-29

---

## 1. What Is Spendly?

Spendly is a personal expense tracking web application built as a **single-file Python Flask server** with server-rendered HTML templates. It is designed as a **learning/teaching project** — a "Spendly Learn" edition where students incrementally implement features step by step:

> Database → Registration → Login → Profile → Add/Edit/Delete Expenses

The app lets users register accounts, log in, view a dashboard with expense summaries and category breakdowns, and eventually manage expenses (add, edit, delete).

---

## 2. Tech Stack

| Layer | Technology |
|-------|-----------|
| **Framework** | Flask 3.1.3 (Python 3.11) |
| **Database** | SQLite (file-based, `spendly.db`) |
| **Auth** | Werkzeug password hashing (`generate_password_hash` / `check_password_hash`) |
| **Session** | Flask built-in session cookies (key: `"dev-secret-key"`) |
| **Templates** | Jinja2 — 7 HTML templates extending `base.html` |
| **Styling** | Hand-written CSS (~946 lines), Google Fonts (DM Serif Display + DM Sans) |
| **JavaScript** | Vanilla JS (1 line — placeholder for student work) |
| **Testing** | pytest + pytest-flask (installed but no tests yet) |

### Dependencies (`requirements.txt`)

```
flask==3.1.3
werkzeug==3.1.6
pytest==8.3.5
pytest-flask==1.3.0
```

---

## 3. Project Structure

```
expense-tracker/
├── app.py                       # All routes + view logic (159 lines)
├── spendly.db                   # SQLite database (auto-created)
├── requirements.txt             # 4 dependencies
├── README.md                    # 1 line: "# Agentic-AI_Learning"
├── .gitignore
├── database/
│   ├── __init__.py              # Empty — module marker
│   └── db.py                    # DB helpers (init, seed, CRUD) (~119 lines)
├── templates/
│   ├── base.html                # Shared layout (navbar + footer) (53 lines)
│   ├── landing.html             # Landing page + YouTube modal (154 lines)
│   ├── register.html            # Registration form (51 lines)
│   ├── login.html               # Login form (45 lines)
│   ├── profile.html             # Dashboard — stub/hardcoded data (71 lines)
│   ├── terms.html               # Terms of service (59 lines)
│   └── privacy.html             # Privacy policy (58 lines)
├── static/
│   └── css/style.css            # 947 lines of custom CSS
└── static/js/main.js            # 1 line (placeholder)
```

### Hidden Files (Claude Code Infrastructure)

```
.claude/
├── commands/
│   ├── create-spec.md           # Slash command to create feature specs
│   ├── seed-expense.md          # Slash command to seed dummy expenses
│   └── seed-user.md             # Slash command to seed dummy users
├── plans/
│   └── 01-database-setup.md     # Implementation plan
├── specs/
│   ├── 01-database-setup.md     # Step 1: Database schema
│   ├── 02-registration.md       # Step 2: User registration
│   ├── 03-login-and-logout.md   # Step 3: Login/logout
│   └── 04-profile-page.md       # Step 4: Profile page UI
└── settings.local.json          # Permissions allowlist for Bash commands
```

---

## 4. Architecture — The Three Files That Matter

### `app.py` (159 lines) — The Single Entry Point

The entire application logic lives in one file. There is no separation of concerns between routes, services, or controllers.

```python
import os
from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash
from database.db import create_user, get_db, get_user_by_email, init_db, seed_db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")

# Startup: initialize database and seed demo data
with app.app_context():
    init_db()
    seed_db()

# All routes defined here (see Routing Map below)
```

### `database/db.py` (119 lines) — The Data Layer

```
Functions:
  get_db()           → opens SQLite connection with row_factory + foreign keys
  init_db()          → creates users and expenses tables (idempotent)
  seed_db()          → inserts 1 demo user + 8 sample expenses (runs once)
  get_user_by_email(email) → looks up user by email
  create_user(name, email, password) → validates, hashes, inserts user
```

### `static/css/style.css` (947 lines) — The Design System

CSS custom properties define the entire visual system:

| Variable | Value | Usage |
|----------|-------|-------|
| `--ink` | `#0f0f0f` | Text color |
| `--accent` | `#1a472a` | Primary green |
| `--accent-2` | `#c17f24` | Gold accent |
| `--danger` | `#c0392b` | Error states |
| `--paper` | `#f7f6f3` | Background |

Per-category colors map expense types to consistent hues (Food = gold, Transport = blue, Bills = purple, Health = green, Entertainment = pink, Shopping = brown, Other = gray).

---

## 5. Database Schema

### `users` Table

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT |
| `name` | TEXT | NOT NULL |
| `email` | TEXT | UNIQUE, NOT NULL |
| `password_hash` | TEXT | NOT NULL (werkzeug hash) |
| `created_at` | TEXT | DEFAULT `datetime('now')` |

### `expenses` Table

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT |
| `user_id` | INTEGER | NOT NULL, FOREIGN KEY → users(id) |
| `amount` | REAL | NOT NULL |
| `category` | TEXT | NOT NULL (fixed list of 7 categories) |
| `date` | TEXT | NOT NULL (YYYY-MM-DD format) |
| `description` | TEXT | Nullable |
| `created_at` | TEXT | DEFAULT `datetime('now')` |

### Fixed Categories

```
Food, Transport, Bills, Health, Entertainment, Shopping, Other
```

### Pre-seeded Demo Data

| Field | Value |
|-------|-------|
| Name | Demo User |
| Email | demo@spendly.com |
| Password | demo123 (hashed with werkzeug) |
| Total Expenses | ~₹421.24 across 8 transactions |

---

## 6. Routing Map

| Route | HTTP Methods | Function | Template / Output | Status |
|-------|-------------|----------|-------------------|--------|
| `/` | GET | Landing page | `templates/landing.html` | ✅ Working |
| `/register` | GET, POST | User registration (name, email, password validation + DB insert) | `templates/register.html` | ✅ Working |
| `/login` | GET, POST | User authentication (email + password hash verification) | `templates/login.html` | ✅ Working |
| `/logout` | GET | Clear session | Redirect to `/` | ✅ Working |
| `/profile` | GET | User dashboard with stats, transactions, category bars | `templates/profile.html` | ⚠️ Stub (hardcoded data) |
| `/terms` | GET | Terms of service | `templates/terms.html` | ✅ Working |
| `/privacy` | GET | Privacy policy | `templates/privacy.html` | ✅ Working |
| `/expenses/add` | GET | Add expense form | Returns plain text ("coming in Step 7") | ❌ Stub |
| `/expenses/<int:id>/edit` | GET | Edit expense | Returns plain text ("coming in Step 8") | ❌ Stub |
| `/expenses/<int:id>/delete` | GET | Delete expense | Returns plain text ("coming in Step 9") | ❌ Stub |

**Note:** No API routes exist. Everything is server-rendered HTML via Flask's `render_template()`.

---

## 7. Authentication Flow

### Registration (`POST /register`)
1. Validate: name (non-empty), email (non-empty, not duplicate), password (≥8 characters)
2. On failure: re-render `register.html` with `error` message + HTTP 400
3. On success: hash password with `werkzeug.security.generate_password_hash`, insert into `users`, set `session["user_id"]` and `session["name"]`, redirect to `/profile`

### Login (`POST /login`)
1. Validate: email (non-empty), password (non-empty)
2. Look up user by email with `get_user_by_email()`
3. Verify password with `werkzeug.security.check_password_hash()`
4. On failure: generic "Invalid email or password" error (does not leak if email exists) + HTTP 401
5. On success: set `session["user_id"]` and `session["name"]`, redirect to `/profile`

### Logout (`GET /logout`)
1. Call `session.clear()`
2. Redirect to landing page (`/`)
3. Safe even when not logged in

### Profile Guard (`GET /profile`)
1. Check `session.get("user_id")` — if absent, redirect to `/login`

---

## 8. UI / Template Architecture

### Template Inheritance

All templates extend `base.html`, which provides:

- **Sticky navbar** — Brand "Spendly" (diamond icon + name), conditional "Sign in / Log out" links based on session state
- **Footer** — Brand, tagline ("Track every rupee. Own your finances."), Terms and Privacy links
- **Script hook** — Includes `static/js/main.js`, block for page-specific scripts

### Page Templates

| Template | Purpose | Key Features |
|----------|---------|-------------|
| `landing.html` | Landing/home | Hero ("Track every rupee. Know where it goes."), 3 feature cards, CTA section, "How it works" YouTube modal with autoplay/close |
| `register.html` | Registration | Form (name, email, password), error display, "Sign in" link |
| `login.html` | Login | Form (email, password), generic error display, "Create account" link |
| `profile.html` | Dashboard | User card (initials avatar, name, email), 3 stat tiles, transaction table, category bar chart |
| `terms.html` | Legal | 5 sections: Acceptance, Use, User Data, Liability, Changes |
| `privacy.html` | Legal | 5 sections: Data Collected, Use, Storage, Third Parties, Contact |

### Design System

- **Fonts**: DM Serif Display (headings) + DM Sans (body) — loaded from Google Fonts
- **Breakpoints**: 900px (features/profile stack), 600px (nav hiding)
- **Color system**: 16+ CSS custom properties for text, backgrounds, accents, danger, and 7 per-category colors
- **No CSS frameworks** — 947 lines of hand-written CSS
- **No inline styles** in templates — all styling via CSS classes

---

## 9. Authentication: Implementation Details

| Aspect | Implementation |
|--------|---------------|
| **Library** | `werkzeug.security` (already in requirements.txt) |
| **Password storage** | `generate_password_hash()` — scrypt-based hash |
| **Password verification** | `check_password_hash()` — constant-time comparison |
| **Session storage** | Flask signed cookies (client-side, no server-side store) |
| **Session variables** | `session["user_id"]` (user's integer ID), `session["name"]` (display name) |
| **Secret key** | Environment variable `SECRET_KEY` or hardcoded `"dev-secret-key"` fallback |
| **CSRF protection** | ❌ Not implemented |
| **Rate limiting** | ❌ Not implemented |
| **2FA / OAuth** | ❌ Not implemented |
| **Password reset** | ❌ Not implemented |

---

## 10. Codebase Quality Notes

| Area | Current State | Concern |
|------|--------------|---------|
| **Architecture** | Monolithic — `app.py` is 159 lines handling all routes, validation, and hardcoded data | No separation of concerns; refactor into blueprints as app grows |
| **Profile data** | Hardcoded Python dicts in `/profile` route — no DB queries | Needs wiring to `get_db()` for real data (Step 5) |
| **Input validation** | `.strip()` on form fields only | No sanitization beyond whitespace trimming |
| **SQL injection** | Prevented by parameterized queries | ✅ Correct |
| **Error pages** | No custom 404/500 handlers | Default Flask error pages shown |

---

## 11. Feature Completion Progress

| Step | Feature | Git Commit | Status |
|------|---------|-----------|--------|
| Scaffold | Initial Flask app | `9b5e997` | ✅ |
| Landing | Hero redesign, features, CTA, footer, YouTube modal | `b603854` | ✅ |
| Privacy/Terms | Legal pages with routes | `6b8557e` | ✅ |
| Step 1 | Database setup (schema + seed) | `e263d3b` | ✅ |
| Step 2 | Registration + validation | `7fc7710` | ✅ |
| Step 3 | Login + Logout | `c65d526` | ✅ |
| Step 4 | Profile page UI (stub data) | `4066fa5` | ⚠️ |
| Step 5 | Profile wired to DB queries | — | Pending |
| Step 6 | Budget tracking | — | Pending |
| Step 7 | Add expense | — | Pending |
| Step 8 | Edit expense | — | Pending |
| Step 9 | Delete expense | — | Pending |

**Branch strategy**: Feature branches (`feature/database-setup`, `feature/registration`, `feature/login-logout`, `feature/profile-page-design`) merged into `main` via pull requests.

---

## 12. Things to Keep in Mind for BAU (Business As Usual) Work

### 🔴 Critical (Must Fix Before Any Deployment)

| # | Issue | Details |
|---|-------|---------|
| 1 | **Dev secret key** | `"dev-secret-key"` must be replaced via `SECRET_KEY` env var in any environment outside localhost |
| 2 | **No CSRF protection** | All POST forms (register, login) are vulnerable to cross-site request forgery |
| 3 | **No rate limiting** | Registration and login endpoints can be brute-forced without throttling |
| 4 | **Debug mode on** | `app.run(debug=True)` exposes the Werkzeug debugger — never use in production |
| 5 | **No production WSGI server** | Flask's built-in dev server is not suitable for serving traffic; needs Gunicorn/uWSGI |

### 🟡 Important (Recommended)

| # | Issue | Details |
|---|-------|---------|
| 6 | **No session security flags** | `Secure`, `HttpOnly`, `SameSite` not explicitly set on cookies |
| 7 | **No input sanitization** | Only `.strip()` applied; no XSS protection beyond Jinja2 auto-escaping (verify autoescape is on) |
| 8 | **Error messages leak** | Registration reveals "email already exists" — should be generic per security best practice |
| 9 | **No application logging** | No logging configured; cannot debug or audit production issues |
| 10 | **No error pages** | No custom 404/500 handlers |

### 🟢 Operational (For Growth)

| # | Issue | Details |
|---|-------|---------|
| 11 | **No database indexing** | No index on `expenses.user_id` — time-sensitive queries slow as data grows |
| 12 | **No cascade delete** | Deleting a user does not remove their expenses (orphan records) |
| 13 | **No migrations system** | Schema changes require manual edits to `db.py` |
| 14 | **No backups** | SQLite file backup strategy not defined |
| 15 | **No health check** | No `/health` or `/ready` monitoring endpoint |

### 🔵 Quality (Best Practices)

| # | Issue | Details |
|---|-------|---------|
| 16 | **No tests** | `pytest` + `pytest-flask` installed but zero test files exist |
| 17 | **No CI/CD** | No GitHub Actions or automated testing pipeline |
| 18 | **No linting/formatter** | No flake8, black, or mypy configured |
| 19 | **No containerization** | No Dockerfile or docker-compose |
| 20 | **No environment config** | No `.env.example` file |

---

## 13. Planned Feature Implementations (Steps 5-9)

Based on the spec files in `.claude/specs/`:

| Step | Feature | Spec File | Scope |
|------|---------|-----------|-------|
| 5 | Profile wired to DB | (no spec yet) | Replace hardcoded profile data with real `get_db()` queries |
| 6 | Budget tracking | (no spec yet) | Create budgets, track spending vs. limits |
| 7 | Add expense | (no spec yet) | Implement `/expenses/add` form with validation and DB insert |
| 8 | Edit expense | (no spec yet) | Implement `/expenses/<id>/edit` form with validation and DB update |
| 9 | Delete expense | (no spec yet) | Implement `/expenses/<id>/delete` with confirmation and DB delete |

---

## 14. Design System Reference

### Color Palette

| Category | Variable | Value |
|----------|---------|-------|
| Ink | `--ink` | `#0f0f0f` |
| Accent (primary) | `--accent` | `#1a472a` |
| Accent (secondary) | `--accent-2` | `#c17f24` |
| Danger (error) | `--danger` | `#c0392b` |
| Background | `--paper` | `#f7f6f3` |

### Category Colors

| Category | Variable | Value |
|----------|---------|-------|
| Food | `--cat-food` | `#c17f24` |
| Transport | `--cat-transport` | `#5b8fd6` |
| Bills | `--cat-bills` | `#8b7fd6` |
| Health | `--cat-health` | `#4fa876` |
| Entertainment | `--cat-entertainment` | `#d6668b` |
| Shopping | `--cat-shopping` | `#b0733f` |
| Other | `--cat-other` | `#8a8a8a` |

### Typography

| Role | Font | Source |
|------|------|--------|
| Headings | DM Serif Display | Google Fonts |
| Body | DM Sans | Google Fonts |

---

## 15. Quick Start

```bash
# 1. Activate the virtual environment
source venv/bin/activate

# 2. Install dependencies (if not already installed)
pip install -r requirements.txt

# 3. Run the application
python app.py

# The app will start at http://localhost:5001
```

### Demo Credentials (seeded on first run)

| Field | Value |
|-------|-------|
| Email | demo@spendly.com |
| Password | demo123 |

---

## 16. Glossary

| Term | Meaning |
|------|---------|
| **Spendly** | The application name — a personal expense tracker |
| **Flask** | A lightweight Python web framework |
| **SQLite** | A file-based relational database (no server required) |
| **Werkzeug** | The WSGI toolkit Flask is built on; provides password hashing utilities |
| **Jinja2** | Python's template engine (server-side rendering) |
| **Session** | Flask's signed cookie-based session storage for authentication state |
| **Stub** | Placeholder code that returns static text, to be implemented later |
| **Seed** | Pre-populating the database with demo/test data on first run |
| **BAU** | "Business As Usual" — ongoing maintenance and operational work |

---

*Document generated from direct analysis of the Spendly expense-tracker codebase.*

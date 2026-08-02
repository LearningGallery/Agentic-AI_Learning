# Spendly — Personal Expense Tracker

Enterprise-grade, secure, and self-hostable expense tracking built with Flask, SQLAlchemy 2.0, and PostgreSQL.

[![Python](https://img.shields.io/badge/python-3.11-blue)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/Flask-3.1.3-blue)](https://flask.palletsprojects.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-12%20passing-brightgreen)](tests/)

---

## Hero

**Track every rupee. Own your finances.**

Spendly is a production-ready personal expense tracker that turns raw spending into clarity. Register in seconds, log expenses on the go, filter by any date range, and watch your money story unfold through live summary stats and category analytics. Built on a secure, scalable architecture — with CSRF protection, rate limiting, structured logging, and Kubernetes-ready deployment — Spendly works just as well for a solo user as for an organization that needs to own its data.

- **Simple to use** — a clean dashboard that non-technical users love.
- **Secure by default** — hashed passwords, CSRF protection, rate-limited auth, and hardened session handling.
- **Production-ready** — PostgreSQL, Docker, Kubernetes/Helm, Prometheus metrics, Sentry error tracking.

---

## Features

- **Account management** — secure registration, login, and logout with password hashing, rate-limited auth endpoints, and account lockout after repeated failures.
- **Interactive dashboard** — a profile page that summarizes your total spent, transaction count, and top category at a glance.
- **Date filtering** — zoom into any custom range with start/end date filters, a visible "Filter active" banner, automatic range correction, and one-click reset.
- **Category analytics** — a visual breakdown chart that shows how spending distributes across 14 built-in categories.
- **Expense CRUD** — add, edit, and (soft-)delete expenses with owner-only access and full input validation.
- **Recent transactions** — a sortable-at-a-glance history table of your latest activity.
- **Observability** — liveness/readiness/startup health endpoints, structured JSON logging, and Prometheus metrics.
- **Enterprise deployment** — Docker Compose, Kubernetes manifests, Helm chart, and Alembic migrations.

### Feature cards

| | | |
|---|---|---|
| **Security**<br>Hashed passwords, CSRF tokens, JWT support, rate limiting, and a strict security-header policy (CSP, HSTS, X-Frame-Options). | **Scalability**<br>Blueprint-based modular architecture, SQLAlchemy connection pooling, and Redis-backed caching and sessions. | **Observability**<br>Sentry error tracking, structured JSON logs with correlation IDs, and Prometheus metrics. |
| **Portability**<br>Runs on SQLite for local development and PostgreSQL in production — no code changes needed. | **Maintainability**<br>Type-annotated codebase, Alembic migrations, 12 passing tests, and CI-friendly linting/formatting tooling. | **Extensibility**<br>Clean service + repository layers make it easy to add budgets, receipts, recurring expenses, and more. |

---

## Quick Start

Get a local instance running in five steps:

```bash
# 1. Clone the repository
git clone https://github.com/LearningGallery/Agentic-AI_Learning.git
cd Agentic-AI_Learning/expense-tracker

# 2. Create a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Seed the database (categories + demo user + sample expenses)
export FLASK_ENV=development    # local dev uses SQLite automatically
python database/manage.py seed

# 5. Run the application
python app.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser. For a production-like local stack with PostgreSQL and Redis, see [Deployment](#deployment).

---

## Architecture Overview

Spendly follows a layered, blueprint-based monolith: a Flask application with separate blueprints for authentication, profile, and expenses, backed by a service layer over the SQLAlchemy ORM. PostgreSQL is the production database (SQLite for local development), Redis powers caching and distributed sessions, and structured logging plus Sentry provide observability.

```mermaid
graph TD
    A[Browser/Client] -->|HTTP| B[NGINX/Load Balancer]
    B -->|:5000| C[Flask Application]
    C --> D[Blueprints]
    D --> E[Auth Blueprint]
    D --> F[Profile Blueprint]
    D --> G[Expenses Blueprint]
    C --> H[Service Layer]
    H --> I[SQLAlchemy ORM]
    I --> J[(PostgreSQL/SQLite)]
    C --> K[Redis Cache]
    C --> L[Structured Logging]
    L --> M[ELK/CloudWatch]
    C --> N[Sentry Error Tracking]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full C4 architecture model and design decisions.

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| **Language** | Python 3.11 |
| **Web Framework** | Flask 3.1.3 |
| **Template Engine** | Jinja2 |
| **ORM** | SQLAlchemy 2.0.35, Flask-SQLAlchemy 3.1.1 |
| **Database** | PostgreSQL 15 (production), SQLite (development) |
| **Migrations** | Alembic 1.14 |
| **Authentication** | Flask-JWT-Extended 4.7, Werkzeug password hashing |
| **CSRF Protection** | Flask-WTF 1.2 |
| **Rate Limiting** | Flask-Limiter 3.8 |
| **Caching & Sessions** | Redis 5.2, Flask-Caching 2.3, Flask-Session 0.8 |
| **Validation & Serialization** | WTForms 3.2, Marshmallow 3.23 |
| **Frontend** | HTML5, CSS3, vanilla JavaScript (responsive) |
| **API Documentation** | Flasgger 0.9, apispec 6.7 |
| **Testing** | pytest 8.3, pytest-cov 6.0, pytest-flask, Factory Boy |
| **Code Quality** | Black, Flake8, mypy, Pylint, Bandit, pre-commit |
| **Monitoring** | Sentry SDK 2.19, Prometheus (prometheus-flask-exporter) |
| **Deployment** | Gunicorn 23, Docker, Docker Compose, Kubernetes, Helm |

---

## Project Structure

```
expense-tracker/
├── app.py                     # Application factory & entry point
├── config.py                  # Environment-aware configuration
├── extensions.py              # Flask extensions (CSRF, JWT, rate limiter)
├── exceptions.py              # Centralized error handlers
├── health.py                  # Health check & monitoring endpoints
├── logging_config.py          # Structured JSON logging setup
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variable template
│
├── blueprints/                # Modular route handlers
│   ├── auth.py                # Register, login, logout
│   ├── profile.py             # Dashboard & date-filtered analytics
│   └── expenses.py            # Expense CRUD operations
│
├── models/                    # SQLAlchemy 2.0 ORM models
│   ├── base.py                # Declarative base & audit fields
│   ├── user.py                # User account model
│   ├── category.py            # Expense categories
│   ├── expense.py             # Expense transactions
│   ├── budget.py              # Budget model
│   ├── recurring_expense.py   # Recurring expense model
│   └── receipt.py             # Receipt model
│
├── database/                  # Data-access & DB management
│   ├── connection.py          # Engine & session factory
│   ├── session.py             # Session management & transactions
│   ├── queries.py             # ORM query layer
│   ├── manage.py              # CLI (init, seed, reset, status)
│   └── init.sql               # PostgreSQL init script
│
├── migrations/                # Alembic database migrations
├── templates/                 # Jinja2 HTML templates
├── static/                    # CSS, JS, images
├── tests/                     # pytest test suite
├── docs/                      # Documentation
├── k8s/                       # Kubernetes manifests
├── helm/                      # Helm chart
├── Dockerfile                 # Container image definition
├── docker-compose.yml         # Local dev stack (Postgres + Redis + app)
├── docker-compose.prod.yml    # Production-like overlay
├── alembic.ini                # Alembic configuration
├── CHANGELOG.md               # Release history
├── CONTRIBUTING.md            # Contribution guidelines
└── DEPLOYMENT.md              # Deployment overview
```

---

## Demo Account

A pre-seeded demo account comes bundled with sample expenses so you can explore Spendly immediately:

| Field | Value |
|-------|-------|
| **Email** | `demo@spendly.com` |
| **Password** | `DemoPass123` |

You can also register your own account — it starts with a clean slate.

---

## Available API Endpoints

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/health` | Liveness probe (is the app running?) | — |
| `GET` | `/health/ready` | Readiness probe (DB/Redis connectivity) | — |
| `GET` | `/profile` | Dashboard with optional `start_date` / `end_date` filters | Session |
| `POST` | `/login` | Authenticate and start a session | — |
| `GET` / `POST` | `/register` | Show form / create a new account | — |
| `POST` | `/logout` | End the session | Session |

Additional endpoints — `/expenses/add`, `/expenses/<id>/edit`, `/expenses/<id>/delete`, `/metrics`, and the JWT `/api/*` family — are documented in [docs/API.md](docs/API.md).

---

## Development

```bash
# Run the test suite
pytest tests/ -v

# Run tests with coverage report
pytest --cov=app --cov-report=term-missing

# Format code
black .

# Lint
flake8 .

# Type checking
mypy .

# Security scan
bandit -r .

# All checks via pre-commit
pre-commit run --all-files
```

Database management is handled through a dedicated CLI:

```bash
python database/manage.py init        # Create schema
python database/manage.py seed        # Seed categories + demo user
python database/manage.py reset       # Drop, recreate, and reseed
python database/manage.py status      # Inspect DB health and table counts
python database/manage.py create_user <email> <password>
```

Full setup guidance, coding conventions, and workflow live in [docs/DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md).

---

## Deployment

### Docker quick start

The included `docker-compose.yml` spins up PostgreSQL, Redis, and the Spendly app together:

```bash
# Start the full stack (Postgres + Redis + app)
docker-compose up -d

# Stream logs
docker-compose logs -f

# Stop everything
docker-compose down
```

For a production-like local test with resource limits and no exposed database port:

```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Kubernetes reference

Production-ready Kubernetes manifests are provided under [`k8s/`](k8s/) (deployment, HPA, ingress, network policies, PostgreSQL StatefulSet, Redis), plus a [Helm chart](helm/):

```bash
# Deploy with manifests
kubectl apply -f k8s/

# Or with Helm
helm install spendly ./helm/spendly
```

See [docs/deployment/DOCKER.md](docs/deployment/DOCKER.md), [docs/deployment/KUBERNETES.md](docs/deployment/KUBERNETES.md), and [docs/deployment/PRODUCTION_CHECKLIST.md](docs/deployment/PRODUCTION_CHECKLIST.md) for detailed instructions.

---

## Configuration

Copy `.env.example` to `.env` and adjust values for your environment:

```bash
cp .env.example .env
```

| Variable | Default | Description |
|----------|---------|-------------|
| `FLASK_APP` | `app.py` | Flask entry point |
| `FLASK_ENV` | `production` | Runtime environment (`development` / `testing` / `production`) |
| `SECRET_KEY` | *(required in production)* | Application signing secret — generate with `python -c "import secrets; print(secrets.token_urlsafe(64))"` |
| `DEBUG` | `false` | Enable debug mode |
| `PORT` / `HOST` | `5000` / `0.0.0.0` | Server bind address |
| `WORKERS` | `4` | Gunicorn worker count |
| `DATABASE_URL` | `sqlite:///<project>/spendly.db` | Database connection string (PostgreSQL in production) |
| `REDIS_URL` | *(empty)* | Redis connection string (enables Redis sessions/caching) |
| `CSRF_ENABLED` | `true` | Toggle CSRF protection |
| `SESSION_COOKIE_SECURE` | `true` | Send session cookie over HTTPS only |
| `SESSION_COOKIE_HTTPONLY` | `true` | Prevent JavaScript cookie access |
| `SESSION_COOKIE_SAMESITE` | `Lax` | SameSite cookie policy |
| `PERMANENT_SESSION_LIFETIME` | `3600` | Session lifetime in seconds |
| `RATELIMIT_ENABLED` | `true` | Toggle API rate limiting |
| `RATELIMIT_STORAGE_URL` | *(defaults to REDIS_URL)* | Rate-limit counter storage |
| `JWT_SECRET_KEY` | *(falls back to SECRET_KEY)* | JWT signing secret |
| `JWT_ACCESS_TOKEN_EXPIRES` | `900` | Access token TTL (seconds) |
| `JWT_REFRESH_TOKEN_EXPIRES` | `2592000` | Refresh token TTL (seconds) |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `LOG_FILE` | `logs/app.log` | Log file path |
| `LOG_MAX_BYTES` / `LOG_BACKUP_COUNT` | `10485760` / `5` | Log rotation settings |
| `SENTRY_DSN` | *(empty)* | Sentry error-tracking DSN |
| `PROMETHEUS_ENABLED` | `true` | Expose `/metrics` |
| `MAIL_SERVER` / `MAIL_PORT` | `smtp.gmail.com` / `587` | SMTP server for emails |
| `MAIL_USERNAME` / `MAIL_PASSWORD` | *(empty)* | SMTP credentials |
| `UPLOAD_FOLDER` | `uploads` | Receipt upload directory |
| `MAX_CONTENT_LENGTH` | `5242880` | Max upload size (bytes) |
| `ALLOWED_EXTENSIONS` | `jpg,jpeg,png,pdf` | Accepted upload file types |
| `FRONTEND_URL` | `http://localhost:5000` | Public app URL |
| `API_BASE_URL` | `http://localhost:5000/api` | Public API base URL |
| `ENABLE_REGISTRATION` | `true` | Allow new sign-ups |
| `ENABLE_OAUTH` / `ENABLE_2FA` / `ENABLE_RECEIPT_UPLOAD` | `false` | Feature flags |

Optional groups (OAuth, AWS S3, Google/GitHub clients) are also defined in `.env.example` for advanced setups.

---

## Documentation

| Document | Description |
|----------|-------------|
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | Friendly, non-technical user manual |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System architecture, C4 model, and design decisions |
| [docs/API.md](docs/API.md) | Full API reference with examples |
| [docs/DATABASE.md](docs/DATABASE.md) | Database schema, ER diagram, and data model |
| [docs/SECURITY.md](docs/SECURITY.md) | Security model, threat analysis, and OWASP coverage |
| [docs/OPERATIONS.md](docs/OPERATIONS.md) | Operations runbook, monitoring, and incident response |
| [docs/DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md) | Setup, coding conventions, and workflows for contributors |
| [docs/adr/](docs/adr/) | Architecture Decision Records (ADR-001 … ADR-004) |
| [docs/deployment/](docs/deployment/) | Docker, Kubernetes, and production checklist |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Deployment configurations overview |
| [CHANGELOG.md](CHANGELOG.md) | Release history |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to contribute |

---

## Contributing

Contributions are welcome and appreciated. Please read [CONTRIBUTING.md](CONTRIBUTING.md) first — it covers the code of conduct, development workflow, code style, testing requirements, and the pull request process.

---

## License

This project is licensed under the **MIT License**. You are free to use, modify, and distribute it for learning or commercial purposes.

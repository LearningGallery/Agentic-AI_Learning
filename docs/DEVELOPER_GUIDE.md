# Spendly Developer Guide

**Version:** 1.0.0  
**Last Updated:** August 2, 2026  
**Audience:** Software Engineers, Contributors

## Table of Contents
- [Getting Started](#getting-started)
- [Development Environment Setup](#development-environment-setup)
- [Project Structure](#project-structure)
- [Code Organization](#code-organization)
- [Development Workflow](#development-workflow)
- [Testing Guidelines](#testing-guidelines)
- [Code Style & Conventions](#code-style--conventions)
- [Git Workflow](#git-workflow)
- [Pull Request Process](#pull-request-process)
- [Debugging](#debugging)
- [Common Tasks](#common-tasks)
- [Troubleshooting](#troubleshooting)

---

## Getting Started

### Prerequisites

Ensure you have the following installed:

| Tool | Version | Installation |
|------|---------|-------------|
| **Python** | 3.11+ | `brew install python@3.11` (macOS) |
| **PostgreSQL** | 14+ | `brew install postgresql@14` (macOS) |
| **Redis** | 7+ | `brew install redis` (macOS) |
| **Git** | 2.30+ | `brew install git` (macOS) |
| **Docker** | 24+ | [Docker Desktop](https://www.docker.com/products/docker-desktop/) |
| **Make** | 3.81+ | Pre-installed on macOS/Linux |

**Optional but Recommended:**
- **pyenv**: Python version management
- **direnv**: Auto-load environment variables
- **pre-commit**: Git hooks for code quality

---

## Development Environment Setup

### 1. Clone the Repository

```bash
git clone https://github.com/LearningGallery/Agentic-AI_Learning.git
cd Agentic-AI_Learning/expense-tracker
```

### 2. Set Up Python Environment

```bash
# Using pyenv (recommended)
pyenv install 3.11.9
pyenv local 3.11.9

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip
```

### 3. Install Dependencies

```bash
# Install all dependencies including dev tools
pip install -r requirements.txt

# Verify installation
python -c "import flask; print(flask.__version__)"
```

### 4. Set Up Database

**Option A: PostgreSQL (Recommended for Development)**

```bash
# Start PostgreSQL
brew services start postgresql@14

# Create database
createdb spendly_dev

# Create test database
createdb spendly_test
```

**Option B: Docker Compose (Easiest)**

```bash
# Start PostgreSQL + Redis
docker-compose up -d postgres redis

# Database will be available at localhost:5432
```

### 5. Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your settings
vim .env
```

**Minimal `.env` for development:**

```bash
# Application
FLASK_ENV=development
DEBUG=true
SECRET_KEY=dev-secret-key-change-me

# Database
DATABASE_URL=postgresql://localhost/spendly_dev

# Redis
REDIS_URL=redis://localhost:6379/0

# Disable HTTPS-only cookies in development
SESSION_COOKIE_SECURE=false
JWT_COOKIE_SECURE=false

# Disable rate limiting in development (optional)
RATELIMIT_ENABLED=false
```

### 6. Run Database Migrations

```bash
# Initialize Alembic (first time only)
flask db init  # Skip if migrations/ already exists

# Run migrations
flask db upgrade head

# Verify tables were created
psql spendly_dev -c "\dt"
```

### 7. Seed Development Data

```bash
# Run the application (auto-seeds on first run)
python app.py

# Or manually seed
python -c "from database.db import seed_db; seed_db()"
```

### 8. Verify Setup

```bash
# Start the development server
python app.py

# Should see:
# * Running on http://127.0.0.1:5001
# * Debug mode: on

# Test in another terminal
curl http://localhost:5001/
```

### 9. Install Pre-commit Hooks (Optional)

```bash
# Install pre-commit
pip install pre-commit

# Install git hooks
pre-commit install

# Run manually on all files
pre-commit run --all-files
```

---

## Project Structure

```
expense-tracker/
├── app.py                      # Application entry point, route definitions
├── config.py                   # Configuration management
├── exceptions.py               # Custom exception classes
├── health.py                   # Health check endpoints
├── logging_config.py           # Logging setup
│
├── models/                     # SQLAlchemy ORM models
│   ├── base.py                # Base model with common fields
│   ├── user.py                # User authentication & profile
│   ├── expense.py             # Expense transactions
│   ├── category.py            # Expense categories
│   ├── budget.py              # Budget tracking
│   ├── recurring_expense.py   # Recurring transactions
│   └── receipt.py             # Receipt attachments
│
├── database/                   # Data access layer
│   ├── db.py                  # Legacy SQLite helpers (being phased out)
│   ├── queries.py             # Query functions using ORM
│   ├── session.py             # Session management utilities
│   ├── connection.py          # Database connection setup
│   └── manage.py              # Database management CLI
│
├── migrations/                 # Alembic database migrations
│   ├── env.py                 # Migration environment
│   ├── script.py.mako         # Migration template
│   └── versions/              # Migration version files
│
├── templates/                  # Jinja2 HTML templates
│   ├── base.html              # Base layout with navbar, footer
│   ├── landing.html           # Homepage
│   ├── register.html          # User registration
│   ├── login.html             # User login
│   ├── profile.html           # User dashboard
│   ├── terms.html             # Terms of Service
│   └── privacy.html           # Privacy Policy
│
├── static/                     # Static assets
│   ├── css/
│   │   └── style.css          # Custom CSS styles
│   └── js/
│       └── main.js            # Client-side JavaScript
│
├── tests/                      # Test suite
│   ├── conftest.py            # Pytest fixtures and configuration
│   ├── test_auth.py           # Authentication tests
│   ├── test_expenses.py       # Expense CRUD tests
│   ├── test_queries.py        # Database query tests
│   └── test_models.py         # Model validation tests
│
├── docs/                       # Documentation
│   ├── ARCHITECTURE.md        # System architecture
│   ├── API.md                 # API reference
│   ├── DEVELOPER_GUIDE.md     # This file
│   ├── OPERATIONS.md          # Operations runbook
│   ├── SECURITY.md            # Security documentation
│   └── adr/                   # Architecture Decision Records
│
├── k8s/                        # Kubernetes manifests
├── helm/                       # Helm charts
├── .claude/                    # Claude AI assistant configs
├── logs/                       # Application logs (gitignored)
├── uploads/                    # Uploaded files (gitignored)
│
├── requirements.txt            # Python dependencies
├── .env.example               # Example environment variables
├── .gitignore                 # Git ignore rules
├── Dockerfile                 # Container image definition
├── docker-compose.yml         # Local development stack
├── alembic.ini                # Alembic configuration
├── pytest.ini                 # Pytest configuration
└── README.md                  # Project overview
```

---

## Code Organization

### Layered Architecture

```
┌─────────────────────────────────┐
│    Presentation Layer           │  ← app.py (routes), templates
├─────────────────────────────────┤
│    Business Logic Layer         │  ← database/queries.py
├─────────────────────────────────┤
│    Data Access Layer            │  ← models/*.py, SQLAlchemy
├─────────────────────────────────┤
│    Database Layer               │  ← PostgreSQL
└─────────────────────────────────┘
```

### Request Flow

```python
# 1. Route Handler (app.py)
@app.route("/profile")
def profile():
    user_id = session.get("user_id")
    
    # 2. Call business logic
    stats = get_summary_stats(user_id)
    transactions = get_recent_transactions(user_id)
    
    # 3. Render template
    return render_template("profile.html", stats=stats, transactions=transactions)

# Business Logic (database/queries.py)
def get_summary_stats(user_id: int, session: Session) -> dict:
    # 4. Use ORM models
    result = session.query(
        func.sum(Expense.amount)
    ).filter(
        Expense.user_id == user_id,
        Expense.deleted_at.is_(None)
    ).first()
    
    return {"total_spent": float(result[0] or 0)}
```

---

## Development Workflow

### 1. Start Development Services

```bash
# Start PostgreSQL and Redis
docker-compose up -d postgres redis

# Or use local services
brew services start postgresql@14
brew services start redis
```

### 2. Activate Virtual Environment

```bash
source venv/bin/activate
```

### 3. Run Development Server

```bash
# Flask development server (auto-reload enabled)
python app.py

# Or with Flask CLI
export FLASK_APP=app.py
flask run --port 5001 --debug
```

### 4. Access the Application

- **Web UI:** http://localhost:5001
- **Health Check:** http://localhost:5001/health
- **Metrics:** http://localhost:5001/metrics (if Prometheus enabled)

### 5. Watch for Changes

Flask's debug mode automatically reloads on code changes. You'll see:

```
 * Detected change in 'app.py', reloading
 * Restarting with stat
```

---

## Testing Guidelines

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_auth.py

# Run specific test
pytest tests/test_auth.py::test_login_success

# Run with verbose output
pytest -v

# Run and stop on first failure
pytest -x
```

### Test Structure

```python
# tests/test_expenses.py
import pytest
from models import Expense, User
from database.queries import create_expense

def test_create_expense(db_session, test_user):
    """Test expense creation."""
    expense = create_expense(
        user_id=test_user.id,
        category_name="Food & Dining",
        amount=125.50,
        date="2026-08-01",
        description="Test expense",
        session=db_session
    )
    
    assert expense.id is not None
    assert expense.amount == 125.50
    assert expense.user_id == test_user.id

def test_create_expense_invalid_amount(db_session, test_user):
    """Test expense creation with invalid amount."""
    with pytest.raises(ValueError, match="Amount must be greater than 0"):
        create_expense(
            user_id=test_user.id,
            category_name="Food & Dining",
            amount=-10.00,
            date="2026-08-01",
            description="Invalid",
            session=db_session
        )
```

### Test Fixtures

```python
# tests/conftest.py
import pytest
from database.connection import SessionLocal
from models import User

@pytest.fixture
def db_session():
    """Provide a database session for tests."""
    session = SessionLocal()
    try:
        yield session
        session.rollback()
    finally:
        session.close()

@pytest.fixture
def test_user(db_session):
    """Create a test user."""
    user = User(name="Test User", email="test@example.com")
    user.set_password("password123")
    db_session.add(user)
    db_session.commit()
    return user
```

### Writing Tests

**Unit Tests:** Test individual functions in isolation

```python
def test_user_initials():
    user = User(name="John Doe", email="john@example.com")
    assert user.initials == "JD"
```

**Integration Tests:** Test multiple components together

```python
def test_login_flow(client):
    response = client.post("/login", data={
        "email": "test@example.com",
        "password": "password123"
    })
    assert response.status_code == 302
    assert "/profile" in response.location
```

**Database Tests:** Test database operations

```python
def test_soft_delete(db_session, test_expense):
    test_expense.soft_delete()
    db_session.commit()
    
    assert test_expense.deleted_at is not None
    
    # Verify not returned in queries
    result = db_session.query(Expense).filter(
        Expense.id == test_expense.id,
        Expense.deleted_at.is_(None)
    ).first()
    assert result is None
```

### Coverage Goals

- **Overall:** 80% minimum
- **Models:** 90% minimum
- **Business Logic:** 85% minimum
- **Routes:** 75% minimum

---

## Code Style & Conventions

### Python Style Guide

Follow **PEP 8** with these conventions:

**Imports:**

```python
# Standard library
import os
from datetime import datetime

# Third-party
from flask import Flask, request
from sqlalchemy import func

# Local application
from models import User, Expense
from database.queries import get_user_by_id
```

**Type Hints:**

```python
def get_summary_stats(
    user_id: int,
    session: Session,
    start_date: str | None = None
) -> dict[str, Any]:
    """
    Get summary statistics for a user.
    
    Args:
        user_id: User ID
        session: Database session
        start_date: Optional start date filter
        
    Returns:
        Dictionary with total_spent, transaction_count, etc.
    """
    pass
```

**Naming Conventions:**

| Type | Convention | Example |
|------|------------|---------|
| **Variables** | snake_case | `user_id`, `start_date` |
| **Functions** | snake_case | `get_user_by_id()` |
| **Classes** | PascalCase | `UserModel`, `ExpenseService` |
| **Constants** | UPPER_SNAKE_CASE | `MAX_AMOUNT`, `DEFAULT_PAGE_SIZE` |
| **Private** | _leading_underscore | `_internal_helper()` |

**String Formatting:**

```python
# Use f-strings
message = f"User {user.name} logged in at {timestamp}"

# Not: message = "User {} logged in at {}".format(user.name, timestamp)
# Not: message = "User %s logged in at %s" % (user.name, timestamp)
```

**Error Handling:**

```python
# Specific exceptions
try:
    expense = create_expense(...)
except ValueError as e:
    return {"error": str(e)}, 400
except DatabaseError as e:
    logger.error(f"Database error: {e}")
    return {"error": "Internal error"}, 500

# Not: except Exception
```

### SQL/ORM Style

```python
# Good: Use ORM, type-safe
expenses = session.query(Expense).filter(
    Expense.user_id == user_id,
    Expense.deleted_at.is_(None),
    Expense.date >= start_date
).order_by(Expense.date.desc()).all()

# Avoid: Raw SQL (unless necessary for performance)
cursor.execute("SELECT * FROM expenses WHERE user_id = ?", (user_id,))
```

### Docstrings

Use **Google style** docstrings:

```python
def calculate_total(expenses: list[Expense]) -> Decimal:
    """
    Calculate total amount for a list of expenses.
    
    This function sums the amount field of all provided expenses
    and returns the result as a Decimal for precision.
    
    Args:
        expenses: List of Expense model instances
        
    Returns:
        Total amount as Decimal
        
    Raises:
        ValueError: If expenses list is None
        
    Example:
        >>> expenses = [Expense(amount=10.50), Expense(amount=20.00)]
        >>> calculate_total(expenses)
        Decimal('30.50')
    """
    if expenses is None:
        raise ValueError("Expenses list cannot be None")
    
    return sum((e.amount for e in expenses), Decimal("0"))
```

### Code Formatting

Use **Black** for auto-formatting:

```bash
# Format all Python files
black .

# Check without modifying
black --check .

# Format specific file
black app.py
```

Configuration in `pyproject.toml`:

```toml
[tool.black]
line-length = 100
target-version = ['py311']
include = '\.pyi?$'
```

### Linting

Use **flake8** and **pylint**:

```bash
# Run flake8
flake8 . --max-line-length=100

# Run pylint
pylint app.py models/ database/

# Run mypy for type checking
mypy . --ignore-missing-imports
```

---

## Git Workflow

### Branching Strategy

```
main
 ├── feature/user-authentication
 ├── feature/expense-crud
 ├── bugfix/login-validation
 └── hotfix/security-patch
```

**Branch Types:**
- `main`: Production-ready code
- `feature/*`: New features
- `bugfix/*`: Bug fixes
- `hotfix/*`: Urgent production fixes
- `refactor/*`: Code refactoring
- `docs/*`: Documentation updates

### Branch Naming

```bash
# Format: type/short-description
feature/date-filter-for-profile-page
bugfix/fix-amount-validation
hotfix/csrf-token-expiry
```

### Creating a Feature Branch

```bash
# Update main
git checkout main
git pull origin main

# Create feature branch
git checkout -b feature/expense-filtering

# Push to remote
git push -u origin feature/expense-filtering
```

### Commit Messages

Follow **Conventional Commits** format:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Build process, dependencies

**Examples:**

```bash
# Feature commit
git commit -m "feat(expenses): add date filtering to dashboard

Implement start_date and end_date query parameters for filtering
expenses on the profile page. Includes validation for YYYY-MM-DD format."

# Bug fix
git commit -m "fix(auth): prevent account lockout bypass

Add check for locked_until timestamp before allowing login.
Previously, expired locks were not being cleared."

# Breaking change
git commit -m "feat(api): migrate to JWT authentication

BREAKING CHANGE: Session-based auth deprecated. All API clients
must migrate to JWT tokens. See migration guide in docs/."
```

### Commit Best Practices

1. **Make atomic commits:** One logical change per commit
2. **Write descriptive messages:** Explain "why", not just "what"
3. **Reference issues:** Include `Closes #123` in footer
4. **Keep commits small:** Easier to review and revert
5. **Commit often:** Don't wait until end of day

---

## Pull Request Process

### 1. Create Pull Request

```bash
# Push your branch
git push origin feature/expense-filtering

# Create PR via GitHub CLI
gh pr create --title "Add expense filtering to dashboard" \
  --body "Implements #123"

# Or use GitHub web interface
```

### 2. PR Template

```markdown
## Description
Brief description of what this PR does.

## Changes
- Add date filtering to profile page
- Update queries.py to accept date parameters
- Add tests for date validation

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Manual testing completed

## Screenshots
(If UI changes)

## Related Issues
Closes #123
```

### 3. PR Checklist

Before submitting:

- [ ] Code follows style guide
- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] No merge conflicts
- [ ] All tests pass
- [ ] Code reviewed by yourself first
- [ ] Descriptive commit messages
- [ ] PR description filled out

### 4. Code Review

**As Author:**
- Respond to all comments
- Make requested changes
- Mark conversations as resolved
- Request re-review when ready

**As Reviewer:**
- Review within 24 hours
- Be constructive and specific
- Approve if LGTM
- Request changes if issues found

### 5. Merge

Once approved:

```bash
# Squash and merge (preferred for features)
gh pr merge --squash

# Or merge via GitHub UI
```

---

## Debugging

### Enable Debug Mode

```python
# In .env
DEBUG=true
FLASK_ENV=development
```

### Python Debugger

```python
# Add breakpoint in code
import pdb; pdb.set_trace()

# Or use built-in breakpoint (Python 3.7+)
breakpoint()

# Debug commands:
# n - next line
# s - step into function
# c - continue execution
# p variable_name - print variable
# l - list code around current line
# q - quit debugger
```

### Logging

```python
import logging
logger = logging.getLogger(__name__)

# Log levels
logger.debug("Debug message")
logger.info("Info message")
logger.warning("Warning message")
logger.error("Error message")
logger.exception("Exception with traceback")
```

### Database Debugging

```python
# Enable SQL query logging
# In .env
SQLALCHEMY_ECHO=true

# Or in code
from sqlalchemy import create_engine
engine = create_engine(DATABASE_URL, echo=True)
```

### Flask Shell

```bash
# Interactive Python shell with app context
flask shell

# Test queries
>>> from database.queries import get_user_by_id
>>> user = get_user_by_id(1)
>>> print(user)
```

---

## Common Tasks

### Create Database Migration

```bash
# Auto-generate migration from model changes
flask db migrate -m "Add payment_method to expenses"

# Review generated migration in migrations/versions/
# Edit if necessary

# Apply migration
flask db upgrade

# Rollback if needed
flask db downgrade
```

### Add New Model

```python
# 1. Create model in models/
# models/budget.py
from .base import BaseModel

class Budget(BaseModel):
    __tablename__ = "budgets"
    
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))

# 2. Import in models/__init__.py
from .budget import Budget

# 3. Generate migration
flask db migrate -m "Add budget model"
flask db upgrade
```

### Seed Data

```python
# Create seed script
# database/seeds.py
def seed_categories(session):
    categories = [
        Category(name="Food & Dining", icon="🍽️", color="#FF6B6B"),
        Category(name="Transportation", icon="🚗", color="#4ECDC4"),
    ]
    session.add_all(categories)
    session.commit()

# Run from Flask shell
flask shell
>>> from database.seeds import seed_categories
>>> from database.session import SessionLocal
>>> seed_categories(SessionLocal())
```

### Run SQL Directly

```bash
# Connect to database
psql spendly_dev

# Run queries
SELECT * FROM users LIMIT 10;
\dt  # List tables
\d users  # Describe table
\q  # Quit
```

---

## Troubleshooting

### Virtual Environment Issues

```bash
# Deactivate and recreate
deactivate
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Database Connection Errors

```bash
# Check PostgreSQL is running
pg_isready

# Check connection string
echo $DATABASE_URL

# Test connection
psql $DATABASE_URL
```

### Migration Errors

```bash
# Check migration status
flask db current

# View migration history
flask db history

# Force version (use carefully)
flask db stamp head
```

### Port Already in Use

```bash
# Find process using port 5001
lsof -ti:5001

# Kill process
kill -9 $(lsof -ti:5001)
```

### ImportError

```bash
# Check module installed
pip list | grep flask

# Reinstall package
pip uninstall flask
pip install flask==3.1.3

# Check Python path
python -c "import sys; print(sys.path)"
```

### Tests Failing

```bash
# Run single test with verbose output
pytest tests/test_auth.py::test_login -vv

# Clear pytest cache
pytest --cache-clear

# Check test database
psql spendly_test -c "\dt"
```

---

## Additional Resources

- **Flask Documentation:** https://flask.palletsprojects.com/
- **SQLAlchemy Documentation:** https://docs.sqlalchemy.org/
- **Alembic Documentation:** https://alembic.sqlalchemy.org/
- **Pytest Documentation:** https://docs.pytest.org/
- **PEP 8 Style Guide:** https://peps.python.org/pep-0008/

---

**Maintained by:** Spendly Engineering Team  
**Questions?** Open an issue or ask in #engineering Slack channel

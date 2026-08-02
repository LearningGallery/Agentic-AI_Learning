# Contributing to Spendly

Thank you for your interest in contributing to Spendly! This guide will help you get started with contributing to our expense tracking application.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Workflow](#development-workflow)
- [Code Style](#code-style)
- [Commit Messages](#commit-messages)
- [Testing Requirements](#testing-requirements)
- [Pull Request Process](#pull-request-process)
- [Documentation Standards](#documentation-standards)
- [Community](#community)

---

## Code of Conduct

We are committed to providing a welcoming and inclusive environment for all contributors. By participating in this project, you agree to abide by our Code of Conduct:

### Our Standards

**Positive behaviors include:**
- Using welcoming and inclusive language
- Being respectful of differing viewpoints and experiences
- Gracefully accepting constructive criticism
- Focusing on what is best for the community
- Showing empathy towards other community members

**Unacceptable behaviors include:**
- Harassment, trolling, or insulting comments
- Personal or political attacks
- Public or private harassment
- Publishing others' private information without permission
- Other conduct which could reasonably be considered inappropriate in a professional setting

**Enforcement:**
Instances of unacceptable behavior may be reported to the project team at conduct@spendly.com. All complaints will be reviewed and investigated promptly and fairly.

---

## Getting Started

### Prerequisites

Before you begin, ensure you have:

- Python 3.11+
- PostgreSQL 14+
- Redis 7+
- Git
- Docker (recommended for local development)

See [DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md) for detailed setup instructions.

### Fork and Clone

1. **Fork the repository** on GitHub
2. **Clone your fork:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/expense-tracker.git
   cd expense-tracker
   ```
3. **Add upstream remote:**
   ```bash
   git remote add upstream https://github.com/LearningGallery/Agentic-AI_Learning.git
   ```

### Set Up Development Environment

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Start database and Redis (Docker)
docker-compose up -d postgres redis

# Run migrations
flask db upgrade

# Start development server
python app.py
```

Verify setup by visiting http://localhost:5001

---

## Development Workflow

### 1. Create a Feature Branch

```bash
# Update your main branch
git checkout main
git pull upstream main

# Create a feature branch
git checkout -b feature/your-feature-name
```

**Branch naming convention:**
- `feature/` - New features
- `bugfix/` - Bug fixes
- `hotfix/` - Urgent production fixes
- `refactor/` - Code refactoring
- `docs/` - Documentation updates
- `test/` - Test additions or updates

### 2. Make Your Changes

- Write clean, readable code following our [style guide](#code-style)
- Add tests for new functionality
- Update documentation as needed
- Commit frequently with descriptive messages

### 3. Keep Your Branch Updated

```bash
# Fetch latest changes from upstream
git fetch upstream

# Rebase your branch
git rebase upstream/main
```

### 4. Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_expenses.py

# Run linting
flake8 .
black --check .
mypy .
```

All tests must pass before submitting a pull request.

### 5. Push Your Changes

```bash
git push origin feature/your-feature-name
```

### 6. Create a Pull Request

Create a pull request from your fork to the main repository. See [Pull Request Process](#pull-request-process) below.

---

## Code Style

We follow PEP 8 style guide for Python code with some project-specific conventions.

### Python Style

**Formatting:**
- Use **Black** for automatic code formatting (line length: 100)
- Use **isort** for import sorting
- Use **flake8** for linting

```bash
# Format code
black .

# Sort imports
isort .

# Check linting
flake8 . --max-line-length=100
```

**Type Hints:**
- Use type hints for all function signatures
- Use Python 3.10+ syntax (`str | None` instead of `Optional[str]`)

```python
def get_expenses(
    user_id: int,
    start_date: str | None = None,
    limit: int = 20
) -> list[dict]:
    """Get expenses for a user."""
    pass
```

**Docstrings:**
- Use Google-style docstrings
- Document all public functions, classes, and modules

```python
def create_expense(user_id: int, amount: float, date: str) -> Expense:
    """
    Create a new expense entry.
    
    Args:
        user_id: ID of the user creating the expense
        amount: Expense amount (must be positive)
        date: Expense date in YYYY-MM-DD format
        
    Returns:
        Created Expense object
        
    Raises:
        ValueError: If amount is negative or date is invalid
        
    Example:
        >>> expense = create_expense(123, 50.00, "2026-08-01")
        >>> expense.amount
        50.00
    """
    pass
```

**Naming Conventions:**

| Type | Convention | Example |
|------|------------|---------|
| Variables | snake_case | `user_id`, `total_amount` |
| Functions | snake_case | `get_user_by_id()` |
| Classes | PascalCase | `ExpenseModel`, `UserService` |
| Constants | UPPER_SNAKE_CASE | `MAX_UPLOAD_SIZE`, `API_VERSION` |
| Private | _leading_underscore | `_internal_helper()` |

**Imports:**

```python
# Standard library imports
import os
from datetime import datetime
from typing import Any

# Third-party imports
from flask import Flask, request
from sqlalchemy import func

# Local application imports
from models import User, Expense
from database.queries import get_user_by_id
```

### SQL/ORM Style

**Prefer ORM over raw SQL:**

```python
# Good: SQLAlchemy ORM
expenses = session.query(Expense).filter(
    Expense.user_id == user_id,
    Expense.deleted_at.is_(None)
).order_by(Expense.date.desc()).all()

# Avoid: Raw SQL (unless necessary for performance)
cursor.execute("SELECT * FROM expenses WHERE user_id = ?", (user_id,))
```

**Format complex queries for readability:**

```python
result = session.query(
    Category.name,
    func.sum(Expense.amount).label("total"),
    func.count(Expense.id).label("count")
).join(
    Expense, Expense.category_id == Category.id
).filter(
    Expense.user_id == user_id,
    Expense.deleted_at.is_(None)
).group_by(
    Category.name
).order_by(
    func.sum(Expense.amount).desc()
).all()
```

---

## Commit Messages

We follow **Conventional Commits** specification for clear, semantic commit messages.

### Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

| Type | Description | Example |
|------|-------------|---------|
| `feat` | New feature | `feat(expenses): add date filtering to dashboard` |
| `fix` | Bug fix | `fix(auth): prevent account lockout bypass` |
| `docs` | Documentation changes | `docs(api): update authentication examples` |
| `style` | Code style changes (formatting) | `style: format with black` |
| `refactor` | Code refactoring | `refactor(queries): extract helper functions` |
| `test` | Add or update tests | `test(expenses): add validation tests` |
| `chore` | Build, dependencies, tooling | `chore: update Flask to 3.1.3` |
| `perf` | Performance improvement | `perf(queries): add index on user_id` |

### Guidelines

**Subject Line:**
- Use imperative mood ("add" not "added" or "adds")
- Don't capitalize first letter
- No period at the end
- Limit to 50 characters

**Body (optional):**
- Explain what and why (not how)
- Wrap at 72 characters
- Leave blank line after subject

**Footer (optional):**
- Reference issues: `Closes #123`, `Fixes #456`
- Breaking changes: `BREAKING CHANGE: description`

### Examples

**Simple commit:**
```
feat(auth): add two-factor authentication

Add TOTP-based two-factor authentication using pyotp library.
Users can enable 2FA in account settings.

Closes #234
```

**Bug fix:**
```
fix(expenses): validate date format before database query

Previously, invalid date formats would cause database errors.
Now validates YYYY-MM-DD format using regex before executing query.

Fixes #345
```

**Breaking change:**
```
feat(api): migrate to JWT authentication

Replace session-based authentication with JWT tokens for API endpoints.
Sessions are still supported for web UI.

BREAKING CHANGE: API clients must migrate from cookie-based auth to
JWT tokens. See migration guide in docs/API.md.

Closes #456
```

---

## Testing Requirements

All code contributions must include appropriate tests.

### Test Types

**1. Unit Tests** (test individual functions)
```python
def test_expense_validation():
    """Test expense amount validation."""
    with pytest.raises(ValueError, match="Amount must be greater than 0"):
        Expense(user_id=1, amount=-10, date="2026-08-01")
```

**2. Integration Tests** (test multiple components)
```python
def test_create_expense_flow(client, test_user):
    """Test complete expense creation flow."""
    response = client.post('/expenses', json={
        'amount': 100.00,
        'date': '2026-08-01',
        'category': 'Food'
    })
    assert response.status_code == 201
    
    # Verify in database
    expense = Expense.query.filter_by(user_id=test_user.id).first()
    assert expense.amount == 100.00
```

**3. Security Tests** (test security controls)
```python
def test_authorization_check(client, other_user_expense):
    """Test users cannot access other users' expenses."""
    response = client.get(f'/expenses/{other_user_expense.id}')
    assert response.status_code == 403
```

### Coverage Requirements

| Code Type | Minimum Coverage |
|-----------|------------------|
| Models | 90% |
| Business Logic (queries) | 85% |
| API Routes | 75% |
| Overall | 80% |

**Check coverage:**
```bash
pytest --cov=. --cov-report=html
open htmlcov/index.html  # View coverage report
```

### Test Guidelines

- Test file names: `test_<module>.py`
- Test function names: `test_<functionality>`
- Use descriptive test names: `test_login_with_invalid_password_returns_401`
- Use fixtures for common setup (see `tests/conftest.py`)
- Mock external dependencies (email, S3, etc.)
- Test both success and failure cases
- Test edge cases and boundary conditions

---

## Pull Request Process

### Before Submitting

**Checklist:**
- [ ] All tests pass (`pytest`)
- [ ] Code is formatted (`black .`)
- [ ] Linting passes (`flake8 .`)
- [ ] Type checking passes (`mypy .`)
- [ ] Documentation updated (if applicable)
- [ ] CHANGELOG.md updated (for notable changes)
- [ ] Commit messages follow convention
- [ ] Branch is up-to-date with main
- [ ] No merge conflicts

### PR Title

Use the same format as commit messages:

```
feat(expenses): add CSV export functionality
fix(auth): resolve session timeout issue
docs: update API authentication guide
```

### PR Description

Use the pull request template:

```markdown
## Description
Brief description of what this PR does.

## Type of Change
- [ ] Bug fix (non-breaking change fixing an issue)
- [ ] New feature (non-breaking change adding functionality)
- [ ] Breaking change (fix or feature causing existing functionality to change)
- [ ] Documentation update
- [ ] Refactoring (no functional changes)

## Changes
- Add CSV export endpoint at `/expenses/export`
- Update profile page with export button
- Add tests for CSV generation

## Testing
- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] Manual testing completed
- [ ] All tests pass

## Screenshots (if applicable)
(Add screenshots for UI changes)

## Related Issues
Closes #123
```

### Review Process

1. **Automated Checks:** CI pipeline runs tests, linting, security scans
2. **Code Review:** At least one team member reviews the code
3. **Changes Requested:** Address reviewer feedback, push updates
4. **Approval:** Once approved, PR is ready to merge
5. **Merge:** Squash and merge (default) or merge commit for large features

**Review Expectations:**
- Reviews typically completed within 24-48 hours
- Be respectful and constructive in feedback
- Focus on code quality, not personal style preferences
- Ask clarifying questions if intent is unclear

### After Merge

- Delete your feature branch
- Update your local main branch
- Close related issues (if not auto-closed)

---

## Documentation Standards

### When to Update Documentation

Update documentation when:
- Adding new features
- Changing API endpoints
- Modifying configuration options
- Fixing bugs that affect documented behavior
- Improving code architecture

### Documentation Locations

| Type | Location | Format |
|------|----------|--------|
| Architecture | `docs/ARCHITECTURE.md` | Markdown + Mermaid diagrams |
| API Reference | `docs/API.md` | Markdown with code examples |
| Developer Guide | `docs/DEVELOPER_GUIDE.md` | Step-by-step instructions |
| Operations | `docs/OPERATIONS.md` | Runbook procedures |
| Security | `docs/SECURITY.md` | Security controls and policies |
| Code Comments | Inline in `.py` files | Docstrings (Google style) |

### Documentation Style

- Use clear, concise language
- Provide code examples for complex concepts
- Include both "what" and "why"
- Keep documentation in sync with code
- Use diagrams for complex flows (Mermaid)
- Version documentation (date at top of file)

**Example:**
```markdown
## Authentication

Spendly supports two authentication methods:

1. **Session-based** (for web browsers)
2. **JWT-based** (for API clients)

### Session Authentication

Session authentication uses HTTPOnly cookies to store session IDs.
This is the recommended method for web applications as it provides
protection against XSS attacks.

**Example:**
\`\`\`bash
curl -X POST http://localhost:5000/login \
  -d "email=user@example.com&password=password123" \
  -c cookies.txt
\`\`\`
```

---

## Community

### Communication Channels

- **GitHub Issues:** Bug reports, feature requests
- **GitHub Discussions:** Questions, ideas, general discussion
- **Email:** security@spendly.com (for security issues)

### Getting Help

**Before asking for help:**
1. Check existing documentation
2. Search existing issues
3. Try to reproduce the issue with minimal code

**When asking for help, include:**
- Clear description of the problem
- Steps to reproduce
- Expected vs. actual behavior
- Environment details (OS, Python version, etc.)
- Relevant code snippets or error messages

### Recognition

Contributors are recognized in:
- Pull request acknowledgments
- Release notes (CHANGELOG.md)
- Contributors list (automatically generated by GitHub)

---

## Additional Resources

- [Developer Guide](docs/DEVELOPER_GUIDE.md) - Detailed development setup
- [Architecture Documentation](docs/ARCHITECTURE.md) - System design
- [API Documentation](docs/API.md) - API reference
- [Security Policy](docs/SECURITY.md) - Security best practices

---

## License

By contributing to Spendly, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to Spendly! Your efforts help make expense tracking better for everyone.

**Questions?** Open an issue or reach out to the maintainers.

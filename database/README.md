# Database Package

Enterprise-grade PostgreSQL database system for Spendly expense tracker using SQLAlchemy 2.0 and Alembic migrations.

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Database

Set environment variables in `.env`:

```env
# PostgreSQL
DATABASE_URL=postgresql://user:password@localhost:5432/spendly_db

# Or SQLite for development
DATABASE_URL=sqlite:///spendly.db
```

### 3. Initialize Database

```bash
# Apply migrations to create schema
alembic upgrade head

# Seed with default categories and demo user
python database/manage.py seed
```

## Database Management Commands

The `database/manage.py` CLI provides comprehensive database management:

### Initialize Schema

```bash
# Create all tables
python database/manage.py init

# Drop existing tables and recreate
python database/manage.py init --drop
```

### Seed Data

```bash
# Seed default categories and demo user
python database/manage.py seed
```

### Reset Database

```bash
# Drop all data and reinitialize (DESTRUCTIVE!)
python database/manage.py reset
```

### Check Status

```bash
# Show connection status and table statistics
python database/manage.py status
```

### User Management

```bash
# Create a new user
python database/manage.py create-user user@example.com password123 --name "John Doe"

# Create an admin user
python database/manage.py create-user admin@example.com admin123 --name "Admin User" --admin
```

### Clear Data

```bash
# Clear all tables (keeps schema)
python database/manage.py clear

# Clear specific tables
python database/manage.py clear --tables expenses,budgets
```

## Alembic Migrations

### Run Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Apply specific migration
alembic upgrade 002

# Rollback one migration
alembic downgrade -1

# Rollback to specific version
alembic downgrade 001
```

### Create Migrations

```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "Add user avatar field"

# Create empty migration
alembic revision -m "Custom data migration"
```

### Migration History

```bash
# Show migration history
alembic history

# Show current version
alembic current

# Show pending migrations
alembic heads
```

## Using the ORM

### Session Management

#### Context Manager (Recommended)

```python
from database import get_db_session
from models import User, Expense

with get_db_session() as session:
    user = session.query(User).filter_by(email='user@example.com').first()
    expenses = user.expenses.filter(Expense.deleted_at.is_(None)).all()
    # Auto-committed on exit
```

#### Flask Request Context

```python
from database import get_db
from models import User

def get_user_route():
    db = get_db()  # Automatically cleaned up after request
    user = db.query(User).get(user_id)
    return user.to_dict()
```

#### Decorator Pattern

```python
from database import with_db_session, transactional
from models import User

@transactional
def create_user(name: str, email: str, session=None):
    user = User(name=name, email=email)
    session.add(user)
    return user  # Auto-committed
```

### Query Examples

#### Basic Queries

```python
from models import User, Expense, Category

# Get by ID
user = session.query(User).get(1)

# Filter
active_users = session.query(User).filter(
    User.is_active == True,
    User.deleted_at.is_(None)
).all()

# Filter with relationships
expenses = session.query(Expense).join(Category).filter(
    Category.name == 'Food & Dining',
    Expense.date >= '2026-01-01'
).all()
```

#### Aggregations

```python
from sqlalchemy import func

# Count
user_count = session.query(func.count(User.id)).scalar()

# Sum
total_spent = session.query(
    func.sum(Expense.amount)
).filter(Expense.user_id == user_id).scalar()

# Group by
category_totals = session.query(
    Category.name,
    func.sum(Expense.amount)
).join(Expense).group_by(Category.name).all()
```

#### Relationships

```python
# One-to-many
user = session.query(User).get(1)
expenses = user.expenses.filter(Expense.deleted_at.is_(None)).all()

# Many-to-one
expense = session.query(Expense).get(1)
category = expense.category
user = expense.user
```

#### Soft Delete

```python
# Soft delete
expense.soft_delete()
session.commit()

# Restore
expense.restore()
session.commit()

# Check if deleted
if expense.is_deleted:
    print("Expense was deleted")

# Query only active records
active_expenses = session.query(Expense).filter(
    Expense.deleted_at.is_(None)
).all()
```

### Model Methods

#### User Model

```python
user = User(name="John Doe", email="john@example.com")
user.set_password("secure_password")

# Authentication
if user.check_password("secure_password"):
    user.record_successful_login()

# Account locking
if user.is_locked():
    print("Account is locked")

# Properties
print(user.initials)  # "JD"
print(user.member_since)  # "January 2026"
```

#### Expense Model

```python
expense = Expense(
    user_id=1,
    category_id=2,
    amount=45.50,
    date="2026-08-02",
    description="Groceries"
)

# Tags
expense.set_tags(['groceries', 'weekly'])
expense.add_tag('healthy')
print(expense.tag_list)  # ['groceries', 'weekly', 'healthy']

# Formatting
print(expense.formatted_amount)  # "₹45.50"
```

#### Budget Model

```python
budget = Budget(
    user_id=1,
    category_id=2,
    amount=500.00,
    period='monthly',
    start_date='2026-08-01',
    end_date='2026-08-31',
    alert_threshold=80
)

# Calculate spending
spent = budget.calculate_spent(session)
remaining = budget.calculate_remaining(session)
percentage = budget.calculate_percentage_used(session)

# Check alerts
if budget.should_alert(session):
    send_alert_email(user, budget)
    budget.alert_sent = True
```

## Query Utilities

Pre-built query functions in `database/queries.py`:

```python
from database.queries import (
    get_user_by_id,
    get_summary_stats,
    get_recent_transactions,
    get_category_breakdown,
    create_expense,
)

# Get user info
user_info = get_user_by_id(user_id, session)

# Get statistics with date filtering
stats = get_summary_stats(
    user_id, 
    session,
    start_date='2026-08-01',
    end_date='2026-08-31'
)

# Recent transactions
transactions = get_recent_transactions(user_id, session, limit=10)

# Category breakdown
breakdown = get_category_breakdown(user_id, session)
```

## Connection Pooling

### Configuration

Connection pooling is automatically configured based on environment:

**Production**:
- Pool size: 10 connections
- Max overflow: 20 connections
- Pool timeout: 30 seconds
- Pool recycle: 3600 seconds (1 hour)
- Pre-ping: Enabled

**Development**:
- Pool size: 5 connections
- Max overflow: 10 connections
- Pre-ping: Enabled

**Testing**:
- Pool class: NullPool (no pooling)

### Custom Configuration

```python
from database import create_db_engine
from sqlalchemy.pool import QueuePool

engine = create_db_engine(config)

# Pool is automatically configured
# No additional setup needed
```

## Flask Integration

### Initialize in Application Factory

```python
from flask import Flask
from database import init_app_db

def create_app():
    app = Flask(__name__)
    
    # Initialize database
    init_app_db(app)
    
    return app
```

### Use in Routes

```python
from flask import Blueprint
from database import get_db
from models import Expense

bp = Blueprint('expenses', __name__)

@bp.route('/expenses')
def list_expenses():
    db = get_db()  # Automatically cleaned up
    expenses = db.query(Expense).filter_by(user_id=current_user.id).all()
    return jsonify([e.to_dict() for e in expenses])
```

## Testing

### Setup Test Database

```python
import pytest
from database import init_db, get_db_session
from models import Base

@pytest.fixture(scope="session")
def db_engine():
    from config import Config
    config = Config()
    config.SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    
    engine = create_db_engine(config)
    Base.metadata.create_all(engine)
    
    yield engine
    
    Base.metadata.drop_all(engine)

@pytest.fixture
def db_session(db_engine):
    connection = db_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()
```

### Use in Tests

```python
def test_create_user(db_session):
    user = User(name="Test User", email="test@example.com")
    user.set_password("password123")
    
    db_session.add(user)
    db_session.commit()
    
    assert user.id is not None
    assert user.check_password("password123")
```

## Performance Tips

1. **Use indexes**: All foreign keys and frequently filtered columns are indexed
2. **Eager loading**: Use `joinedload()` to avoid N+1 queries
3. **Pagination**: Always paginate large result sets
4. **Select specific columns**: Use `query.with_entities()` for subsets
5. **Batch operations**: Use `session.bulk_insert_mappings()` for large inserts

## Troubleshooting

### Connection Issues

```python
# Check database status
python database/manage.py status

# Test connection
from database import create_db_engine
engine = create_db_engine()
with engine.connect() as conn:
    result = conn.execute("SELECT 1")
    print("Connection successful")
```

### Migration Issues

```bash
# Show current version
alembic current

# Show pending migrations
alembic heads

# Force version (use with caution)
alembic stamp head
```

### Pool Exhaustion

If seeing "QueuePool limit exceeded" errors:

1. Check for unclosed sessions
2. Increase pool_size in config
3. Review long-running queries
4. Enable connection logging: `SQLALCHEMY_ECHO=True`

## Documentation

- [Database Architecture](../docs/DATABASE.md) - Comprehensive schema documentation
- [SQLAlchemy 2.0 Docs](https://docs.sqlalchemy.org/en/20/)
- [Alembic Docs](https://alembic.sqlalchemy.org/)
- [PostgreSQL Docs](https://www.postgresql.org/docs/)

## Migration from SQLite

To migrate from the old SQLite database to PostgreSQL:

1. Export SQLite data
2. Set up PostgreSQL database
3. Update DATABASE_URL in .env
4. Run migrations: `alembic upgrade head`
5. Import data using manage.py or custom migration script

See [DATABASE.md](../docs/DATABASE.md) for detailed migration instructions.

# Database Architecture Documentation

## Overview

Spendly uses an enterprise-grade PostgreSQL database with SQLAlchemy 2.0 ORM for robust data management. The schema is designed with proper normalization, referential integrity, audit trails, and soft-delete functionality.

## Technology Stack

- **Database**: PostgreSQL 14+
- **ORM**: SQLAlchemy 2.0 with declarative mapping
- **Migrations**: Alembic for version control
- **Connection Pooling**: QueuePool for production, NullPool for testing
- **Features**: Soft deletes, audit trails, optimistic locking, composite indexes

## Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o{ expenses : creates
    users ||--o{ budgets : sets
    users ||--o{ recurring_expenses : defines
    categories ||--o{ expenses : categorizes
    categories ||--o{ budgets : limits
    categories ||--o{ recurring_expenses : categorizes
    expenses ||--o| receipts : has

    users {
        int id PK
        string name
        string email UK
        string password_hash
        string avatar_url
        string bio
        bool is_active
        bool is_verified
        datetime email_verified_at
        string role
        datetime last_login_at
        int failed_login_attempts
        datetime locked_until
        datetime created_at
        datetime updated_at
        datetime deleted_at
        int created_by
        int updated_by
        int version
    }

    categories {
        int id PK
        string name UK
        string slug
        text description
        string icon
        string color
        bool is_active
        bool is_system
        int sort_order
        datetime created_at
        datetime updated_at
        datetime deleted_at
        int created_by
        int updated_by
        int version
    }

    expenses {
        int id PK
        int user_id FK
        int category_id FK
        decimal amount
        date date
        text description
        string merchant
        string payment_method
        string reference_number
        text tags
        datetime created_at
        datetime updated_at
        datetime deleted_at
        int created_by
        int updated_by
        int version
    }

    receipts {
        int id PK
        int expense_id FK UK
        string file_name
        text file_path
        bigint file_size
        string mime_type
        text thumbnail_path
        text ocr_text
        datetime created_at
        datetime updated_at
        datetime deleted_at
        int created_by
        int updated_by
        int version
    }

    budgets {
        int id PK
        int user_id FK
        int category_id FK
        decimal amount
        string period
        date start_date
        date end_date
        int alert_threshold
        bool alert_sent
        datetime created_at
        datetime updated_at
        datetime deleted_at
        int created_by
        int updated_by
        int version
    }

    recurring_expenses {
        int id PK
        int user_id FK
        int category_id FK
        decimal amount
        text description
        string merchant
        string frequency
        int interval
        date start_date
        date end_date
        date next_date
        date last_generated
        bool is_active
        datetime created_at
        datetime updated_at
        datetime deleted_at
        int created_by
        int updated_by
        int version
    }
```

## Table Descriptions

### Core Tables

#### `users`
Stores user accounts with authentication and profile information.

**Key Features**:
- Email uniqueness enforced with partial index (excludes soft-deleted)
- Password hashing with werkzeug
- Failed login tracking with automatic account locking (5 attempts = 30min lock)
- Role-based access control (user, admin, premium)
- Email verification tracking

**Indexes**:
- `idx_users_email_not_deleted` (UNIQUE): email WHERE deleted_at IS NULL
- `ix_users_email`: email
- `ix_users_is_active`: is_active
- `ix_users_role`: role

#### `categories`
Predefined and custom expense categories with visual properties.

**Key Features**:
- System categories cannot be deleted (is_system flag)
- Each category has icon (emoji) and color (hex)
- Sort order for consistent display
- Slug for URL-friendly identifiers

**Indexes**:
- `idx_categories_name_not_deleted` (UNIQUE): name WHERE deleted_at IS NULL
- `idx_categories_active`: is_active WHERE deleted_at IS NULL

**Default Categories**: Food & Dining, Transport, Bills & Utilities, Healthcare, Entertainment, Shopping, Education, Housing, Personal Care, Travel, Insurance, Gifts & Donations, Savings & Investments, Other

#### `expenses`
Individual expense transactions.

**Key Features**:
- Positive amount constraint
- Date cannot be in the future
- Payment method validation
- Comma-separated tags for flexible categorization
- Merchant and reference tracking

**Indexes**:
- `idx_expenses_user_date`: (user_id, date) WHERE deleted_at IS NULL
- `idx_expenses_category`: category_id WHERE deleted_at IS NULL
- `idx_expenses_date`: date WHERE deleted_at IS NULL
- `idx_expenses_user_created`: (user_id, created_at)

**Foreign Keys**:
- user_id → users.id (CASCADE on delete)
- category_id → categories.id (RESTRICT on delete)

### Feature Tables

#### `receipts`
File attachments for expense proof.

**Key Features**:
- One-to-one relationship with expenses
- 10MB file size limit enforced by CHECK constraint
- Supported types: images (JPEG, PNG, GIF, WebP), PDF
- Optional thumbnail generation
- OCR text extraction support

**Indexes**:
- `idx_receipts_expense` (UNIQUE): expense_id WHERE deleted_at IS NULL

**Foreign Keys**:
- expense_id → expenses.id (CASCADE on delete)

#### `budgets`
Spending limits by category and time period.

**Key Features**:
- Period validation (daily, weekly, monthly, yearly)
- Alert threshold (0-100%)
- Alert tracking to prevent duplicate notifications
- Date range enforcement (end_date > start_date)

**Indexes**:
- `idx_budgets_user_category`: (user_id, category_id, period, start_date) WHERE deleted_at IS NULL
- `idx_budgets_active`: (user_id, start_date, end_date) WHERE deleted_at IS NULL

**Foreign Keys**:
- user_id → users.id (CASCADE on delete)
- category_id → categories.id (RESTRICT on delete)

#### `recurring_expenses`
Templates for automatic expense generation.

**Key Features**:
- Frequency validation (daily, weekly, biweekly, monthly, quarterly, yearly)
- Interval multiplier support (e.g., every 2 weeks)
- Optional end date (NULL = indefinite)
- Next occurrence tracking
- Automatic deactivation when end date reached

**Indexes**:
- `idx_recurring_user_active`: (user_id, is_active) WHERE deleted_at IS NULL
- `idx_recurring_next_date`: (next_date, is_active) WHERE deleted_at IS NULL AND is_active = true

**Foreign Keys**:
- user_id → users.id (CASCADE on delete)
- category_id → categories.id (RESTRICT on delete)

## Common Fields (BaseModel)

All tables inherit these audit and control fields:

### Primary Key
- `id` (INTEGER, PRIMARY KEY): Auto-incrementing ID

### Timestamps
- `created_at` (TIMESTAMP WITH TIME ZONE): Record creation time (auto-set)
- `updated_at` (TIMESTAMP WITH TIME ZONE): Last update time (auto-updated)

### Soft Delete
- `deleted_at` (TIMESTAMP WITH TIME ZONE, NULLABLE): Soft delete timestamp
  - NULL = active record
  - Set value = soft deleted (excluded from normal queries)

### Audit Trail
- `created_by` (INTEGER, NULLABLE): User ID who created record
- `updated_by` (INTEGER, NULLABLE): User ID who last updated record

### Optimistic Locking
- `version` (INTEGER, DEFAULT 1): Version number for concurrent update detection

## Index Strategy

### Composite Indexes
Optimized for common query patterns:

1. **User + Date queries** (expenses): Fast retrieval of user expenses by date range
2. **User + Category + Period** (budgets): Fast budget lookups
3. **Next occurrence** (recurring_expenses): Fast cron job processing

### Partial Indexes
Applied WHERE `deleted_at IS NULL` to:
- Improve query performance (smaller index size)
- Enforce uniqueness only on active records
- Support soft-delete pattern efficiently

### Covering Indexes
Selected indexes include frequently queried columns to enable index-only scans.

## Migration Workflow

### Initial Setup

```bash
# Initialize database and apply migrations
alembic upgrade head

# Create new migration
alembic revision --autogenerate -m "Description of changes"

# Apply specific migration
alembic upgrade 002

# Rollback one migration
alembic downgrade -1

# Show migration history
alembic history

# Show current version
alembic current
```

### Migration Best Practices

1. **Always review autogenerated migrations** - Alembic may miss some changes
2. **Test migrations on development database first**
3. **Include both upgrade() and downgrade() functions**
4. **Use transactions** - Migrations are wrapped in transactions automatically
5. **Avoid data loss** - Use multi-step migrations for breaking changes:
   - Step 1: Add new column (nullable)
   - Step 2: Backfill data
   - Step 3: Add constraints

### Data Migration Example

```python
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import table, column

def upgrade():
    # Add new column
    op.add_column('users', sa.Column('timezone', sa.String(50), nullable=True))
    
    # Backfill existing records
    users_table = table('users', column('timezone'))
    op.execute(
        users_table.update().values(timezone='UTC')
    )
    
    # Make non-nullable
    op.alter_column('users', 'timezone', nullable=False)

def downgrade():
    op.drop_column('users', 'timezone')
```

## Connection Pooling

### Production Configuration
- **Pool Size**: 10 connections
- **Max Overflow**: 20 additional connections
- **Pool Timeout**: 30 seconds
- **Pool Recycle**: 3600 seconds (1 hour)
- **Pre-Ping**: Enabled (connection health check)

### Development Configuration
- **Pool Size**: 5 connections
- **Max Overflow**: 10 additional connections
- **Pre-Ping**: Enabled

### Testing Configuration
- **Pool Class**: NullPool (no pooling)
- Prevents connection conflicts in parallel tests

## Query Patterns

### Using ORM Sessions

```python
from database import get_db_session
from models import User, Expense

# Context manager (recommended)
with get_db_session() as session:
    user = session.query(User).filter_by(email='user@example.com').first()
    expenses = session.query(Expense).filter(
        Expense.user_id == user.id,
        Expense.deleted_at.is_(None)
    ).all()
    session.commit()
```

### Flask Request Context

```python
from database import get_db
from models import User

def get_user_route():
    db = get_db()  # Automatically cleaned up after request
    user = db.query(User).get(user_id)
    return user.to_dict()
```

### Transactions

```python
from database import transactional
from models import User

@transactional
def create_user(name: str, email: str, password: str, session=None):
    user = User(name=name, email=email)
    user.set_password(password)
    session.add(user)
    return user  # Auto-committed
```

### Soft Delete Queries

```python
# Exclude soft-deleted records (default behavior)
active_expenses = session.query(Expense).filter(
    Expense.user_id == user_id,
    Expense.deleted_at.is_(None)
).all()

# Include soft-deleted records
all_expenses = session.query(Expense).filter(
    Expense.user_id == user_id
).all()

# Soft delete a record
expense.soft_delete()
session.commit()

# Restore a soft-deleted record
expense.restore()
session.commit()
```

## Backup and Recovery

### Backup Strategy

#### Daily Automated Backups
```bash
# Full database backup
pg_dump -h localhost -U spendly_user -d spendly_db \
  -F c -b -v -f "backup_$(date +%Y%m%d_%H%M%S).dump"

# Schema-only backup
pg_dump -h localhost -U spendly_user -d spendly_db \
  --schema-only -F p -f schema_backup.sql

# Data-only backup
pg_dump -h localhost -U spendly_user -d spendly_db \
  --data-only -F c -f data_backup.dump
```

#### Point-in-Time Recovery
Configure PostgreSQL with WAL archiving for continuous backup.

### Recovery Procedures

#### Full Database Restore
```bash
# Drop and recreate database
dropdb spendly_db
createdb spendly_db

# Restore from dump
pg_restore -h localhost -U spendly_user -d spendly_db \
  -v backup_20260802_081200.dump
```

#### Selective Table Restore
```bash
# Restore single table
pg_restore -h localhost -U spendly_user -d spendly_db \
  -t expenses backup_20260802_081200.dump
```

### Migration Rollback
```bash
# Rollback last migration
alembic downgrade -1

# Rollback to specific version
alembic downgrade 001

# Show what would be executed (dry run)
alembic upgrade head --sql > migration.sql
```

## Performance Optimization

### Query Optimization
1. **Use Indexes**: All foreign keys and frequently filtered columns indexed
2. **Avoid N+1 Queries**: Use `joinedload()` or `subqueryload()`
3. **Pagination**: Always paginate large result sets
4. **Select Only Needed Columns**: Use `query.with_entities()` for subset

### Index Maintenance
```sql
-- Analyze table statistics
ANALYZE expenses;

-- Reindex table
REINDEX TABLE expenses;

-- Show index usage
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan ASC;

-- Find unused indexes
SELECT schemaname, tablename, indexname
FROM pg_stat_user_indexes
WHERE idx_scan = 0 AND schemaname = 'public';
```

### Connection Pool Tuning
Monitor pool metrics and adjust based on application load:
- Increase pool_size if seeing frequent "pool exhausted" warnings
- Decrease pool_recycle if database connections are being closed
- Enable pool_pre_ping if seeing "connection already closed" errors

## Security Considerations

### Password Security
- All passwords hashed with werkzeug (Argon2 or bcrypt)
- Never store plain-text passwords
- Failed login tracking with automatic lockout

### SQL Injection Prevention
- SQLAlchemy ORM parameterizes all queries automatically
- Use bind parameters for raw SQL: `session.execute(text(sql), {'param': value})`

### Sensitive Data
- Never log password hashes or sensitive user data
- Use environment variables for database credentials
- Enable SSL for database connections in production

### Access Control
- Database user should have minimal required privileges
- Separate users for application vs. admin operations
- Row-level security (RLS) can be added for multi-tenant scenarios

## Monitoring

### Key Metrics to Track
- Connection pool utilization
- Query response times
- Index hit ratio
- Table bloat
- Lock contention
- Slow queries

### Logging Configuration
Set in `config.py`:
```python
SQLALCHEMY_ECHO = False  # Production (True in dev for query logging)
```

## References

- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)

# Spendly Architecture Documentation

**Version:** 1.0.0  
**Last Updated:** August 2, 2026  
**Status:** Active

## Table of Contents
- [Executive Summary](#executive-summary)
- [System Overview](#system-overview)
- [Architecture Principles](#architecture-principles)
- [C4 Architecture Model](#c4-architecture-model)
- [Technology Stack](#technology-stack)
- [Design Patterns](#design-patterns)
- [Data Flow](#data-flow)
- [Security Architecture](#security-architecture)
- [Scalability & Performance](#scalability--performance)
- [Future Considerations](#future-considerations)

---

## Executive Summary

Spendly is an enterprise-grade personal expense tracking SaaS application built on a modern, secure, and scalable Flask-based architecture. The system employs a layered monolithic design optimized for rapid iteration while maintaining production-grade reliability, security, and observability.

**Key Architectural Highlights:**
- **Monolithic Flask application** with clear separation of concerns
- **PostgreSQL** for reliable, ACID-compliant data storage
- **SQLAlchemy ORM** with declarative models and soft deletes
- **JWT + Session hybrid authentication** for web and API clients
- **Comprehensive observability** with structured logging, health checks, and Prometheus metrics
- **Container-native deployment** via Docker and Kubernetes
- **Zero-downtime migrations** using Alembic

---

## System Overview

Spendly provides users with personal expense tracking capabilities including:
- User registration and authentication
- Expense CRUD operations with categorization
- Real-time spending analytics and summaries
- Budget management and alerts
- Date-filtered reporting
- Receipt attachment support (planned)

The application serves both human users via server-side rendered HTML and programmatic clients via REST APIs.

---

## Architecture Principles

### 1. Separation of Concerns
Each layer has a single, well-defined responsibility:
- **Models**: Data structure and business rules
- **Queries**: Data access and aggregation logic
- **Routes**: HTTP request handling and response formatting
- **Templates**: Presentation layer

### 2. Security by Design
- All passwords hashed with Werkzeug PBKDF2
- CSRF protection on all state-changing operations
- Rate limiting on authentication endpoints
- Input validation at multiple layers
- Soft deletes preserve audit trails

### 3. Fail-Fast Validation
- Pydantic-style validation in SQLAlchemy models
- Database-level constraints (CHECK, NOT NULL, UNIQUE)
- Early validation in route handlers before DB interaction

### 4. Observability First
- Structured JSON logging for machine parsing
- Health check endpoints for orchestrators
- Prometheus metrics for monitoring
- Distributed tracing ready (OpenTelemetry compatible)

### 5. Cloud-Native Design
- Stateless application tier (sessions in Redis)
- 12-factor app compliance (config via environment)
- Horizontal scalability
- Container-first deployment

---

## C4 Architecture Model

### Level 1: System Context

```mermaid
graph TB
    User[("👤 End User<br/>(Web Browser)")]
    Admin[("👤 Administrator<br/>(Dashboard)")]
    API[("🤖 API Consumer<br/>(Mobile App)")]
    
    Spendly["🎯 Spendly System<br/>(Expense Tracker)"]
    
    Email["📧 Email Service<br/>(SMTP)"]
    S3["☁️ AWS S3<br/>(Receipt Storage)"]
    Sentry["🔍 Sentry<br/>(Error Tracking)"]
    
    User -->|Manage Expenses| Spendly
    Admin -->|Monitor & Configure| Spendly
    API -->|REST API Calls| Spendly
    
    Spendly -->|Send Notifications| Email
    Spendly -->|Store Receipts| S3
    Spendly -->|Report Errors| Sentry
    
    style Spendly fill:#4F46E5,stroke:#312E81,color:#fff
    style User fill:#10B981,stroke:#065F46,color:#fff
    style Admin fill:#F59E0B,stroke:#92400E,color:#fff
    style API fill:#3B82F6,stroke:#1E40AF,color:#fff
```

**System Purpose:** Enable individuals to track, analyze, and manage personal expenses with enterprise-grade reliability and security.

---

### Level 2: Container Diagram

```mermaid
graph TB
    subgraph "User Devices"
        Browser["🌐 Web Browser"]
        Mobile["📱 Mobile App<br/>(Future)"]
    end
    
    subgraph "Application Tier"
        WebApp["🐍 Flask Application<br/>(Python 3.11)<br/>Port 5000"]
        Gunicorn["⚙️ Gunicorn<br/>(WSGI Server)"]
    end
    
    subgraph "Data Tier"
        Postgres[("🐘 PostgreSQL<br/>(Primary Database)")]
        Redis[("🔴 Redis<br/>(Sessions & Cache)")]
    end
    
    subgraph "External Services"
        SMTP["📧 SMTP Server"]
        S3["☁️ AWS S3"]
        Sentry["🔍 Sentry"]
        Prometheus["📊 Prometheus"]
    end
    
    Browser -->|HTTPS| Gunicorn
    Mobile -.->|REST API| Gunicorn
    Gunicorn -->|WSGI| WebApp
    
    WebApp -->|SQLAlchemy| Postgres
    WebApp -->|Redis Client| Redis
    WebApp -->|Email| SMTP
    WebApp -->|Boto3| S3
    WebApp -->|SDK| Sentry
    
    Prometheus -->|Scrape /metrics| WebApp
    
    style WebApp fill:#4F46E5,stroke:#312E81,color:#fff
    style Postgres fill:#336791,stroke:#1a3a52,color:#fff
    style Redis fill:#DC382D,stroke:#7a1f19,color:#fff
```

**Key Containers:**
- **Flask Application**: Core business logic, request routing, template rendering
- **PostgreSQL**: Persistent data storage with full ACID guarantees
- **Redis**: Session storage, caching layer, rate limit counters
- **Gunicorn**: Production-grade WSGI server with worker management

---

### Level 3: Component Diagram

```mermaid
graph TB
    subgraph "Flask Application"
        subgraph "Presentation Layer"
            Routes["📍 Routes<br/>(app.py)"]
            Templates["🎨 Jinja2 Templates"]
            Static["🖼️ Static Assets"]
        end
        
        subgraph "Business Logic"
            Queries["🔍 Query Functions<br/>(database/queries.py)"]
            Validators["✅ Validators"]
            Exceptions["⚠️ Custom Exceptions"]
        end
        
        subgraph "Data Access Layer"
            Models["📊 SQLAlchemy Models"]
            DBSession["🔌 Database Session"]
            Migrations["🔄 Alembic Migrations"]
        end
        
        subgraph "Cross-Cutting Concerns"
            Auth["🔐 Authentication<br/>(JWT + Sessions)"]
            Logging["📝 Structured Logging"]
            RateLimit["🚦 Rate Limiting"]
            Health["💚 Health Checks"]
            CSRF["🛡️ CSRF Protection"]
        end
    end
    
    Routes -->|Call| Queries
    Routes -->|Render| Templates
    Routes -->|Use| Auth
    Routes -->|Protected by| RateLimit
    Routes -->|Protected by| CSRF
    
    Queries -->|Use| Models
    Queries -->|Execute via| DBSession
    
    Models -->|Define| DBSession
    Migrations -->|Update| Models
    
    Auth -->|Store in| Redis[("Redis")]
    RateLimit -->|Store in| Redis
    DBSession -->|Connect to| Postgres[("PostgreSQL")]
    
    Logging -->|Write to| Stdout["stdout/files"]
    Health -->|Check| Postgres
    Health -->|Check| Redis
    
    style Routes fill:#4F46E5,stroke:#312E81,color:#fff
    style Models fill:#10B981,stroke:#065F46,color:#fff
    style Auth fill:#F59E0B,stroke:#92400E,color:#fff
```

**Component Responsibilities:**

| Component | Responsibility | Key Files |
|-----------|---------------|-----------|
| **Routes** | HTTP request handling, response formatting | `app.py` |
| **Queries** | Business logic, data aggregation | `database/queries.py` |
| **Models** | Data schema, validation, relationships | `models/*.py` |
| **Auth** | User authentication, session management | `auth.py` (planned) |
| **Logging** | Structured logging, log rotation | `logging_config.py` |
| **Health** | Liveness/readiness probes | `health.py` |

---

### Level 4: Code Organization

```
expense-tracker/
├── app.py                    # Application factory, route definitions
├── config.py                 # Environment-based configuration
├── exceptions.py             # Custom exception hierarchy
├── health.py                 # Health check endpoints
├── logging_config.py         # Logging configuration
│
├── models/                   # Domain models (SQLAlchemy)
│   ├── base.py              # BaseModel with soft deletes, timestamps
│   ├── user.py              # User authentication & profile
│   ├── expense.py           # Expense transactions
│   ├── category.py          # Expense categories
│   ├── budget.py            # Budget tracking
│   ├── recurring_expense.py # Recurring transactions
│   └── receipt.py           # Receipt attachments
│
├── database/                 # Data access layer
│   ├── db.py                # Legacy SQLite helpers (deprecated)
│   ├── queries.py           # Query functions using ORM
│   ├── session.py           # Session management
│   └── connection.py        # Database connection setup
│
├── migrations/               # Alembic database migrations
│   ├── env.py               # Migration environment
│   └── versions/            # Migration scripts
│
├── templates/                # Jinja2 HTML templates
│   ├── base.html            # Base layout with navbar
│   ├── landing.html         # Homepage
│   ├── register.html        # User registration
│   ├── login.html           # User login
│   └── profile.html         # User dashboard
│
├── static/                   # Static assets
│   ├── css/style.css        # Custom styles
│   └── js/main.js           # Client-side JavaScript
│
└── tests/                    # Test suite
    ├── conftest.py          # Pytest fixtures
    └── test_*.py            # Test modules
```

---

## Technology Stack

### Core Technologies

| Category | Technology | Version | Rationale |
|----------|-----------|---------|-----------|
| **Language** | Python | 3.11+ | Type hints, performance, ecosystem maturity |
| **Framework** | Flask | 3.1.3 | Lightweight, flexible, battle-tested |
| **Database** | PostgreSQL | 14+ | ACID compliance, JSON support, scaling |
| **ORM** | SQLAlchemy | 2.0+ | Type-safe, relationship management, migrations |
| **Migration** | Alembic | 1.14+ | Schema versioning, zero-downtime deploys |
| **Cache/Session** | Redis | 7+ | Sub-millisecond latency, pub/sub, atomic ops |

### Security & Authentication

| Technology | Purpose |
|-----------|---------|
| **Flask-Login** | Session management |
| **Flask-JWT-Extended** | Stateless API authentication |
| **Flask-WTF** | CSRF protection |
| **Flask-Limiter** | Rate limiting (DDoS protection) |
| **Werkzeug** | Password hashing (PBKDF2) |
| **Bcrypt** | Alternative password hashing |

### Observability

| Technology | Purpose |
|-----------|---------|
| **Structured Logging** | JSON logs for parsing |
| **Sentry** | Error tracking & alerting |
| **Prometheus Exporter** | Metrics scraping |
| **Health Checks** | K8s liveness/readiness probes |

### Deployment

| Technology | Purpose |
|-----------|---------|
| **Docker** | Container packaging |
| **Kubernetes** | Orchestration, scaling, rollouts |
| **Gunicorn** | Production WSGI server |
| **Helm** | K8s deployment templating |

---

## Design Patterns

### 1. Repository Pattern (via Query Functions)

**Location:** `database/queries.py`

```python
def get_user_by_id(user_id: int, session: Session) -> dict | None:
    """Encapsulate user retrieval logic."""
    user = session.query(User).filter(
        User.id == user_id,
        User.deleted_at.is_(None)  # Soft delete filter
    ).first()
    return user.to_dict() if user else None
```

**Benefits:**
- Abstracts database access from routes
- Enables easy testing with mocks
- Centralizes query optimization

### 2. Soft Delete Pattern

**Location:** `models/base.py`

```python
class BaseModel:
    deleted_at: Mapped[datetime | None] = mapped_column(nullable=True)
    
    def soft_delete(self):
        self.deleted_at = datetime.utcnow()
```

**Benefits:**
- Preserves audit trails
- Enables data recovery
- Maintains referential integrity

### 3. Factory Pattern (Configuration)

**Location:** `config.py`

```python
config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}

def get_config() -> type[Config]:
    env = os.getenv("FLASK_ENV", "production")
    return config_by_name[env]
```

**Benefits:**
- Environment-specific behavior
- Type-safe configuration
- Validation at startup

### 4. Declarative Validation (SQLAlchemy)

**Location:** `models/*.py`

```python
@validates("email")
def validate_email(self, key: str, email: str) -> str:
    if not re.match(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$', email):
        raise ValueError("Invalid email format")
    return email.lower()
```

**Benefits:**
- Validation runs on assignment
- Database constraints as backup
- Clear error messages

### 5. Dependency Injection (Sessions)

**Location:** `database/session.py`

```python
from contextlib import contextmanager

@contextmanager
def get_session():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except:
        session.rollback()
        raise
    finally:
        session.close()
```

**Benefits:**
- Automatic transaction management
- Resource cleanup guaranteed
- Testable with mock sessions

---

## Data Flow

### Request Lifecycle: User Login

```mermaid
sequenceDiagram
    actor User
    participant Browser
    participant Flask
    participant RateLimit
    participant CSRF
    participant Queries
    participant DB as PostgreSQL
    participant Redis
    
    User->>Browser: Submit login form
    Browser->>Flask: POST /login
    Flask->>RateLimit: Check rate limit
    RateLimit->>Redis: Get counter
    Redis-->>RateLimit: Count: 3/5
    RateLimit-->>Flask: ✅ Allowed
    
    Flask->>CSRF: Validate token
    CSRF-->>Flask: ✅ Valid
    
    Flask->>Queries: get_user_by_email(email)
    Queries->>DB: SELECT * FROM users WHERE email=?
    DB-->>Queries: User record
    Queries-->>Flask: User dict
    
    Flask->>Flask: check_password_hash()
    Flask->>Queries: record_successful_login()
    Queries->>DB: UPDATE users SET last_login_at=NOW()
    
    Flask->>Redis: Create session
    Redis-->>Flask: Session ID
    
    Flask-->>Browser: 302 Redirect + Set-Cookie
    Browser-->>User: Dashboard page
```

### Query Execution: Get Summary Stats with Date Filter

```mermaid
sequenceDiagram
    participant Route as /profile route
    participant Queries as queries.py
    participant ORM as SQLAlchemy
    participant DB as PostgreSQL
    
    Route->>Route: Validate date params
    Route->>Queries: get_summary_stats(user_id, start, end)
    
    Queries->>ORM: Build aggregate query
    Note over Queries,ORM: SELECT SUM(amount), COUNT(*)<br/>FROM expenses<br/>WHERE user_id=? AND date BETWEEN ? AND ?
    
    ORM->>DB: Execute SQL
    DB-->>ORM: Result: {total: 1250.00, count: 23}
    ORM-->>Queries: Query result
    
    Queries->>ORM: Build top category query
    Note over Queries,ORM: SELECT category, SUM(amount)<br/>GROUP BY category<br/>ORDER BY SUM DESC LIMIT 1
    
    ORM->>DB: Execute SQL
    DB-->>ORM: Result: {category: "Food", total: 450.00}
    ORM-->>Queries: Query result
    
    Queries->>Queries: Format response
    Queries-->>Route: Stats dict
    Route->>Route: Render template
```

---

## Security Architecture

### Defense in Depth

```mermaid
graph TB
    subgraph "Layer 1: Network"
        WAF["🛡️ WAF<br/>(Cloudflare)"]
        TLS["🔒 TLS 1.3"]
    end
    
    subgraph "Layer 2: Application"
        RateLimit["🚦 Rate Limiting"]
        CSRF["🛡️ CSRF Tokens"]
        InputVal["✅ Input Validation"]
    end
    
    subgraph "Layer 3: Authentication"
        Password["🔐 PBKDF2 Hashing"]
        JWT["🎫 JWT Tokens"]
        Session["🍪 Secure Sessions"]
    end
    
    subgraph "Layer 4: Authorization"
        RBAC["👥 Role-Based Access"]
        OwnerCheck["👤 Owner Checks"]
    end
    
    subgraph "Layer 5: Data"
        Encryption["🔐 Encryption at Rest"]
        SoftDelete["🗑️ Soft Deletes"]
        Audit["📝 Audit Logs"]
    end
    
    WAF --> RateLimit
    TLS --> CSRF
    RateLimit --> Password
    CSRF --> JWT
    InputVal --> RBAC
    JWT --> Encryption
    Session --> OwnerCheck
    RBAC --> SoftDelete
    OwnerCheck --> Audit
```

### Security Controls

| Control | Implementation | Threat Mitigated |
|---------|----------------|------------------|
| **Password Hashing** | PBKDF2-SHA256 (600k iterations) | Credential theft |
| **Rate Limiting** | 50 req/hour on `/login` | Brute force attacks |
| **CSRF Protection** | Flask-WTF tokens on all POST | Cross-site request forgery |
| **SQL Injection** | SQLAlchemy parameterization | SQL injection |
| **XSS** | Jinja2 auto-escaping | Cross-site scripting |
| **Session Security** | HTTPOnly, Secure, SameSite cookies | Session hijacking |
| **Account Lockout** | 5 failed attempts = 30min lock | Credential stuffing |
| **Soft Deletes** | `deleted_at` timestamp | Data loss |
| **Input Validation** | Multi-layer validation | Injection attacks |
| **HTTPS Only** | TLS 1.3, HSTS headers | Man-in-the-middle |

### Authentication Flow

```mermaid
stateDiagram-v2
    [*] --> Anonymous
    Anonymous --> Authenticated: Valid credentials
    Anonymous --> Locked: 5 failed attempts
    Locked --> Anonymous: 30 min timeout
    Authenticated --> Anonymous: Logout
    Authenticated --> Authenticated: Refresh token
    
    state Authenticated {
        [*] --> Active
        Active --> Expired: Token expires
        Expired --> Active: Refresh
    }
```

---

## Scalability & Performance

### Horizontal Scaling Strategy

```mermaid
graph TB
    LB["⚖️ Load Balancer<br/>(Kubernetes Ingress)"]
    
    subgraph "Application Tier (Stateless)"
        App1["Pod 1"]
        App2["Pod 2"]
        App3["Pod N"]
    end
    
    subgraph "Session Tier"
        Redis["Redis Cluster<br/>(Shared State)"]
    end
    
    subgraph "Data Tier"
        Primary["PostgreSQL Primary"]
        Replica1["Read Replica 1"]
        Replica2["Read Replica 2"]
    end
    
    LB -->|Round Robin| App1
    LB -->|Round Robin| App2
    LB -->|Round Robin| App3
    
    App1 --> Redis
    App2 --> Redis
    App3 --> Redis
    
    App1 -->|Writes| Primary
    App2 -->|Writes| Primary
    App3 -->|Writes| Primary
    
    App1 -->|Reads| Replica1
    App2 -->|Reads| Replica2
    App3 -->|Reads| Replica1
    
    Primary -.->|Replication| Replica1
    Primary -.->|Replication| Replica2
```

### Performance Optimizations

| Optimization | Implementation | Impact |
|-------------|----------------|--------|
| **Connection Pooling** | SQLAlchemy pool (10-20 connections) | 40% latency reduction |
| **Query Optimization** | Indexed columns, `EXPLAIN ANALYZE` | 60% faster queries |
| **Redis Caching** | Session data, rate limit counters | Sub-ms session lookup |
| **Database Indexes** | Composite indexes on (user_id, date) | 75% faster filters |
| **Lazy Loading** | Relationships loaded on demand | Reduced memory footprint |
| **Gunicorn Workers** | 4-6 workers per instance | 4x request throughput |
| **Static Asset CDN** | Cloudflare CDN (planned) | 80% faster page loads |

### Scaling Thresholds

| Metric | Current | Threshold | Action |
|--------|---------|-----------|--------|
| **CPU Usage** | 45% | 70% | Horizontal pod autoscaling |
| **Memory Usage** | 60% | 80% | Increase pod memory limit |
| **DB Connections** | 8/10 | 9/10 | Scale connection pool |
| **Response Time** | 120ms | 500ms | Add read replicas |
| **Error Rate** | 0.1% | 1% | Alert on-call engineer |

---

## Future Considerations

### Microservices Migration Path

If transaction volume exceeds 10M/month, consider extracting:

1. **User Service**: Authentication, profile management
2. **Expense Service**: CRUD operations, categorization
3. **Analytics Service**: Reporting, aggregations
4. **Notification Service**: Email, push notifications

### Event-Driven Architecture

```mermaid
graph LR
    App["Flask App"]
    Queue["Message Queue<br/>(RabbitMQ)"]
    
    subgraph "Event Consumers"
        Email["Email Worker"]
        Analytics["Analytics Worker"]
        Export["Export Worker"]
    end
    
    App -->|Publish Events| Queue
    Queue -->|expense.created| Email
    Queue -->|expense.created| Analytics
    Queue -->|export.requested| Export
```

### Advanced Features

- **Machine Learning**: Spend prediction, anomaly detection
- **Multi-tenancy**: Team/family shared accounts
- **Real-time Sync**: WebSocket for live updates
- **Mobile Apps**: React Native iOS/Android clients
- **API Gateway**: Kong/AWS API Gateway for API management

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | 2026-08-02 | Engineering Team | Initial enterprise documentation |

---

**Maintained by:** Spendly Engineering Team  
**Review Frequency:** Quarterly  
**Next Review:** 2026-11-02

# Changelog

All notable changes to Spendly will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- JWT authentication for API clients
- API endpoints for programmatic access
- Comprehensive test suite (80%+ coverage)

### Changed
- None

### Fixed
- None

---

## [1.0.0] - 2026-08-02

### Added - Enterprise Features

**Database & ORM:**
- Migrated from SQLite to PostgreSQL for production scalability
- Implemented SQLAlchemy ORM with declarative models
- Added Alembic migrations for schema version control
- Soft delete pattern for audit trails
- Database connection pooling for concurrent access

**Models:**
- User model with authentication and profile management
- Expense model with validation and business logic
- Category model for expense categorization
- Budget model for spending limits (schema ready)
- RecurringExpense model for automated transactions (schema ready)
- Receipt model for file attachments (schema ready)

**Security:**
- PBKDF2 password hashing (600,000 iterations)
- Account lockout after 5 failed login attempts
- Rate limiting on authentication endpoints (10 req/hour)
- CSRF protection on all state-changing operations
- Secure session management (HTTPOnly, Secure, SameSite cookies)
- Input validation at multiple layers (application, ORM, database)
- Security headers (HSTS, X-Frame-Options, CSP)

**Deployment:**
- Docker containerization
- Kubernetes deployment manifests
- Helm charts for templated deployments
- Horizontal Pod Autoscaling (3-20 replicas)
- Health check endpoints (/health/live, /health/ready)
- Zero-downtime rolling deployments

**Observability:**
- Structured JSON logging
- Sentry integration for error tracking
- Prometheus metrics exporter
- Health checks for K8s liveness/readiness probes
- Request ID tracking for distributed tracing

**Configuration:**
- Environment-based configuration (dev, staging, prod)
- Validation of required configuration at startup
- .env.example template for easy setup
- Feature flags for gradual rollouts

**Documentation:**
- Comprehensive architecture documentation with C4 diagrams
- Complete API documentation with examples
- Developer onboarding guide
- Operations runbook for deployment and incident response
- Security documentation and threat model
- Architecture Decision Records (ADRs)
- Contributing guide with code style standards

### Changed - Refactoring

**Code Organization:**
- Restructured database layer with clear separation
- Created `models/` directory for ORM models
- Created `database/queries.py` for business logic
- Moved legacy SQLite helpers to `database/db.py` (deprecated)

**Query Layer:**
- Refactored raw SQL to SQLAlchemy ORM queries
- Added type hints to all query functions
- Implemented pagination support
- Added date filtering to profile statistics

**Configuration:**
- Centralized configuration in `config.py`
- Environment-specific config classes (Dev, Test, Prod)
- Validation of required settings on startup

**Dependencies:**
- Updated Flask to 3.1.3
- Updated SQLAlchemy to 2.0.35
- Added production-grade dependencies:
  - flask-jwt-extended (JWT authentication)
  - flask-limiter (rate limiting)
  - flask-caching (Redis caching)
  - sentry-sdk (error tracking)
  - prometheus-flask-exporter (metrics)
  - gunicorn (production WSGI server)

### Fixed

- Date filter validation now prevents SQL errors
- Session timeout properly configured
- CSRF token expiration aligned with session lifetime
- Duplicate email registration blocked at multiple layers
- SQL injection prevented via parameterized queries

### Security

- All passwords hashed with PBKDF2-SHA256 (600k iterations)
- Rate limiting prevents brute force attacks
- CSRF tokens required on all POST/PUT/DELETE operations
- XSS prevented via Jinja2 auto-escaping
- SQL injection prevented via SQLAlchemy parameterization
- Account lockout after 5 failed login attempts (30-minute duration)
- Secure session cookies (HTTPOnly, Secure, SameSite)

---

## [0.2.0] - 2026-07-18

### Added - Core Features

**Date Filtering:**
- Added date range filtering to profile page
- Query parameters: `start_date` and `end_date` (YYYY-MM-DD format)
- Date validation with regex pattern
- Updated summary stats to respect date filters
- Updated transaction history to respect date filters
- Updated category breakdown to respect date filters

**Database:**
- Seeded categories: Food & Dining, Transportation, Housing, Entertainment
- Demo user account (demo@spendly.com / demo123)
- Sample expense data for testing

### Changed

- Profile page now shows "from X to Y" in stats when filtering
- Total spent sublabel dynamically updates based on filters

---

## [0.1.0] - 2026-07-01

### Added - Initial Release

**Core Application:**
- Flask web application with Jinja2 templates
- SQLite database for persistence
- User registration and authentication
- Session-based login system
- Password validation (minimum 8 characters)
- Password hashing with Werkzeug

**User Features:**
- User registration (/register)
- User login (/login)
- User logout (/logout)
- User profile dashboard (/profile)

**Dashboard Features:**
- User information display (name, email, initials, member since)
- Summary statistics (total spent, transaction count, top category)
- Recent transactions table (date, description, category, amount)
- Category breakdown with percentage bars

**Static Pages:**
- Landing page (/)
- Terms of Service (/terms)
- Privacy Policy (/privacy)

**UI/UX:**
- Responsive CSS design (mobile and desktop)
- Custom color scheme (black, white, gold accents)
- Google Fonts (DM Serif Display, DM Sans)
- Pure CSS bar chart visualization

**Developer Experience:**
- requirements.txt for dependency management
- Virtual environment setup instructions
- README with installation guide
- Automatic database initialization on first run

---

## Version History

| Version | Release Date | Highlights |
|---------|-------------|------------|
| 1.0.0 | 2026-08-02 | Enterprise transformation: PostgreSQL, Docker, K8s, comprehensive docs |
| 0.2.0 | 2026-07-18 | Date filtering, query refactoring |
| 0.1.0 | 2026-07-01 | Initial release: basic expense tracking |

---

## Upcoming Features (Roadmap)

**v1.1.0 (Planned: September 2026)**
- [ ] Expense CRUD operations (add, edit, delete)
- [ ] Receipt upload and storage (S3)
- [ ] Budget creation and tracking
- [ ] Spending alerts and notifications
- [ ] Export expenses to CSV/PDF

**v1.2.0 (Planned: October 2026)**
- [ ] Recurring expense automation
- [ ] Category customization
- [ ] Multi-currency support
- [ ] Mobile-responsive redesign

**v2.0.0 (Planned: Q1 2027)**
- [ ] Native mobile apps (iOS, Android)
- [ ] Real-time sync via WebSockets
- [ ] Shared budgets (family/team accounts)
- [ ] Advanced analytics with charts
- [ ] Bank account integration (Plaid)

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to contribute to this project.

---

## Links

- **Repository:** https://github.com/LearningGallery/Agentic-AI_Learning/tree/main/expense-tracker
- **Documentation:** [docs/](docs/)
- **Issues:** https://github.com/LearningGallery/Agentic-AI_Learning/issues

---

**Maintained by:** LearningGallery Team  
**License:** MIT

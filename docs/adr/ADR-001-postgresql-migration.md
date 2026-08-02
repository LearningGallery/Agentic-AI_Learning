# ADR-001: Migration from SQLite to PostgreSQL

**Status:** Accepted  
**Date:** 2026-07-15  
**Authors:** Engineering Team  
**Reviewers:** Technical Lead, CTO

## Context

Spendly initially used SQLite as its database for simplicity and rapid prototyping. As the application transitions from an educational project to an enterprise-grade SaaS product, we need a database that can:

1. Handle concurrent writes from multiple application instances
2. Support horizontal scaling and read replicas
3. Provide advanced features (JSON columns, full-text search, geospatial data)
4. Offer enterprise-grade backup and recovery tools
5. Enable zero-downtime migrations
6. Support connection pooling across distributed application instances

**Current Limitations of SQLite:**
- File-based locking prevents concurrent writes
- No built-in replication or high availability
- Limited to single server deployment
- No connection pooling across processes
- Lacks advanced indexing and query optimization features

## Decision

We will migrate from SQLite to **PostgreSQL 14+** as our primary database.

## Rationale

**Why PostgreSQL:**

1. **ACID Compliance:** Full transactional integrity, critical for financial data
2. **Concurrency:** MVCC (Multi-Version Concurrency Control) allows multiple simultaneous transactions
3. **Scalability:** Support for read replicas, connection pooling, and partitioning
4. **Advanced Features:**
   - JSONB column type for flexible schema evolution
   - Full-text search without external dependencies
   - Partial indexes for optimized queries
   - CHECK constraints for data validation
   - Rich data types (numeric, date/time, arrays)
5. **Ecosystem:** Mature tooling for backup, monitoring, and management
6. **Cloud Support:** Managed offerings (AWS RDS, Google Cloud SQL, Azure Database)
7. **SQLAlchemy Integration:** First-class ORM support with PostgreSQL-specific features
8. **Community:** Large community, extensive documentation, proven at scale

**Alignment with Enterprise Goals:**
- Multi-instance deployment in Kubernetes
- Geographic distribution with read replicas
- Point-in-time recovery (PITR) for disaster recovery
- Advanced query performance tuning
- Compliance with SOC 2 requirements (audit logs, encryption)

## Alternatives Considered

### Option 1: MySQL 8.0
**Pros:**
- Widespread adoption and familiarity
- Good performance for read-heavy workloads
- Managed offerings available (AWS RDS, Google Cloud SQL)

**Cons:**
- Weaker support for advanced features (JSON, arrays)
- Less flexible indexing options
- Historically weaker compliance with SQL standards
- InnoDB storage engine has different tradeoffs

**Why Rejected:** PostgreSQL's advanced features (JSONB, partial indexes, CHECK constraints) better align with our needs. PostgreSQL's standards compliance reduces vendor lock-in.

### Option 2: MongoDB
**Pros:**
- Flexible schema (document-based)
- Horizontal scaling built-in (sharding)
- Strong JSON support

**Cons:**
- No ACID guarantees across documents (prior to v4.0)
- Requires significant architectural changes from relational model
- Team lacks NoSQL expertise
- Financial data benefits from relational constraints
- Joins and complex queries more difficult

**Why Rejected:** Financial applications benefit from strong consistency and relational modeling. The team has SQL expertise, and our data model is inherently relational (users → expenses → categories).

### Option 3: Keep SQLite + Read Replicas
**Pros:**
- Minimal migration effort
- Simple deployment

**Cons:**
- SQLite replication requires custom solutions (Litestream)
- Still limited to single-writer architecture
- No native high availability
- Limited tooling compared to PostgreSQL

**Why Rejected:** Does not solve the fundamental concurrency limitations. Would require custom infrastructure for enterprise features that PostgreSQL provides out-of-the-box.

## Consequences

### Positive Consequences

1. **Horizontal Scalability:** Can add read replicas to distribute query load
2. **High Availability:** PostgreSQL streaming replication provides automatic failover
3. **Concurrent Writes:** Multiple application pods can write simultaneously
4. **Advanced Query Optimization:** Partial indexes, expression indexes, query planner
5. **Enterprise Tooling:** pgBackRest, pg_stat_statements, pg_top for monitoring
6. **Connection Pooling:** PgBouncer for efficient connection management
7. **Future-Proof:** Supports future features (full-text search, analytics queries)
8. **Managed Services:** Can leverage AWS RDS for automated backups, patching, monitoring

### Negative Consequences

1. **Increased Complexity:** Requires PostgreSQL expertise and management
2. **Operational Overhead:** More complex than file-based SQLite
3. **Cost:** PostgreSQL hosting has infrastructure costs (vs. free SQLite)
4. **Migration Effort:** Must migrate existing SQLite data to PostgreSQL
5. **Local Development:** Developers must run PostgreSQL locally (Docker recommended)

### Risks and Mitigations

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Data loss during migration | High | Low | Test migration on staging, take full backup before production migration |
| Performance regression | Medium | Medium | Benchmark queries before/after, tune indexes and queries |
| Increased latency (network vs. file) | Low | High | Use connection pooling, optimize queries, consider read replicas geographically distributed |
| Team learning curve | Low | Medium | Provide PostgreSQL training, documentation, and pair programming |
| Infrastructure costs | Medium | High | Start with smallest instance size, scale as needed, use reserved instances for cost savings |

## Implementation

**Phase 1: Setup (Week 1)**
- [x] Install PostgreSQL 14 on development machines (Docker Compose)
- [x] Update requirements.txt with psycopg2-binary
- [x] Configure SQLAlchemy to support PostgreSQL
- [x] Create development and staging databases

**Phase 2: Schema Migration (Week 2)**
- [x] Refactor database layer to use SQLAlchemy ORM exclusively
- [x] Create Alembic migrations for all existing tables
- [x] Add PostgreSQL-specific features (CHECK constraints, indexes)
- [x] Test schema creation on fresh PostgreSQL database

**Phase 3: Data Migration (Week 3)**
- [ ] Write data migration script (SQLite → PostgreSQL)
- [ ] Test migration with production-like data volume
- [ ] Validate data integrity (row counts, checksums)
- [ ] Performance test migrated database

**Phase 4: Application Updates (Week 4)**
- [x] Update models to use PostgreSQL-specific types (JSONB, ENUM)
- [x] Refactor queries to leverage PostgreSQL features
- [x] Add connection pooling configuration
- [x] Update health checks to monitor database connections

**Phase 5: Production Deployment (Week 5)**
- [ ] Provision production PostgreSQL instance (AWS RDS)
- [ ] Configure replication (1 primary + 2 read replicas)
- [ ] Set up automated backups (daily full, 5-min WAL archiving)
- [ ] Migrate production data during maintenance window
- [ ] Monitor application for 48 hours post-migration

**Timeline:** 5 weeks  
**Owner:** Engineering Team  
**Status:** Phase 4 complete, Phase 5 pending

## Validation

**Success Metrics:**

| Metric | Baseline (SQLite) | Target (PostgreSQL) | Actual | Status |
|--------|-------------------|---------------------|--------|--------|
| **Concurrent Users** | 10 | 1,000+ | TBD | 🔄 Pending |
| **Query Latency (p95)** | 50ms | < 100ms | TBD | 🔄 Pending |
| **Write Throughput** | 10 writes/sec | 100+ writes/sec | TBD | 🔄 Pending |
| **Uptime** | 99.5% | 99.9% | TBD | 🔄 Pending |
| **Connection Pool Usage** | N/A | < 80% | TBD | 🔄 Pending |

**Review Date:** 2026-09-15 (60 days post-production deployment)

**Validation Plan:**
1. Load testing with 1,000 concurrent users
2. Monitor query performance with pg_stat_statements
3. Verify backup/restore procedures
4. Test failover to read replica
5. Measure cost vs. performance tradeoff

## References

- PostgreSQL Documentation: https://www.postgresql.org/docs/14/
- SQLAlchemy PostgreSQL Dialect: https://docs.sqlalchemy.org/en/20/dialects/postgresql.html
- AWS RDS for PostgreSQL: https://aws.amazon.com/rds/postgresql/
- Migration Script: `/database/migrate_sqlite_to_postgres.py`
- Alembic Migrations: `/migrations/versions/`

## Revision History

| Date | Change | Author |
|------|--------|--------|
| 2026-07-15 | Initial draft | Engineering Team |
| 2026-07-20 | Reviewed and accepted | Technical Lead |
| 2026-08-02 | Updated implementation status | Engineering Team |

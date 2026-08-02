# Spendly Operations Runbook

**Version:** 1.0.0  
**Last Updated:** August 2, 2026  
**Audience:** DevOps Engineers, SREs, Operations Team

## Table of Contents
- [Overview](#overview)
- [Deployment Procedures](#deployment-procedures)
- [Monitoring & Alerting](#monitoring--alerting)
- [Incident Response](#incident-response)
- [Backup & Recovery](#backup--recovery)
- [Scaling Guidelines](#scaling-guidelines)
- [Database Maintenance](#database-maintenance)
- [Log Analysis](#log-analysis)
- [Performance Tuning](#performance-tuning)
- [Runbook Procedures](#runbook-procedures)

---

## Overview

This operations runbook provides procedures for deploying, monitoring, and maintaining the Spendly application in production environments.

**Production Architecture:**
- **Application:** Flask on Kubernetes (3+ replicas)
- **Database:** PostgreSQL 14+ (primary + 2 read replicas)
- **Cache:** Redis 7+ cluster (3 nodes)
- **Load Balancer:** Kubernetes Ingress (NGINX)
- **CDN:** Cloudflare (static assets)

**Key Metrics:**
- **Uptime SLA:** 99.9% (43 minutes downtime/month max)
- **Response Time:** p95 < 500ms
- **Error Rate:** < 0.5%
- **Database Connections:** < 80% pool utilization

---

## Deployment Procedures

### Pre-Deployment Checklist

- [ ] All tests pass in CI/CD pipeline
- [ ] Code reviewed and approved
- [ ] Database migrations tested in staging
- [ ] Backup taken before deployment
- [ ] Rollback plan documented
- [ ] Stakeholders notified of deployment window
- [ ] On-call engineer assigned
- [ ] Health check endpoints verified

### Rolling Deployment (Zero Downtime)

**Step 1: Prepare Deployment**

```bash
# Authenticate to Kubernetes cluster
kubectl config use-context production

# Verify cluster health
kubectl get nodes
kubectl top nodes

# Check current deployment status
kubectl get deployments -n spendly
kubectl get pods -n spendly
```

**Step 2: Run Database Migrations**

```bash
# Create migration job
kubectl apply -f k8s/migration-job.yaml

# Monitor migration progress
kubectl logs -f job/spendly-migration -n spendly

# Verify migration completed
kubectl get jobs -n spendly

# Expected output: COMPLETIONS 1/1
```

**Step 3: Update Application**

```bash
# Update deployment with new image
kubectl set image deployment/spendly-app \
  spendly-app=spendly/app:v1.2.3 \
  -n spendly

# Watch rollout status
kubectl rollout status deployment/spendly-app -n spendly

# Verify new pods are running
kubectl get pods -n spendly -l app=spendly-app
```

**Step 4: Verify Deployment**

```bash
# Check pod health
kubectl describe pods -n spendly -l app=spendly-app

# Check logs for errors
kubectl logs -n spendly -l app=spendly-app --tail=100

# Test health endpoint
curl https://api.spendly.com/health

# Expected response: {"status": "healthy", "version": "1.2.3"}
```

**Step 5: Monitor Post-Deployment**

```bash
# Watch metrics for 15 minutes
kubectl top pods -n spendly

# Check error rates in Grafana
# Check response times in Grafana
# Verify zero 5xx errors in logs
```

### Rollback Procedure

**If issues detected within 15 minutes:**

```bash
# Rollback to previous version
kubectl rollout undo deployment/spendly-app -n spendly

# Verify rollback
kubectl rollout status deployment/spendly-app -n spendly

# Check application health
curl https://api.spendly.com/health

# Rollback database migration if needed
kubectl exec -it deployment/spendly-app -n spendly -- \
  flask db downgrade -1
```

### Blue-Green Deployment (For Major Releases)

```bash
# Deploy green environment
kubectl apply -f k8s/deployment-green.yaml

# Verify green environment healthy
kubectl get pods -n spendly -l version=green

# Switch traffic to green
kubectl patch service spendly-service -n spendly \
  -p '{"spec":{"selector":{"version":"green"}}}'

# Monitor for 30 minutes
# If issues, switch back to blue
kubectl patch service spendly-service -n spendly \
  -p '{"spec":{"selector":{"version":"blue"}}}'

# If successful, remove blue deployment
kubectl delete deployment spendly-app-blue -n spendly
```

---

## Monitoring & Alerting

### Health Checks

**Kubernetes Liveness Probe:**
```yaml
livenessProbe:
  httpGet:
    path: /health/live
    port: 5000
  initialDelaySeconds: 10
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3
```

**Kubernetes Readiness Probe:**
```yaml
readinessProbe:
  httpGet:
    path: /health/ready
    port: 5000
  initialDelaySeconds: 5
  periodSeconds: 5
  timeoutSeconds: 3
  failureThreshold: 2
```

**Health Endpoint Response:**

```json
{
  "status": "healthy",
  "version": "1.2.3",
  "timestamp": "2026-08-02T08:23:40Z",
  "checks": {
    "database": "healthy",
    "redis": "healthy",
    "disk_space": "healthy"
  },
  "uptime_seconds": 86400
}
```

### Key Metrics to Monitor

**Application Metrics (Prometheus)**

| Metric | Threshold | Alert |
|--------|-----------|-------|
| **HTTP Request Rate** | - | Info |
| **HTTP Error Rate** | > 1% | Warning |
| **HTTP Error Rate** | > 5% | Critical |
| **Response Time (p95)** | > 500ms | Warning |
| **Response Time (p95)** | > 1000ms | Critical |
| **Active Connections** | > 80% | Warning |
| **Memory Usage** | > 85% | Warning |
| **CPU Usage** | > 80% | Warning |
| **Pod Restarts** | > 3/hour | Warning |

**Database Metrics (PostgreSQL)**

| Metric | Threshold | Alert |
|--------|-----------|-------|
| **Connection Count** | > 80/100 | Warning |
| **Query Time (p95)** | > 200ms | Warning |
| **Replication Lag** | > 10s | Warning |
| **Replication Lag** | > 60s | Critical |
| **Disk Usage** | > 80% | Warning |
| **Deadlocks** | > 5/hour | Warning |
| **Cache Hit Rate** | < 95% | Warning |

**Redis Metrics**

| Metric | Threshold | Alert |
|--------|-----------|-------|
| **Memory Usage** | > 80% | Warning |
| **Evicted Keys** | > 100/min | Warning |
| **Connection Count** | > 1000 | Warning |
| **Hit Rate** | < 90% | Warning |

### Prometheus Queries

```promql
# HTTP error rate (last 5 minutes)
rate(http_requests_total{status=~"5.."}[5m])

# Response time p95
histogram_quantile(0.95, 
  rate(http_request_duration_seconds_bucket[5m])
)

# Database connection pool usage
pg_stat_database_numbackends / pg_settings_max_connections * 100

# Redis memory usage
redis_memory_used_bytes / redis_memory_max_bytes * 100

# Pod restart count
increase(kube_pod_container_status_restarts_total[1h])
```

### Grafana Dashboards

**Application Dashboard:**
- Request rate (per endpoint)
- Error rate (4xx, 5xx)
- Response time percentiles (p50, p95, p99)
- Active sessions
- Authentication success/failure rate

**Infrastructure Dashboard:**
- Pod CPU/memory usage
- Node resource utilization
- Network I/O
- Disk I/O
- Pod health status

**Database Dashboard:**
- Connection count
- Query performance
- Cache hit rate
- Replication lag
- Table sizes
- Index usage

### Alert Routing

```yaml
# alertmanager.yml
route:
  group_by: ['alertname', 'cluster', 'service']
  group_wait: 10s
  group_interval: 5m
  repeat_interval: 4h
  receiver: 'team-pager'
  routes:
    - match:
        severity: critical
      receiver: 'team-pager'
    - match:
        severity: warning
      receiver: 'team-slack'
    - match:
        severity: info
      receiver: 'team-email'
```

---

## Incident Response

### Severity Levels

| Severity | Description | Response Time | Examples |
|----------|-------------|---------------|----------|
| **SEV-1** | Service down, data loss risk | 15 min | Complete outage, database corruption |
| **SEV-2** | Major degradation | 30 min | High error rate, authentication down |
| **SEV-3** | Minor degradation | 2 hours | Slow response times, partial feature unavailable |
| **SEV-4** | Low impact | Next business day | UI glitch, non-critical bug |

### Incident Response Process

**Step 1: Acknowledge (Within 5 minutes)**

```bash
# Acknowledge alert in PagerDuty
pd incident acknowledge <incident_id>

# Join incident channel
# #incident-<timestamp>

# Post initial update
"Investigating elevated error rates. ETA for update: 15 minutes."
```

**Step 2: Assess (Within 15 minutes)**

```bash
# Check application health
kubectl get pods -n spendly
kubectl logs -n spendly -l app=spendly-app --tail=500

# Check recent deployments
kubectl rollout history deployment/spendly-app -n spendly

# Check database status
kubectl exec -it deployment/postgres-primary -n spendly -- \
  psql -U postgres -c "SELECT pg_is_in_recovery();"

# Check Redis status
kubectl exec -it deployment/redis-0 -n spendly -- \
  redis-cli INFO
```

**Step 3: Mitigate**

```bash
# If deployment caused issue: rollback
kubectl rollout undo deployment/spendly-app -n spendly

# If traffic spike: scale up
kubectl scale deployment/spendly-app --replicas=10 -n spendly

# If database issue: fail over to replica
# (See Database Failover procedure)

# If external dependency: enable circuit breaker
kubectl set env deployment/spendly-app \
  CIRCUIT_BREAKER_ENABLED=true -n spendly
```

**Step 4: Communicate**

```
Status Page Update:
"We are experiencing degraded performance on login endpoints. 
Our team is actively investigating. We will provide an update 
in 30 minutes."
```

**Step 5: Resolve**

```bash
# Verify resolution
curl https://api.spendly.com/health

# Monitor metrics
# Ensure error rate < 0.5%
# Ensure response time p95 < 500ms

# Post resolution update
"Issue resolved. Service is operating normally. 
Root cause analysis will be published within 48 hours."
```

**Step 6: Post-Incident Review**

Create post-mortem document with:
- Timeline of events
- Root cause analysis
- Impact assessment
- Action items to prevent recurrence

---

## Backup & Recovery

### Automated Backups

**PostgreSQL Backups:**

```bash
# Daily full backup (automated via CronJob)
# Runs at 2:00 AM UTC
kubectl get cronjob postgres-backup -n spendly

# Backup retention: 30 days
# Location: s3://spendly-backups/postgres/

# Verify latest backup
aws s3 ls s3://spendly-backups/postgres/ --recursive | tail -1
```

**Redis Backups:**

```bash
# Hourly RDB snapshots
# Saved to /data/dump.rdb in persistent volume

# Verify Redis persistence
kubectl exec -it deployment/redis-0 -n spendly -- \
  redis-cli CONFIG GET save
```

**Application Data Export:**

```bash
# Weekly full data export (for analytics)
kubectl create job --from=cronjob/data-export data-export-manual -n spendly
```

### Manual Backup

**Create On-Demand Backup:**

```bash
# PostgreSQL backup
kubectl exec -it deployment/postgres-primary -n spendly -- \
  pg_dump -U postgres -Fc spendly > spendly_$(date +%Y%m%d).dump

# Upload to S3
aws s3 cp spendly_$(date +%Y%m%d).dump \
  s3://spendly-backups/postgres/manual/

# Redis backup
kubectl exec -it deployment/redis-0 -n spendly -- \
  redis-cli BGSAVE
```

### Recovery Procedures

**Restore PostgreSQL from Backup:**

```bash
# Step 1: Download backup
aws s3 cp s3://spendly-backups/postgres/spendly_20260801.dump .

# Step 2: Stop application (prevent writes)
kubectl scale deployment/spendly-app --replicas=0 -n spendly

# Step 3: Restore database
kubectl exec -i deployment/postgres-primary -n spendly -- \
  pg_restore -U postgres -d spendly -c < spendly_20260801.dump

# Step 4: Verify restoration
kubectl exec -it deployment/postgres-primary -n spendly -- \
  psql -U postgres -d spendly -c "SELECT COUNT(*) FROM users;"

# Step 5: Restart application
kubectl scale deployment/spendly-app --replicas=3 -n spendly

# Step 6: Verify application health
curl https://api.spendly.com/health
```

**Point-in-Time Recovery (PITR):**

```bash
# Restore to specific timestamp
# Uses WAL archives stored in S3
pg_restore --point-in-time="2026-08-02 08:00:00" \
  --wal-location="s3://spendly-backups/postgres/wal/"
```

### Disaster Recovery

**RTO (Recovery Time Objective):** 4 hours  
**RPO (Recovery Point Objective):** 15 minutes (WAL archiving interval)

**DR Site Failover:**

```bash
# 1. Promote DR database to primary
aws rds promote-read-replica --db-instance-identifier spendly-dr

# 2. Update DNS to point to DR site
aws route53 change-resource-record-sets \
  --hosted-zone-id Z123456 \
  --change-batch file://dr-failover.json

# 3. Deploy application to DR Kubernetes cluster
kubectl config use-context dr-cluster
kubectl apply -f k8s/

# 4. Verify DR site operational
curl https://dr.spendly.com/health
```

---

## Scaling Guidelines

### Horizontal Pod Autoscaling (HPA)

**Current Configuration:**

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: spendly-app-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: spendly-app
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

**Manual Scaling:**

```bash
# Scale up during expected traffic spike
kubectl scale deployment/spendly-app --replicas=10 -n spendly

# Verify new pods are ready
kubectl get pods -n spendly -l app=spendly-app

# Scale down after traffic normalizes
kubectl scale deployment/spendly-app --replicas=3 -n spendly
```

### Database Scaling

**Vertical Scaling (Increase Resources):**

```bash
# Increase PostgreSQL instance size
aws rds modify-db-instance \
  --db-instance-identifier spendly-prod \
  --db-instance-class db.r6g.2xlarge \
  --apply-immediately

# Monitor migration
aws rds describe-db-instances \
  --db-instance-identifier spendly-prod \
  --query 'DBInstances[0].DBInstanceStatus'
```

**Read Replicas (Horizontal Scaling for Reads):**

```bash
# Create additional read replica
aws rds create-db-instance-read-replica \
  --db-instance-identifier spendly-read-replica-3 \
  --source-db-instance-identifier spendly-prod \
  --db-instance-class db.r6g.xlarge

# Update application to use read replicas
kubectl set env deployment/spendly-app \
  DATABASE_READ_URL=postgresql://read-replica-3:5432/spendly \
  -n spendly
```

**Connection Pool Tuning:**

```python
# config.py
SQLALCHEMY_ENGINE_OPTIONS = {
    "pool_size": 20,        # Increase from 10
    "max_overflow": 40,     # Increase from 20
    "pool_pre_ping": True,
    "pool_recycle": 3600,
}
```

### Redis Scaling

```bash
# Scale Redis cluster
kubectl scale statefulset redis --replicas=5 -n spendly

# Add Redis Sentinel for high availability
kubectl apply -f k8s/redis-sentinel.yaml
```

---

## Database Maintenance

### Routine Maintenance Tasks

**Daily:**
- Monitor replication lag
- Check backup success
- Review slow query log

**Weekly:**
- Analyze table statistics
- Review index usage
- Check for bloat

**Monthly:**
- Vacuum analyze all tables
- Reindex large tables
- Review and optimize slow queries

### VACUUM and ANALYZE

```bash
# Run VACUUM ANALYZE (reclaim space, update statistics)
kubectl exec -it deployment/postgres-primary -n spendly -- \
  psql -U postgres -d spendly -c "VACUUM ANALYZE;"

# Check table bloat
kubectl exec -it deployment/postgres-primary -n spendly -- \
  psql -U postgres -d spendly -f /scripts/check_bloat.sql

# Full vacuum (requires downtime, use rarely)
kubectl scale deployment/spendly-app --replicas=0 -n spendly
kubectl exec -it deployment/postgres-primary -n spendly -- \
  psql -U postgres -d spendly -c "VACUUM FULL;"
kubectl scale deployment/spendly-app --replicas=3 -n spendly
```

### Index Maintenance

```sql
-- Find unused indexes
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
WHERE idx_scan = 0
ORDER BY tablename, indexname;

-- Find missing indexes (from slow queries)
SELECT schemaname, tablename, seq_scan, seq_tup_read, 
       idx_scan, seq_tup_read / seq_scan as avg_rows
FROM pg_stat_user_tables
WHERE seq_scan > 0
ORDER BY seq_tup_read DESC
LIMIT 20;

-- Reindex table
REINDEX TABLE expenses;

-- Reindex concurrently (no downtime)
REINDEX TABLE CONCURRENTLY expenses;
```

### Query Performance Tuning

```sql
-- Enable query logging
ALTER DATABASE spendly SET log_min_duration_statement = 200;

-- Find slow queries
SELECT 
  query,
  calls,
  total_exec_time,
  mean_exec_time,
  max_exec_time
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 20;

-- Explain query plan
EXPLAIN (ANALYZE, BUFFERS) 
SELECT * FROM expenses 
WHERE user_id = 123 AND date >= '2026-01-01';
```

---

## Log Analysis

### Accessing Logs

**Application Logs:**

```bash
# View recent logs
kubectl logs -n spendly -l app=spendly-app --tail=100

# Follow logs in real-time
kubectl logs -n spendly -l app=spendly-app -f

# Logs from specific pod
kubectl logs spendly-app-abc123-xyz -n spendly

# Previous pod logs (after restart)
kubectl logs spendly-app-abc123-xyz -n spendly --previous
```

**Database Logs:**

```bash
# PostgreSQL logs
kubectl logs -n spendly deployment/postgres-primary --tail=100

# Slow query log
kubectl exec -it deployment/postgres-primary -n spendly -- \
  tail -f /var/log/postgresql/slow_queries.log
```

### Log Aggregation (ELK Stack)

**Query Kibana:**

```
# Find errors in last hour
level:ERROR AND timestamp:[now-1h TO now]

# Find slow requests
http.response_time:>1000 AND timestamp:[now-15m TO now]

# Find failed logins
event_type:login_failed AND timestamp:[now-1d TO now]
```

### Common Log Patterns

**Successful Request:**
```json
{
  "timestamp": "2026-08-02T08:23:40.123Z",
  "level": "INFO",
  "message": "Request completed",
  "method": "GET",
  "path": "/profile",
  "status": 200,
  "duration_ms": 45,
  "user_id": 123
}
```

**Error:**
```json
{
  "timestamp": "2026-08-02T08:23:40.456Z",
  "level": "ERROR",
  "message": "Database connection failed",
  "error": "psycopg2.OperationalError",
  "traceback": "...",
  "request_id": "req_abc123"
}
```

---

## Performance Tuning

### Application Performance

**Gunicorn Workers:**

```bash
# Calculate optimal worker count
# workers = 2 * CPU_cores + 1

# Update deployment
kubectl set env deployment/spendly-app \
  WEB_CONCURRENCY=9 \
  -n spendly
```

**Enable Caching:**

```python
# Enable Redis caching
from flask_caching import Cache

cache = Cache(app, config={
    'CACHE_TYPE': 'redis',
    'CACHE_REDIS_URL': os.getenv('REDIS_URL'),
    'CACHE_DEFAULT_TIMEOUT': 300
})

@cache.cached(timeout=60, key_prefix='summary_stats')
def get_summary_stats(user_id):
    # Expensive query cached for 60 seconds
    pass
```

**Database Query Optimization:**

```python
# Use eager loading to avoid N+1 queries
expenses = session.query(Expense).options(
    joinedload(Expense.category),
    joinedload(Expense.user)
).filter(Expense.user_id == user_id).all()

# Use pagination for large result sets
expenses = session.query(Expense).limit(20).offset(page * 20).all()

# Use select only needed columns
expenses = session.query(
    Expense.id, Expense.amount, Expense.date
).filter(Expense.user_id == user_id).all()
```

### Network Optimization

**Enable CDN for Static Assets:**

```nginx
# Cloudflare cache rules
location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2)$ {
    expires 1y;
    add_header Cache-Control "public, immutable";
}
```

**Enable Compression:**

```python
# Flask compression
from flask_compress import Compress
Compress(app)
```

---

## Runbook Procedures

### Procedure: Database Failover

**When to use:** Primary database unresponsive, corrupted, or maintenance

**Duration:** 10-15 minutes

**Steps:**

```bash
# 1. Verify primary is down
kubectl exec -it deployment/postgres-primary -n spendly -- \
  pg_isready || echo "Primary is down"

# 2. Promote read replica to primary
aws rds promote-read-replica \
  --db-instance-identifier spendly-read-replica-1

# 3. Wait for promotion (5-10 minutes)
aws rds describe-db-instances \
  --db-instance-identifier spendly-read-replica-1 \
  --query 'DBInstances[0].DBInstanceStatus'

# 4. Update application connection string
kubectl set env deployment/spendly-app \
  DATABASE_URL=postgresql://new-primary:5432/spendly \
  -n spendly

# 5. Verify application connectivity
kubectl logs -n spendly -l app=spendly-app --tail=20 | grep "Database connected"

# 6. Create new read replica from new primary
aws rds create-db-instance-read-replica \
  --db-instance-identifier spendly-read-replica-2 \
  --source-db-instance-identifier spendly-read-replica-1
```

### Procedure: Clear Redis Cache

**When to use:** Stale data in cache, cache corruption

**Duration:** 2-3 minutes

```bash
# Flush all Redis cache
kubectl exec -it deployment/redis-0 -n spendly -- \
  redis-cli FLUSHALL

# Flush specific database
kubectl exec -it deployment/redis-0 -n spendly -- \
  redis-cli -n 0 FLUSHDB

# Verify cache cleared
kubectl exec -it deployment/redis-0 -n spendly -- \
  redis-cli DBSIZE
```

### Procedure: Restart Application Pods

**When to use:** Memory leaks, unresponsive pods

**Duration:** 5 minutes

```bash
# Rolling restart (zero downtime)
kubectl rollout restart deployment/spendly-app -n spendly

# Verify restart
kubectl rollout status deployment/spendly-app -n spendly

# Force delete stuck pod
kubectl delete pod spendly-app-abc123-xyz -n spendly --force --grace-period=0
```

---

## On-Call Resources

**Escalation Path:**
1. On-call engineer (PagerDuty)
2. Engineering lead
3. CTO

**Key Contacts:**
- Engineering Lead: +1-555-0100
- Database Admin: +1-555-0101
- Security Team: +1-555-0102

**Documentation:**
- Architecture Diagrams: Confluence
- Deployment Guides: GitLab Wiki
- API Documentation: docs/API.md

**Tools:**
- Metrics: https://grafana.spendly.com
- Logs: https://kibana.spendly.com
- Alerts: https://pagerduty.com
- Status Page: https://status.spendly.com

---

**Maintained by:** Spendly Operations Team  
**Review Frequency:** Monthly  
**Next Review:** 2026-09-02

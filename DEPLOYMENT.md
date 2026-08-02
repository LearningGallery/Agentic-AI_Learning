# Spendly Deployment Configurations

This directory contains production-ready Docker and Kubernetes deployment configurations for the Spendly expense tracker application.

## Quick Start

### Docker Compose (Local Development)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Kubernetes (Production)

```bash
# Deploy with manifests
kubectl apply -f k8s/

# Deploy with Helm
helm install spendly helm/spendly -n spendly -f helm/spendly/values-prod.yaml
```

## Directory Structure

```
.
├── Dockerfile                      # Multi-stage Docker build
├── .dockerignore                   # Docker build exclusions
├── docker-compose.yml              # Development stack
├── docker-compose.prod.yml         # Production-like configuration
│
├── k8s/                           # Kubernetes manifests
│   ├── namespace.yaml             # Namespace definition
│   ├── configmap.yaml             # Application configuration
│   ├── secrets.yaml               # Secrets template (DO NOT commit with real values)
│   ├── pvc.yaml                   # Persistent volume claims
│   ├── postgres-statefulset.yaml # PostgreSQL StatefulSet
│   ├── redis-deployment.yaml     # Redis Deployment
│   ├── app-deployment.yaml       # Flask application Deployment
│   ├── services.yaml             # Service definitions
│   ├── ingress.yaml              # NGINX Ingress with TLS
│   ├── hpa.yaml                  # Horizontal Pod Autoscaler
│   └── network-policy.yaml       # Network security policies
│
├── helm/                          # Helm charts
│   └── spendly/
│       ├── Chart.yaml             # Chart metadata
│       ├── values.yaml            # Default values
│       ├── .helmignore            # Helm ignore patterns
│       └── templates/
│           └── NOTES.txt          # Post-install notes
│
└── docs/deployment/               # Deployment documentation
    ├── DOCKER.md                  # Docker deployment guide
    ├── KUBERNETES.md              # Kubernetes deployment guide
    └── PRODUCTION_CHECKLIST.md   # Pre-deployment checklist
```

## Features

### Docker

- **Multi-stage build** for optimized image size (<150MB)
- **Non-root user** for security (UID 1001)
- **Health checks** built into container
- **Gunicorn** with 4 workers for production
- **Persistent volumes** for data, logs, and uploads
- **Development and production** configurations

### Kubernetes

- **High availability** with 2+ replicas
- **Auto-scaling** based on CPU/memory (HPA)
- **Health probes** (liveness, readiness, startup)
- **Network policies** for security
- **TLS/HTTPS** via NGINX Ingress
- **Resource limits** and requests
- **Persistent storage** for database and cache
- **StatefulSet** for PostgreSQL
- **Secrets management** for credentials

### Helm

- **Templated manifests** for reusability
- **Environment-specific values** files
- **Easy upgrades and rollbacks**
- **Package versioning**
- **Namespace management**

## Components

### Application Stack

1. **Flask Application**
   - Python 3.11 with Flask 3.1
   - Gunicorn WSGI server
   - Session management with Redis
   - Health checks at `/health`
   - Metrics at `/metrics`

2. **PostgreSQL 15**
   - Primary database
   - Persistent storage
   - Automated backups supported
   - Connection pooling

3. **Redis 7**
   - Session storage
   - Caching layer
   - AOF persistence
   - Password protected

### Infrastructure

- **NGINX Ingress Controller** for routing
- **cert-manager** for TLS certificates
- **metrics-server** for autoscaling
- **Network Policies** for security

## Quick Deploy

### Local Development

```bash
# 1. Copy environment template
cp .env.example .env

# 2. Start services
docker-compose up -d

# 3. Check status
docker-compose ps

# 4. View logs
docker-compose logs -f web

# 5. Access application
open http://localhost:5000
```

### Production (Kubernetes)

```bash
# 1. Build and push image
docker build -t your-registry/spendly:1.0.0 .
docker push your-registry/spendly:1.0.0

# 2. Create secrets
cp k8s/secrets.yaml k8s/secrets.local.yaml
# Edit secrets.local.yaml with base64-encoded values

# 3. Deploy
kubectl create namespace spendly
kubectl apply -f k8s/secrets.local.yaml
kubectl apply -f k8s/

# 4. Check status
kubectl get pods -n spendly

# 5. Access application
kubectl get ingress -n spendly
```

## Configuration

### Environment Variables

Key variables to configure:

```bash
# Application
FLASK_ENV=production
DEBUG=false
SECRET_KEY=<generate-strong-key>
JWT_SECRET_KEY=<generate-strong-key>

# Database
DATABASE_URL=postgresql://user:pass@host:5432/dbname

# Redis
REDIS_URL=redis://:password@host:6379/0

# Security
SESSION_COOKIE_SECURE=true
JWT_COOKIE_SECURE=true
```

### Resource Limits

Default resource allocation:

| Component | CPU Request | CPU Limit | Memory Request | Memory Limit |
|-----------|-------------|-----------|----------------|--------------|
| App       | 250m        | 1000m     | 256Mi          | 1Gi          |
| PostgreSQL| 250m        | 1000m     | 256Mi          | 1Gi          |
| Redis     | 100m        | 500m      | 128Mi          | 512Mi        |

### Storage

Default storage allocation:

| Component      | Size | Access Mode     |
|----------------|------|-----------------|
| PostgreSQL     | 10Gi | ReadWriteOnce   |
| Redis          | 5Gi  | ReadWriteOnce   |
| App Logs       | 5Gi  | ReadWriteMany   |
| App Uploads    | 20Gi | ReadWriteMany   |

## Documentation

Detailed guides are available in `docs/deployment/`:

- **[DOCKER.md](docs/deployment/DOCKER.md)** - Complete Docker deployment guide
- **[KUBERNETES.md](docs/deployment/KUBERNETES.md)** - Kubernetes deployment guide
- **[PRODUCTION_CHECKLIST.md](docs/deployment/PRODUCTION_CHECKLIST.md)** - Pre-deployment checklist

## Security

### Best Practices Implemented

1. Non-root containers
2. Read-only root filesystem (where possible)
3. Network policies for isolation
4. Secrets encrypted at rest
5. TLS/HTTPS enforced
6. RBAC configured
7. Security headers set
8. Rate limiting enabled
9. CSRF protection enabled
10. Regular security scanning

### Security Checklist

- [ ] All secrets are generated (not defaults)
- [ ] TLS certificates are valid
- [ ] Network policies are applied
- [ ] RBAC is configured
- [ ] Images are scanned for vulnerabilities
- [ ] Debug mode is disabled
- [ ] Strong passwords are set
- [ ] HTTPS is enforced

## Monitoring

### Health Checks

```bash
# Docker
curl http://localhost:5000/health

# Kubernetes
kubectl get pods -n spendly
kubectl logs -n spendly -l app.kubernetes.io/component=application
```

### Metrics

```bash
# Application metrics
curl http://localhost:5000/metrics

# Kubernetes metrics
kubectl top pods -n spendly
kubectl get hpa -n spendly
```

## Troubleshooting

### Common Issues

**Container won't start:**
```bash
docker-compose logs web
kubectl describe pod -n spendly <pod-name>
```

**Database connection failed:**
```bash
docker-compose exec web psql $DATABASE_URL
kubectl exec -n spendly <pod-name> -- psql $DATABASE_URL
```

**Port already in use:**
```bash
# Change port in docker-compose.yml or .env
APP_PORT=8000
```

## Support

For detailed information, see:
- [Docker Guide](docs/deployment/DOCKER.md)
- [Kubernetes Guide](docs/deployment/KUBERNETES.md)
- [Production Checklist](docs/deployment/PRODUCTION_CHECKLIST.md)

For issues:
- GitHub Issues: https://github.com/yourusername/spendly/issues
- Documentation: https://docs.spendly.example.com

## License

MIT License - See LICENSE file for details

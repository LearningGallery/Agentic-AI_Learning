# Docker Deployment Guide for Spendly

This guide covers building and running the Spendly application using Docker and Docker Compose.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Building the Docker Image](#building-the-docker-image)
- [Running with Docker Compose](#running-with-docker-compose)
- [Production Deployment](#production-deployment)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)

## Prerequisites

- Docker 20.10 or higher
- Docker Compose 2.0 or higher
- At least 2GB of available RAM
- 10GB of available disk space

### Installation

**macOS:**
```bash
brew install docker docker-compose
```

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install docker.io docker-compose-v2
```

**Verify Installation:**
```bash
docker --version
docker-compose --version
```

## Quick Start

1. **Clone the repository:**
```bash
git clone https://github.com/yourusername/spendly.git
cd spendly
```

2. **Create environment file:**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start the application:**
```bash
docker-compose up -d
```

4. **Access the application:**
```
http://localhost:5000
```

5. **Check logs:**
```bash
docker-compose logs -f web
```

## Building the Docker Image

### Local Build

```bash
# Build the image
docker build -t spendly/app:latest .

# Build with specific tag
docker build -t spendly/app:1.0.0 .

# Build without cache (clean build)
docker build --no-cache -t spendly/app:latest .
```

### Multi-platform Build

```bash
# Build for multiple platforms
docker buildx build --platform linux/amd64,linux/arm64 -t spendly/app:latest .
```

### Image Size Optimization

The Dockerfile uses multi-stage builds to minimize image size:
- Target size: < 150MB
- Production dependencies only
- No dev/test tools

Verify image size:
```bash
docker images spendly/app
```

## Running with Docker Compose

### Development Environment

```bash
# Start all services in background
docker-compose up -d

# Start with logs in foreground
docker-compose up

# Start specific service
docker-compose up web

# Rebuild and start
docker-compose up --build
```

### Services

The development stack includes:

1. **web** - Flask application (port 5000)
2. **postgres** - PostgreSQL database (port 5432)
3. **redis** - Redis cache (port 6379)

### Common Commands

```bash
# View running containers
docker-compose ps

# View logs
docker-compose logs -f [service-name]

# Execute command in container
docker-compose exec web flask shell

# Stop services
docker-compose stop

# Stop and remove containers
docker-compose down

# Stop and remove volumes (WARNING: deletes data)
docker-compose down -v

# Restart service
docker-compose restart web
```

## Production Deployment

### Using Production Compose File

```bash
# Start with production configuration
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Production Checklist

1. **Set secure environment variables:**
```bash
# Generate secure keys
python -c "import secrets; print(secrets.token_hex(32))"

# Set in .env
SECRET_KEY=<generated-key>
JWT_SECRET_KEY=<generated-key>
POSTGRES_PASSWORD=<strong-password>
REDIS_PASSWORD=<strong-password>
```

2. **Disable debug mode:**
```bash
FLASK_ENV=production
DEBUG=false
```

3. **Configure database:**
```bash
DATABASE_URL=postgresql://user:password@host:5432/dbname
```

4. **Set up SSL/TLS:**
- Use reverse proxy (NGINX, Traefik)
- Configure SSL certificates
- Enable HTTPS redirects

5. **Configure monitoring:**
```bash
SENTRY_DSN=<your-sentry-dsn>
PROMETHEUS_ENABLED=true
```

### Health Checks

The container includes built-in health checks:

```bash
# Check container health
docker inspect --format='{{.State.Health.Status}}' spendly-web

# View health check logs
docker inspect --format='{{range .State.Health.Log}}{{.Output}}{{end}}' spendly-web
```

Health check endpoint: `http://localhost:5000/health`

## Configuration

### Environment Variables

Key configuration options in `.env`:

```bash
# Application
FLASK_ENV=development
DEBUG=true
SECRET_KEY=your-secret-key
PORT=5000

# Database
DATABASE_URL=postgresql://user:pass@postgres:5432/spendly

# Redis
REDIS_URL=redis://:password@redis:6379/0

# Security
SESSION_COOKIE_SECURE=false  # true in production
JWT_SECRET_KEY=your-jwt-secret

# Logging
LOG_LEVEL=DEBUG  # INFO in production

# Feature Flags
ENABLE_REGISTRATION=true
```

### Volumes

Persistent data storage:

```yaml
volumes:
  postgres_data:    # Database files
  redis_data:       # Redis persistence
  app_logs:         # Application logs
  app_uploads:      # User uploads
```

View volumes:
```bash
docker volume ls
docker volume inspect spendly_postgres_data
```

Backup volumes:
```bash
# Backup PostgreSQL
docker-compose exec postgres pg_dump -U spendly spendly > backup.sql

# Backup Redis
docker-compose exec redis redis-cli --rdb /data/dump.rdb
```

### Networking

Docker Compose creates an isolated network (`spendly-network`):

```bash
# Inspect network
docker network inspect spendly_spendly-network

# Connect external container
docker network connect spendly_spendly-network <container-name>
```

## Troubleshooting

### Container Won't Start

```bash
# Check container logs
docker-compose logs web

# Check container status
docker-compose ps

# Inspect container
docker inspect spendly-web
```

### Database Connection Issues

```bash
# Check PostgreSQL logs
docker-compose logs postgres

# Test connection from web container
docker-compose exec web psql $DATABASE_URL

# Verify database is ready
docker-compose exec postgres pg_isready -U spendly
```

### Permission Issues

```bash
# Check file permissions
docker-compose exec web ls -la /app

# Fix ownership (if needed)
docker-compose exec --user root web chown -R spendly:spendly /app/logs /app/uploads
```

### Port Conflicts

If port 5000 is already in use:

```bash
# Change port in docker-compose.yml
ports:
  - "8000:5000"  # Host:Container

# Or set in .env
APP_PORT=8000
```

### Out of Memory

```bash
# Check Docker memory
docker stats

# Increase memory limit in docker-compose.yml
deploy:
  resources:
    limits:
      memory: 2G
```

### Clean Reset

```bash
# Stop and remove everything (WARNING: deletes all data)
docker-compose down -v --remove-orphans

# Remove images
docker rmi spendly/app:latest

# Rebuild from scratch
docker-compose build --no-cache
docker-compose up -d
```

### Debug Mode

Run container interactively:

```bash
# Override entrypoint
docker-compose run --rm --entrypoint bash web

# Run with debug shell
docker-compose exec web bash
```

## Performance Optimization

### Gunicorn Configuration

The production image uses Gunicorn with optimized settings:

```python
workers = 4  # 2 * CPU cores
worker_class = "sync"
worker_tmp_dir = "/dev/shm"  # Use RAM for faster I/O
timeout = 60
graceful_timeout = 30
```

Adjust in Dockerfile CMD or set via environment:

```bash
GUNICORN_WORKERS=8
GUNICORN_TIMEOUT=120
```

### Resource Limits

Set appropriate limits in `docker-compose.prod.yml`:

```yaml
deploy:
  resources:
    limits:
      cpus: '1.0'
      memory: 1G
    reservations:
      cpus: '0.5'
      memory: 512M
```

## Security Best Practices

1. **Non-root user**: Container runs as user `spendly` (UID 1001)
2. **Read-only filesystem**: Where possible
3. **No privilege escalation**: Disabled
4. **Secrets management**: Use Docker secrets or env files (never commit)
5. **Network isolation**: Services on private network
6. **Regular updates**: Keep base images updated

```bash
# Scan for vulnerabilities
docker scan spendly/app:latest

# Update base images
docker-compose pull
docker-compose build --no-cache
```

## Next Steps

- Deploy to Kubernetes: See [KUBERNETES.md](./KUBERNETES.md)
- Production checklist: See [PRODUCTION_CHECKLIST.md](./PRODUCTION_CHECKLIST.md)
- Monitoring setup: Configure Prometheus and Grafana
- Backup strategy: Set up automated backups

## Support

For issues and questions:
- GitHub Issues: https://github.com/yourusername/spendly/issues
- Documentation: https://docs.spendly.example.com

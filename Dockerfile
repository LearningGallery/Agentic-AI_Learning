# Multi-stage Dockerfile for Spendly Flask Application
# Target size: <150MB

# ============================================================================
# Stage 1: Build dependencies
# ============================================================================
FROM python:3.11-slim AS builder

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    postgresql-client \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements and install Python dependencies
COPY requirements.txt .

# Install production dependencies only (exclude dev/test tools)
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ============================================================================
# Stage 2: Production runtime
# ============================================================================
FROM python:3.11-slim

# Metadata
LABEL maintainer="spendly-team@example.com"
LABEL version="1.0.0"
LABEL description="Spendly Expense Tracker - Production Flask Application"

# Install runtime dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd -r spendly && useradd -r -g spendly -u 1001 spendly

# Set working directory
WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY --chown=spendly:spendly app.py .
COPY --chown=spendly:spendly config.py .
COPY --chown=spendly:spendly exceptions.py .
COPY --chown=spendly:spendly health.py .
COPY --chown=spendly:spendly logging_config.py .
COPY --chown=spendly:spendly database/ ./database/
COPY --chown=spendly:spendly templates/ ./templates/
COPY --chown=spendly:spendly static/ ./static/
COPY --chown=spendly:spendly blueprints/ ./blueprints/
COPY --chown=spendly:spendly models/ ./models/
COPY --chown=spendly:spendly extensions.py .
COPY --chown=spendly:spendly migrations/ ./migrations/

# Create directories for logs and uploads
RUN mkdir -p /app/logs /app/uploads && \
    chown -R spendly:spendly /app/logs /app/uploads

# Switch to non-root user
USER spendly

# Environment variables (override in deployment)
ENV FLASK_APP=app.py
ENV FLASK_ENV=production
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PORT=5000

# Expose application port
EXPOSE 5000

# Health check - checks if app responds on /health endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Run gunicorn with 4 workers
# - bind to 0.0.0.0:5000
# - 4 worker processes (2 * CPU cores for I/O bound apps)
# - worker class: sync (default, suitable for Flask)
# - access logs to stdout for container logging
# - error logs to stderr
CMD ["gunicorn", \
     "--bind", "0.0.0.0:5000", \
     "--workers", "4", \
     "--worker-class", "sync", \
     "--worker-tmp-dir", "/dev/shm", \
     "--timeout", "60", \
     "--graceful-timeout", "30", \
     "--keep-alive", "5", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "--log-level", "info", \
     "app:app"]

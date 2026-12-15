# syntax=docker/dockerfile:1
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PATH=/usr/local/bin:$PATH

WORKDIR /app

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libpq-dev \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies first (better layer caching)
COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy app
COPY . .

# Expose port (default; override with $PORT)
EXPOSE 8080

# Create non-root user
RUN useradd -m appuser && chown -R appuser:appuser /app
# /data must be writable by appuser or SQLite can't open its DB file
RUN mkdir -p /data && chown appuser:appuser /data
USER appuser

# Default envs (can be overridden)
# SECRET_KEY is intentionally NOT defaulted: app.py fails fast unless you set a real one
ENV FLASK_ENV=production \
    DATABASE_URL=sqlite:////data/ai_tools_hub.db

# Persist application data (SQLite DB lives here)
VOLUME ["/data"]

# Run with gunicorn ($PORT is what free platforms like Render inject; defaults to 8080 locally)
# Single worker on purpose: every worker import creates the schema/seed, so concurrent workers
# race and duplicate rows. gevent's worker-connections covers concurrency for a demo.
CMD gunicorn -w ${WEB_CONCURRENCY:-1} --worker-class gevent --worker-connections 1000 \
    -b 0.0.0.0:${PORT:-8080} --access-logfile - app:app



# syntax=docker/dockerfile:1
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PATH=/usr/local/bin:$PATH \
    HF_HOME=/app/models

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

# Bake the catalogue AND its vector index into the image: free tiers give no persistent
# disk, so a fresh container would otherwise start with 16 sample tools and nothing to
# search semantically. The embedding model is downloaded here too, so the running
# container never fetches it.
RUN mkdir -p /app/instance && \
    python import_catalogue.py --db sqlite:////app/instance/ai_tools_hub.db --quiet && \
    python build_vectors.py --db sqlite:////app/instance/ai_tools_hub.db

# Expose port (default; override with $PORT)
EXPOSE 8080

# Create non-root user
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

# Default envs (can be overridden). Point DATABASE_URL at Postgres for persistence.
# SECRET_KEY is intentionally NOT defaulted: app.py fails fast unless you set a real one
ENV FLASK_ENV=production \
    DATABASE_URL=sqlite:////app/instance/ai_tools_hub.db

# Run with gunicorn ($PORT is what free platforms like Render inject; defaults to 8080 locally)
# Single worker on purpose: every worker import creates the schema/seed, so concurrent workers
# race and duplicate rows. gevent's worker-connections covers concurrency for a demo.
CMD gunicorn -w ${WEB_CONCURRENCY:-1} --worker-class gevent --worker-connections 1000 \
    -b 0.0.0.0:${PORT:-8080} --access-logfile - app:app



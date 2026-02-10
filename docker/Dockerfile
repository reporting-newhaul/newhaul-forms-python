# =============================================================================
# Form Builder - Production Dockerfile
# Updated: 2026-02-09
# Changes:
# - Install gosu for secure privilege dropping in entrypoint
# - Removed USER directive so entrypoint runs as root to fix volume permissions
# - Entrypoint now fixes permissions on mounted volumes then drops to formbuilder
# =============================================================================

# Stage 1: Build stage
FROM python:3.12-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Stage 2: Production stage
FROM python:3.12-slim AS production

# Create non-root user
RUN groupadd -r formbuilder && useradd -r -g formbuilder formbuilder

WORKDIR /app

# Install runtime dependencies + gosu for privilege dropping
RUN apt-get update && apt-get install -y \
    default-libmysqlclient-dev \
    gosu \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean \
    && gosu nobody true

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY backend/ /app/

# Copy entrypoint script
COPY docker/entrypoint.sh /app/entrypoint.sh

# Create necessary directories and set permissions
RUN mkdir -p /app/static /app/media /app/logs && \
    chmod +x /app/entrypoint.sh && \
    chown -R formbuilder:formbuilder /app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=formbuilder.settings.production

# NOTE: No USER directive here — entrypoint runs as root to fix
# volume permissions, then drops to formbuilder via gosu

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health/')" || exit 1

# Run entrypoint script (handles permissions, migrations, collectstatic, and starts gunicorn)
ENTRYPOINT ["/app/entrypoint.sh"]

# =============================================================================
# Form Builder - Dockerfile
# Created: 2025-12-07
# Description: Production Docker image for the Form Builder application
# =============================================================================

# Use Python 3.12 slim image
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    # MySQL client libraries
    default-libmysqlclient-dev \
    pkg-config \
    # Build tools
    gcc \
    g++ \
    # For python-magic
    libmagic1 \
    # For Pillow
    libjpeg-dev \
    zlib1g-dev \
    libpng-dev \
    # Cleanup
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Create non-root user
RUN groupadd --gid 1000 formbuilder \
    && useradd --uid 1000 --gid 1000 --shell /bin/bash --create-home formbuilder

# Install Python dependencies
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/ /app/

# Create directories for uploads and static files
RUN mkdir -p /app/staticfiles /app/uploads \
    && chown -R formbuilder:formbuilder /app

# Switch to non-root user
USER formbuilder

# Collect static files
RUN python manage.py collectstatic --noinput --settings=formbuilder.settings.production || true

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health/')" || exit 1

# Run gunicorn
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "4", "--threads", "2", "--worker-class", "gthread", "--timeout", "120", "--access-logfile", "-", "--error-logfile", "-", "formbuilder.wsgi:application"]

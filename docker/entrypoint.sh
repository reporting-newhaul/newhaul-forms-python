#!/bin/bash
# =============================================================================
# Form Builder - Docker Entrypoint Script
# Updated: 2026-02-09
# Changes:
# - Fix ownership on mounted volumes (media/static/logs) before starting app
# - Use gosu to drop from root to formbuilder for gunicorn
# =============================================================================

set -e

echo "=========================================="
echo "Form Builder - Starting Application"
echo "=========================================="
echo ""

# --------------------------------------------------------
# Fix volume permissions (runs as root before privilege drop)
# Docker named volumes are created as root:root, but the app
# runs as formbuilder — fix ownership on every startup.
# --------------------------------------------------------
echo "Fixing volume permissions..."
chown -R formbuilder:formbuilder /app/media /app/static /app/logs 2>/dev/null || true
echo "✓ Volume permissions fixed"
echo ""

# Wait for database to be ready
echo "Waiting for database connection..."
gosu formbuilder python << END
import sys
import time
import MySQLdb
from os import environ

max_retries = 30
retry_interval = 2

for i in range(max_retries):
    try:
        conn = MySQLdb.connect(
            host=environ.get('DB_HOST', 'localhost'),
            user=environ.get('DB_USER', 'root'),
            password=environ.get('DB_PASSWORD', ''),
            port=int(environ.get('DB_PORT', '3306')),
            connect_timeout=5
        )
        conn.close()
        print(f"✓ Database connected successfully")
        sys.exit(0)
    except Exception as e:
        if i < max_retries - 1:
            print(f"Database not ready (attempt {i+1}/{max_retries}), waiting {retry_interval}s...")
            time.sleep(retry_interval)
        else:
            print(f"✗ Failed to connect to database after {max_retries} attempts")
            print(f"Error: {e}")
            sys.exit(1)
END

echo ""

# Run database migrations
echo "Running database migrations..."
gosu formbuilder python manage.py migrate --noinput
echo "✓ Migrations completed"
echo ""

# Collect static files
echo "Collecting static files..."
gosu formbuilder python manage.py collectstatic --noinput
echo "✓ Static files collected"
echo ""

# Create cache table if it doesn't exist
echo "Setting up cache table..."
gosu formbuilder python manage.py createcachetable 2>/dev/null || true
echo "✓ Cache table ready"
echo ""

echo "=========================================="
echo "✓ Initialization Complete"
echo "=========================================="
echo ""
echo "Starting Gunicorn server as formbuilder..."
echo ""

# Start gunicorn as formbuilder (drop privileges permanently)
exec gosu formbuilder gunicorn \
    --bind 0.0.0.0:8000 \
    --workers 4 \
    --threads 2 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - \
    --log-level info \
    formbuilder.wsgi:application

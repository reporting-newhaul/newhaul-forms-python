#!/bin/bash
# =============================================================================
# Form Builder - Docker Entrypoint Script
# Created: 2026-01-12
# Description: Initializes the application on container startup
# =============================================================================

set -e

echo "=========================================="
echo "Form Builder - Starting Application"
echo "=========================================="
echo ""

# Wait for database to be ready
echo "Waiting for database connection..."
python << END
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
python manage.py migrate --noinput
echo "✓ Migrations completed"
echo ""

# Collect static files (don't clear - would fail on permission)
echo "Collecting static files..."
python manage.py collectstatic --noinput
echo "✓ Static files collected"
echo ""

# Create cache table if it doesn't exist
echo "Setting up cache table..."
python manage.py createcachetable 2>/dev/null || true
echo "✓ Cache table ready"
echo ""

echo "=========================================="
echo "✓ Initialization Complete"
echo "=========================================="
echo ""
echo "Starting Gunicorn server..."
echo ""

# Start gunicorn
exec gunicorn \
    --bind 0.0.0.0:8000 \
    --workers 4 \
    --threads 2 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - \
    --log-level info \
    formbuilder.wsgi:application

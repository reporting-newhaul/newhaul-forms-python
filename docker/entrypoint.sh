#!/bin/bash
# =============================================================================
# Form Builder - Docker Entrypoint Script
# Updated: 2026-02-10
# Changes:
# - Added safe migration: fake settings.0008 if email_templates table already exists (2026-02-10)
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

# Fix out-of-sync migrations (table exists but migration not recorded)
echo "Checking migration state..."
gosu formbuilder python << 'END'
import MySQLdb
from os import environ

try:
    conn = MySQLdb.connect(
        host=environ.get('DB_HOST', 'localhost'),
        user=environ.get('DB_USER', 'root'),
        password=environ.get('DB_PASSWORD', ''),
        port=int(environ.get('DB_PORT', '3306')),
        database=environ.get('DB_NAME', 'form-builder'),
        connect_timeout=5
    )
    cursor = conn.cursor()

    # List of migrations to fake if the table already exists
    # Format: (app_label, migration_name, table_name)
    fix_list = [
        ('settings', '0008_add_email_template', 'email_templates'),
    ]

    for app, migration, table in fix_list:
        # Check if migration is already recorded
        cursor.execute(
            "SELECT 1 FROM django_migrations WHERE app=%s AND name=%s",
            (app, migration)
        )
        if cursor.fetchone():
            continue  # Already applied, skip

        # Check if the table exists in the database
        cursor.execute("SHOW TABLES LIKE %s", (table,))
        if cursor.fetchone():
            # Table exists but migration not recorded — fake it
            cursor.execute(
                "INSERT INTO django_migrations (app, name, applied) VALUES (%s, %s, NOW())",
                (app, migration)
            )
            conn.commit()
            print(f"  Faked {app}.{migration} (table '{table}' already exists)")
        # else: table doesn't exist, let migrate create it normally

    cursor.close()
    conn.close()
    print("✓ Migration state checked")
except Exception as e:
    print(f"  Migration state check skipped: {e}")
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

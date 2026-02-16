#!/bin/bash
# =============================================================================
# Form Builder - Docker Entrypoint Script
# Updated: 2026-02-16
# Changes:
# - Fix email_templates missing created_by_id column before migrate (2026-02-16)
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

    # ----------------------------------------------------------------
    # 1) Fake migrations when the table already exists but migration
    #    is not recorded (prevents "table already exists" errors)
    # Format: (app_label, migration_name, table_name)
    # ----------------------------------------------------------------
    fake_if_table_exists = [
        ('settings', '0008_add_email_template', 'email_templates'),
    ]

    for app, migration, table in fake_if_table_exists:
        cursor.execute(
            "SELECT 1 FROM django_migrations WHERE app=%s AND name=%s",
            (app, migration)
        )
        if cursor.fetchone():
            continue
        cursor.execute("SHOW TABLES LIKE %s", (table,))
        if cursor.fetchone():
            cursor.execute(
                "INSERT INTO django_migrations (app, name, applied) VALUES (%s, %s, NOW())",
                (app, migration)
            )
            conn.commit()
            print(f"  Faked {app}.{migration} (table '{table}' already exists)")

    # ----------------------------------------------------------------
    # 2) Fake migrations when the DB change was already applied via
    #    raw SQL (prevents "column doesn't exist" errors on DROP)
    # Format: (app_label, migration_name, table_name, column_should_be_absent)
    # ----------------------------------------------------------------
    fake_if_column_absent = [
        ('database_actions', '0004_remove_databaseaction_execution_conditions',
         'database_actions', 'execution_conditions'),
    ]

    for app, migration, table, column in fake_if_column_absent:
        cursor.execute(
            "SELECT 1 FROM django_migrations WHERE app=%s AND name=%s",
            (app, migration)
        )
        if cursor.fetchone():
            continue
        cursor.execute("SHOW TABLES LIKE %s", (table,))
        if not cursor.fetchone():
            continue
        cursor.execute(
            "SELECT 1 FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND COLUMN_NAME=%s",
            (table, column)
        )
        if not cursor.fetchone():
            # Column already gone (dropped via raw SQL) — fake the migration
            cursor.execute(
                "INSERT INTO django_migrations (app, name, applied) VALUES (%s, %s, NOW())",
                (app, migration)
            )
            conn.commit()
            print(f"  Faked {app}.{migration} (column '{column}' already removed)")

    # ----------------------------------------------------------------
    # 3) Add missing columns on partially-created tables
    #    Use INT to match auth_user.id type (Django default PK)
    # Format: (table, column, alter_sql)
    # ----------------------------------------------------------------
    column_fixes = [
        ('email_templates', 'created_by_id',
         'ALTER TABLE email_templates ADD COLUMN created_by_id INT NULL'),
    ]

    for table, column, alter_sql in column_fixes:
        cursor.execute("SHOW TABLES LIKE %s", (table,))
        if not cursor.fetchone():
            continue
        cursor.execute(
            "SELECT 1 FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND COLUMN_NAME=%s",
            (table, column)
        )
        if not cursor.fetchone():
            cursor.execute(alter_sql)
            conn.commit()
            print(f"  Added missing column '{column}' to '{table}'")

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

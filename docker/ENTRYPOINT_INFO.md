# Docker Entrypoint - Auto Initialization
<!-- Created: 2026-01-12 -->

## Overview

The container now **automatically initializes** on startup using `entrypoint.sh`.

---

## What Happens on Container Start

### 1. Database Connection Check
- Waits up to 60 seconds for database to be ready
- Tests connection to MySQL before proceeding
- Exits with error if database is unreachable

### 2. Database Migrations
- Runs `python manage.py migrate --noinput`
- Creates/updates all database tables
- Safe to run multiple times (idempotent)

### 3. Static Files Collection
- Runs `python manage.py collectstatic --noinput --clear`
- Collects all static files to `/app/static/`
- Ensures nginx can serve them

### 4. Cache Table Setup
- Creates Django cache table if needed
- Used for session storage and caching

### 5. Gunicorn Start
- Starts the application server
- 4 workers, 2 threads each
- Listens on port 8000

---

## Startup Sequence

```
Container Start
     ↓
[Entrypoint Script]
     ↓
Wait for Database (max 60s)
     ↓
Run Migrations
     ↓
Collect Static Files
     ↓
Create Cache Table
     ↓
Start Gunicorn
     ↓
Application Ready
```

---

## Benefits

✅ **No Manual Steps** - Container is ready immediately  
✅ **Zero Downtime Updates** - Migrations run automatically  
✅ **Idempotent** - Safe to restart containers anytime  
✅ **Error Handling** - Fails fast if database is unavailable  
✅ **Logging** - Clear output of each initialization step  

---

## Startup Logs

Expected output when container starts:

```
==========================================
Form Builder - Starting Application
==========================================

Waiting for database connection...
✓ Database connected successfully

Running database migrations...
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, ...
Running migrations:
  No migrations to apply.
✓ Migrations completed

Collecting static files...
120 static files copied to '/app/static'.
✓ Static files collected

Setting up cache table...
✓ Cache table ready

==========================================
✓ Initialization Complete
==========================================

Starting Gunicorn server...

[2026-01-12 11:30:00 +0800] [1] [INFO] Starting gunicorn 21.2.0
[2026-01-12 11:30:00 +0800] [1] [INFO] Listening at: http://0.0.0.0:8000
[2026-01-12 11:30:00 +0800] [1] [INFO] Using worker: gthread
```

---

## Deploying Updated Image

### Step 1: Build New Image

```bash
cd c:\xampp\htdocs\form-builder

docker build -t cfardella/form-builder:v1.8 -f docker/Dockerfile .
docker push cfardella/form-builder:v1.8
```

### Step 2: Update on QNAP

```bash
ssh admin@10.187.128.17
cd /share/Container/form-builder/docker

# Update docker-compose.yml to use v1.8
# Then pull and restart

docker-compose pull
docker-compose up -d
```

### Step 3: Watch Initialization

```bash
docker logs -f form-builder
```

You should see the initialization sequence complete, then gunicorn start.

---

## Troubleshooting

### Container Keeps Restarting

**Check logs:**
```bash
docker logs form-builder --tail 100
```

**Common issues:**

1. **Database Connection Failed**
   - Verify `DB_HOST`, `DB_USER`, `DB_PASSWORD` are correct
   - Check database is running: `mysql -h 10.187.128.17 -u form-builder -p`
   - Verify network connectivity

2. **Migration Errors**
   - Check if database exists: `form-builder`
   - Verify user has permissions: `GRANT ALL ON form-builder.* TO 'form-builder'@'%'`
   - Review migration logs in container output

3. **Static Files Error**
   - Check `/app/static/` permissions
   - Verify volume mount: `/share/docker/form-builder/static`

### Manually Run Migrations

If needed, you can still run migrations manually:

```bash
docker exec form-builder python manage.py migrate
```

### Skip Migrations on Startup

If you need to debug without migrations:

```bash
# Override entrypoint temporarily
docker run -it --rm \
  --entrypoint /bin/bash \
  cfardella/form-builder:v1.8
```

---

## Files Modified

| File | Change |
|------|--------|
| `docker/Dockerfile` | Added `COPY docker/entrypoint.sh` and `ENTRYPOINT` |
| `docker/entrypoint.sh` | New initialization script |
| `docker/docker-compose.yml` | Update to use new image version |

---

## Comparison: Before vs After

### Before (Manual)

```bash
# Deploy containers
docker-compose up -d

# Wait for startup
sleep 10

# Run migrations manually
docker exec form-builder python manage.py migrate

# Collect static files manually
docker exec form-builder python manage.py collectstatic --noinput

# Application ready
```

### After (Automatic)

```bash
# Deploy containers
docker-compose up -d

# Application ready automatically!
```

---

## Environment Variables Used

The entrypoint script uses these environment variables:

- `DB_HOST` - Database hostname
- `DB_USER` - Database username  
- `DB_PASSWORD` - Database password
- `DB_PORT` - Database port (default: 3306)

These are already configured in `docker-compose.yml`.

---

## Health Check

Health check now waits **40 seconds** (`start-period=40s`) to allow time for:
- Database connection (max 60s)
- Migrations (varies)
- Static files collection (~5s)
- Gunicorn startup (~5s)

---

## Next Steps

1. **Build the new image** with entrypoint script
2. **Push to Docker Hub** (cfardella/form-builder:v1.8)
3. **Update docker-compose.yml** to use v1.8
4. **Deploy on QNAP** with `docker-compose up -d`
5. **Watch logs** to verify initialization

---

**Created:** 2026-01-12  
**Container Version:** v1.8+  
**Status:** ✅ Ready for deployment

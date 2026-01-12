# QNAP Deployment Fix
<!-- Created: 2026-01-12 -->
<!-- Description: Fix for nginx container startup error on QNAP -->

## Error Encountered

```
Failed to start container "formbuilder-nginx". Error message: 
error mounting "/share/.../nginx/nginx.conf" to rootfs at "/etc/nginx/nginx.conf": 
not a directory: Are you trying to mount a directory onto a file (or vice-versa)?
```

---

## Root Causes

1. **Missing nginx config files** - The nginx configuration files weren't present on QNAP
2. **Wrong upstream address** - Using `app:8000` doesn't work with `network_mode: host`

---

## Fixes Applied

### 1. Updated `docker/nginx/nginx.conf`

Changed upstream to use `localhost:8000` for host networking:

```nginx
# Upstream for Django app (using localhost with network_mode: host)
upstream django {
    server localhost:8000;
    keepalive 32;
}
```

### 2. Created Deployment Script

**New file:** `docker/deploy-to-qnap.sh`

Automates:
- Creating directories on QNAP
- Copying config files (docker-compose, nginx, etc.)
- Setting up volumes
- Pulling images
- Starting containers
- Running migrations
- Collecting static files

---

## Manual Deployment Steps

### Option 1: Use Deployment Script (Recommended)

```bash
# From your local machine (Windows/development)
cd c:\xampp\htdocs\form-builder

# Make script executable (if on Linux/Mac, or use Git Bash on Windows)
chmod +x docker/deploy-to-qnap.sh

# Run deployment
./docker/deploy-to-qnap.sh
```

### Option 2: Manual Steps

#### Step 1: Copy Files to QNAP

```bash
# From Windows PowerShell or CMD
cd c:\xampp\htdocs\form-builder

# Using SCP (requires SSH client)
scp -r docker admin@10.187.128.17:/share/Container/form-builder/

# Or use WinSCP, FileZilla, or QNAP File Station
```

#### Step 2: SSH into QNAP

```bash
ssh admin@10.187.128.17
```

#### Step 3: Setup Volumes

```bash
cd /share/Container/form-builder/docker
chmod +x setup-volumes.sh
./setup-volumes.sh
```

#### Step 4: Deploy

```bash
cd /share/Container/form-builder/docker

# Pull the image
docker-compose pull

# Start containers
docker-compose up -d

# Check status
docker-compose ps
```

#### Step 5: Initialize Application

```bash
# Run migrations
docker-compose exec app python manage.py migrate

# Collect static files
docker-compose exec app python manage.py collectstatic --noinput

# Create superuser (optional)
docker-compose exec app python manage.py createsuperuser
```

---

## Directory Structure on QNAP

```
/share/Container/form-builder/
├── docker/
│   ├── docker-compose.yml
│   ├── Dockerfile
│   ├── .env
│   ├── setup-volumes.sh
│   └── nginx/
│       ├── nginx.conf         ← CRITICAL: Must exist
│       ├── conf.d/
│       │   └── default.conf   ← CRITICAL: Must exist
│       └── ssl/               ← For HTTPS certificates
│
/share/docker/form-builder/     ← Volume mount points
├── static/
├── media/
├── logs/
└── redis/
```

---

## Verification

### Check Container Status

```bash
ssh admin@10.187.128.17
cd /share/Container/form-builder/docker
docker-compose ps
```

**Expected output:**
```
NAME                IMAGE                         STATUS
form-builder        cfardella/form-builder:v1.1   Up (healthy)
formbuilder-nginx   nginx:1.25-alpine             Up (healthy)
formbuilder-redis   redis:7-alpine                Up (healthy)
```

### Check Logs

```bash
# All services
docker-compose logs

# Specific service
docker-compose logs app
docker-compose logs nginx
docker-compose logs redis

# Follow logs
docker-compose logs -f
```

### Test Application

```bash
# Health check
curl http://10.187.128.17/health/

# Should return: {"status": "healthy"}

# Access from browser
http://10.187.128.17
```

---

## Common Issues

### Issue 1: "nginx.conf not found"

**Solution:** Ensure nginx config files are copied to QNAP

```bash
# Check files exist
ssh admin@10.187.128.17 "ls -la /share/Container/form-builder/docker/nginx/"

# Should show:
# nginx.conf
# conf.d/
```

### Issue 2: "Permission denied"

**Solution:** Fix file permissions

```bash
ssh admin@10.187.128.17
chmod -R 755 /share/Container/form-builder/docker/
chmod -R 755 /share/docker/form-builder/
```

### Issue 3: "Connection refused to localhost:8000"

**Solution:** Check app container is running

```bash
docker-compose ps app
docker-compose logs app

# Restart if needed
docker-compose restart app
```

### Issue 4: "502 Bad Gateway"

**Causes:**
- App container not fully started (wait 30-60 seconds)
- App crashed (check logs: `docker-compose logs app`)
- Database connection failed (check DB_HOST, credentials)

**Solution:**

```bash
# Check app health
docker-compose exec app python manage.py check

# Check database connection
docker-compose exec app python manage.py dbshell

# Restart app
docker-compose restart app
```

---

## Updating Deployment

### Update Application Code

```bash
# From local machine, rebuild and push image
cd c:\xampp\htdocs\form-builder
docker build -t cfardella/form-builder:v1.2 -f docker/Dockerfile .
docker push cfardella/form-builder:v1.2

# Update docker-compose.yml to use new version
# Then on QNAP:
ssh admin@10.187.128.17
cd /share/Container/form-builder/docker
docker-compose pull
docker-compose up -d
docker-compose exec app python manage.py migrate
docker-compose exec app python manage.py collectstatic --noinput
```

### Update Nginx Configuration

```bash
# From local machine
scp docker/nginx/nginx.conf admin@10.187.128.17:/share/Container/form-builder/docker/nginx/

# On QNAP
ssh admin@10.187.128.17
cd /share/Container/form-builder/docker
docker-compose restart nginx
```

---

## Key Changes Summary

| File | Change | Reason |
|------|--------|--------|
| `docker/nginx/nginx.conf` | `server localhost:8000` | Host networking requires localhost |
| `docker/deploy-to-qnap.sh` | New deployment script | Automate file copy and deployment |
| Project structure | Copy to QNAP | Nginx needs config files locally |

---

## Quick Command Reference

```bash
# Deploy from scratch
./docker/deploy-to-qnap.sh

# View logs
ssh admin@10.187.128.17 'cd /share/Container/form-builder/docker && docker-compose logs -f'

# Restart services
ssh admin@10.187.128.17 'cd /share/Container/form-builder/docker && docker-compose restart'

# Stop services
ssh admin@10.187.128.17 'cd /share/Container/form-builder/docker && docker-compose down'

# Shell access
ssh admin@10.187.128.17 'cd /share/Container/form-builder/docker && docker-compose exec app bash'

# Update and restart
ssh admin@10.187.128.17 'cd /share/Container/form-builder/docker && docker-compose pull && docker-compose up -d'
```

---

**Status:** ✅ Fixed  
**Updated:** 2026-01-12  
**Next:** Deploy using `deploy-to-qnap.sh` or manual steps above

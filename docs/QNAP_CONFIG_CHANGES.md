# QNAP NAS Configuration - Changes Summary
<!-- Created: 2026-01-12 -->
<!-- Description: Summary of changes for QNAP Container Station deployment -->

## ✅ Configuration Updated for QNAP NAS

Your Docker setup is now configured for **QNAP Container Station** with on-premises database connection.

---

## Critical Changes Made

### 1. Network Mode: HOST ⚡

**Why Critical:**
- QNAP NAS needs direct network access to reach on-premises MySQL database
- Eliminates Docker network isolation issues
- Enables container to access LAN resources at `10.187.128.17`

**Changes:**
```yaml
# docker-compose.yml
services:
  app:
    network_mode: host  # CRITICAL for QNAP → on-prem DB access
  
  nginx:
    network_mode: host  # CRITICAL for QNAP → same network as app
```

---

### 2. Database Configuration 💾

**Your On-Premises Database:**
```env
DB_HOST=10.187.128.17
DB_PORT=3306
DB_NAME=newhaul-corporate
DB_USER=gemma.kelly
DB_PASSWORD=Sidney24!
```

**Files Updated:**
- ✅ `docker-compose.yml` - Removed custom networks
- ✅ `docker/.env.example` - Updated with QNAP credentials
- ✅ `backend/.env` - Updated with your database config
- ✅ `docker/.env.qnap` - Created QNAP-specific template

---

### 3. Timezone Configuration 🌏

```yaml
environment:
  - TZ=Australia/Perth
```

All containers now use **Australia/Perth** timezone.

---

## docker-compose.yml Key Changes

### BEFORE (Standard Docker)
```yaml
services:
  app:
    networks:
      - formbuilder-network
    depends_on:
      db:
        condition: service_healthy
  
  db:
    image: mysql:8.0
    # Local MySQL container
  
  nginx:
    networks:
      - formbuilder-network
    ports:
      - "80:80"

networks:
  formbuilder-network:
    driver: bridge
```

### AFTER (QNAP NAS)
```yaml
services:
  app:
    network_mode: host
    environment:
      - TZ=Australia/Perth
      - DB_HOST=10.187.128.17
    # No networks (using host network)
  
  # No db service (using external MySQL)
  
  nginx:
    network_mode: host
    environment:
      - TZ=Australia/Perth
    # No port mapping (host network)

# No custom networks (host mode)
```

---

## Container Architecture

### Services Running

| Service | Container | Network | Purpose |
|---------|-----------|---------|---------|
| **app** | formbuilder-app | host | Django application |
| **nginx** | formbuilder-nginx | host | Web server |
| **redis** | formbuilder-redis | bridge | Cache (exposed on 6379) |

**Total Containers:** 3 (no local MySQL)

### Network Flow

```
Internet/LAN
    ↓
QNAP NAS (10.187.128.17)
    ↓
Nginx (host network) → Port 80/443
    ↓
Django App (host network) → Port 8000
    ↓
MySQL (on-premises) → 10.187.128.17:3306
    ↓
Redis (localhost) → 127.0.0.1:6379
```

---

## Deployment on QNAP

### Quick Start

```bash
# 1. Copy to QNAP
scp -r form-builder admin@10.187.128.17:/share/Container/

# 2. SSH into QNAP
ssh admin@10.187.128.17

# 3. Navigate to project
cd /share/Container/form-builder/docker

# 4. Configure environment
cp .env.qnap .env
nano .env  # Generate and add SECRET_KEY & DATASOURCE_ENCRYPTION_KEY

# 5. Deploy
docker-compose up -d

# 6. Initialize
docker-compose exec app python manage.py migrate
docker-compose exec app python manage.py createsuperuser
docker-compose exec app python manage.py loaddata initial_themes

# 7. Access
# http://10.187.128.17/
```

---

## Database Verification

### Check Database Exists

```sql
-- From QNAP or any MySQL client
mysql -h 10.187.128.17 -u gemma.kelly -p

-- Should show newhaul-corporate
SHOW DATABASES;

-- Use database
USE `newhaul-corporate`;

-- Should be empty before migration
SHOW TABLES;
```

### Grant Permissions (If Needed)

```sql
GRANT ALL PRIVILEGES ON `newhaul-corporate`.* TO 'gemma.kelly'@'%' IDENTIFIED BY 'Sidney24!';
FLUSH PRIVILEGES;
```

---

## Required Environment Variables

### Must Generate Before Deployment

```bash
# Generate SECRET_KEY
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# Generate DATASOURCE_ENCRYPTION_KEY  
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Update in `docker/.env`:
```env
SECRET_KEY=<paste-generated-key>
DATASOURCE_ENCRYPTION_KEY=<paste-generated-fernet-key>
```

---

## Port Configuration

### Default (Host Network)

| Service | Port | Protocol | Access |
|---------|------|----------|--------|
| Nginx | 80 | HTTP | Web interface |
| Nginx | 443 | HTTPS | Secure web (if SSL configured) |
| Django | 8000 | HTTP | Internal only |
| Redis | 6379 | TCP | Localhost only |
| MySQL | 3306 | TCP | 10.187.128.17 |

### If Port 80 is Taken

Edit `docker/.env`:
```env
HTTP_PORT=8080  # Use alternative port
HTTPS_PORT=8443
```

Access at: `http://10.187.128.17:8080`

---

## What's Different from Standard Deployment

| Feature | Standard | QNAP NAS |
|---------|----------|----------|
| **Network Mode** | Bridge | **Host** |
| **MySQL** | Container | **External (10.187.128.17)** |
| **Network Isolation** | Yes | **No (direct LAN)** |
| **Port Mapping** | Required | **Not needed** |
| **Database Name** | `form-builder` | **`newhaul-corporate`** |
| **Timezone** | UTC | **Australia/Perth** |
| **Custom Networks** | Yes | **No** |

---

## Testing Checklist

After deployment, verify:

- ✅ Containers running: `docker-compose ps`
- ✅ Database connection: `docker-compose exec app python manage.py dbshell`
- ✅ Health check: `curl http://localhost/health/?full=1`
- ✅ Web access: `http://10.187.128.17/`
- ✅ Admin login: `http://10.187.128.17/admin/`
- ✅ Can create forms
- ✅ Can submit responses
- ✅ Email notifications work

---

## Troubleshooting

### Container Can't Reach Database

```bash
# Test from inside container
docker-compose exec app bash
apt-get update && apt-get install -y telnet default-mysql-client

# Test connection
telnet 10.187.128.17 3306
mysql -h 10.187.128.17 -u gemma.kelly -pSidney24! -e "SELECT 1;"
```

### Port 80 Already in Use

```bash
# Check what's using port 80
netstat -tulpn | grep :80

# Use alternative port
# Update .env: HTTP_PORT=8080
```

### Redis Connection Failed

```bash
# Check Redis is running
docker-compose ps redis

# Test Redis
docker-compose exec redis redis-cli ping
# Should return: PONG
```

---

## Backup Strategy

### Database Backup (External MySQL)

```bash
#!/bin/bash
# Backup script for QNAP

BACKUP_DIR="/share/Backups/form-builder"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR

# Backup database
mysqldump -h 10.187.128.17 -u gemma.kelly -pSidney24! newhaul-corporate \
  | gzip > $BACKUP_DIR/db_$DATE.sql.gz

# Keep last 30 days
find $BACKUP_DIR -name "db_*.sql.gz" -mtime +30 -delete

echo "Backup completed: $DATE"
```

Schedule in QNAP crontab:
```bash
crontab -e
# Add:
0 2 * * * /share/Container/scripts/backup-formbuilder.sh
```

---

## Documentation

### New Files Created

📄 **`docs/QNAP_NAS_DEPLOYMENT.md`** - Complete QNAP deployment guide  
📄 **`docker/.env.qnap`** - QNAP-specific environment template  
📄 **`docs/QNAP_CONFIG_CHANGES.md`** - This file (changes summary)

### Updated Files

📝 **`docker-compose.yml`** - Added network_mode: host, removed db service  
📝 **`docker/.env.example`** - Updated with QNAP credentials  
📝 **`backend/.env`** - Updated with your database config

---

## Quick Command Reference

```bash
# Deploy
docker-compose up -d

# View logs
docker-compose logs -f app

# Stop
docker-compose down

# Restart
docker-compose restart app

# Access shell
docker-compose exec app bash

# Run migrations
docker-compose exec app python manage.py migrate

# Create admin
docker-compose exec app python manage.py createsuperuser

# Check status
docker-compose ps
```

---

## Summary

**Configuration:** QNAP Container Station with on-premises database  
**Network Mode:** `host` (critical for LAN database access)  
**Database:** `newhaul-corporate` @ 10.187.128.17  
**User:** gemma.kelly  
**Timezone:** Australia/Perth  
**Services:** 3 containers (app, nginx, redis)  
**Status:** ✅ Ready for QNAP Deployment

---

**Updated:** 2026-01-12  
**Deployment Target:** QNAP NAS Container Station  
**Database:** On-premises MySQL (external)

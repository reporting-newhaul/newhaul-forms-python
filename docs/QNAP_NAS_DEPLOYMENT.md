# QNAP NAS Deployment Guide
<!-- Created: 2026-01-12 -->
<!-- Description: Deployment guide for Form Builder on QNAP Container Station with on-prem database -->

## Overview

This configuration deploys Form Builder on **QNAP Container Station** with connection to an existing on-premises MySQL database on your NAS.

**Key Configuration:**
- 🔧 Network Mode: `host` (critical for NAS → database connectivity)
- 🌏 Timezone: `Australia/Perth`
- 💾 Database: `newhaul-corporate` on 10.187.128.17
- 👤 Database User: `gemma.kelly`

---

## Architecture

```
┌─────────────────────────────────────────────┐
│           QNAP NAS (10.187.128.17)          │
│                                             │
│  ┌───────────────────────────────────────┐ │
│  │     MySQL Database (Port 3306)        │ │
│  │     Database: newhaul-corporate       │ │
│  │     User: gemma.kelly                 │ │
│  └───────────────────────────────────────┘ │
│                    ↑                        │
│                    │ Direct LAN Access      │
│  ┌─────────────────┴─────────────────────┐ │
│  │  Docker Containers (network_mode: host)│ │
│  │  ├─ formbuilder-app (Django)          │ │
│  │  ├─ formbuilder-nginx (Web Server)    │ │
│  │  └─ formbuilder-redis (Cache)         │ │
│  └───────────────────────────────────────┘ │
└─────────────────────────────────────────────┘
```

---

## Network Mode: Host Explanation

### Why `network_mode: host`?

When running on QNAP NAS with an on-premises database:

**✅ With `network_mode: host`:**
- Container uses host's network directly
- Can access database at `10.187.128.17:3306` without issues
- No Docker network isolation/NAT
- Simpler networking, better performance

**❌ Without `network_mode: host`:**
- Container in isolated Docker network
- May have routing issues to LAN database
- Requires complex network configuration
- Additional latency from network translation

---

## Prerequisites

### 1. QNAP NAS Requirements
- ✅ QNAP Container Station installed
- ✅ Docker Compose support enabled
- ✅ SSH access to QNAP (optional but recommended)

### 2. Database Requirements
- ✅ MySQL database `newhaul-corporate` exists
- ✅ User `gemma.kelly` has proper permissions:
  ```sql
  GRANT ALL PRIVILEGES ON `newhaul-corporate`.* TO 'gemma.kelly'@'%';
  FLUSH PRIVILEGES;
  ```
- ✅ MySQL allows connections from localhost (127.0.0.1)
- ✅ Character set: `utf8mb4`

### 3. Network Requirements
- ✅ Database accessible at `10.187.128.17:3306`
- ✅ Ports 80/443 available on NAS (or use alternative ports)

---

## Deployment Steps

### Step 1: Prepare Files on QNAP

**Via SSH:**
```bash
# SSH into QNAP
ssh admin@10.187.128.17

# Create directory
mkdir -p /share/Container/form-builder
cd /share/Container/form-builder

# Clone repository or upload files
# (Use git, scp, or QNAP File Station)
```

**Via File Station:**
1. Open QNAP File Station
2. Navigate to `/Container/`
3. Create folder `form-builder`
4. Upload project files

---

### Step 2: Configure Environment

Create `docker/.env`:

```env
# =============================================================================
# Form Builder - QNAP NAS Production Configuration
# =============================================================================

# ============= REQUIRED SETTINGS =============

# Django Secret Key
SECRET_KEY=your-generated-secret-key-here

# DataSource Encryption Key
DATASOURCE_ENCRYPTION_KEY=your-fernet-key-here

# External MySQL Database (QNAP NAS)
DB_HOST=10.187.128.17
DB_PORT=3306
DB_NAME=newhaul-corporate
DB_USER=gemma.kelly
DB_PASSWORD=Sidney24!

# Email Configuration
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.office365.com
EMAIL_PORT=587
EMAIL_HOST_USER=smtp@newhaul.com.au
EMAIL_HOST_PASSWORD=your-email-password
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=smtp@newhaul.com.au

# Domain Configuration (Update with your QNAP domain/IP)
ALLOWED_HOSTS=10.187.128.17,localhost,127.0.0.1,your-qnap-domain.com
SITE_URL=http://10.187.128.17
CSRF_TRUSTED_ORIGINS=http://10.187.128.17
CORS_ALLOWED_ORIGINS=http://10.187.128.17

# ============= OPTIONAL SETTINGS =============

# Timezone (Australia/Perth)
TZ=Australia/Perth

# Django Settings
DEBUG=False
LOG_LEVEL=INFO

# Redis (localhost when using host network)
REDIS_URL=redis://localhost:6379/0

# Ports (with host network, these are the actual ports used)
HTTP_PORT=80
HTTPS_PORT=443

# File Upload
MAX_FILE_SIZE=5242880
UPLOAD_DIR=/app/media

# Session Security
SESSION_COOKIE_SECURE=False  # Set to True when using HTTPS
```

---

### Step 3: Generate Secrets

```bash
# SSH into QNAP
ssh admin@10.187.128.17

# Generate SECRET_KEY
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# Generate DATASOURCE_ENCRYPTION_KEY
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Update `.env` with generated values.

---

### Step 4: Verify Database Access

```bash
# Test database connection from QNAP
mysql -h 10.187.128.17 -u gemma.kelly -p -e "SHOW DATABASES;"

# Check if newhaul-corporate database exists
mysql -h 10.187.128.17 -u gemma.kelly -p -e "USE \`newhaul-corporate\`; SHOW TABLES;"
```

---

### Step 5: Deploy via Container Station

#### Option A: Container Station UI

1. **Open Container Station**
   - Open Container Station app on QNAP

2. **Create Application**
   - Click "Create" → "Create Application"
   - Name: `form-builder`

3. **Upload docker-compose.yml**
   - Select your `docker-compose.yml` file
   - Container Station will validate it

4. **Start Application**
   - Click "Create" to build and start containers
   - Monitor logs in Container Station

#### Option B: Command Line (SSH)

```bash
# Navigate to project directory
cd /share/Container/form-builder/docker

# Build and start containers
docker-compose up -d

# Monitor logs
docker-compose logs -f
```

---

### Step 6: Initialize Database

```bash
# SSH into QNAP
cd /share/Container/form-builder/docker

# Run migrations
docker-compose exec app python manage.py migrate

# Create admin user
docker-compose exec app python manage.py createsuperuser

# Load initial data
docker-compose exec app python manage.py loaddata initial_themes
```

---

### Step 7: Verify Deployment

```bash
# Check containers are running
docker-compose ps

# Test health endpoint
curl http://localhost/health/?full=1

# Should return:
# {
#   "status": "healthy",
#   "database": "healthy",
#   "cache": "healthy"
# }
```

---

## Access the Application

### On QNAP Network
- **Application:** http://10.187.128.17/
- **Admin Panel:** http://10.187.128.17/admin/
- **API Docs:** http://10.187.128.17/api/docs/

### From Other Devices on LAN
- **Application:** http://10.187.128.17/
- Or use QNAP hostname if configured

---

## Important Considerations

### Network Mode: Host

**Implications:**

1. **Port Conflicts**
   - Port 80, 443, 6379 must be available on QNAP
   - Check for existing services: `netstat -tulpn | grep -E ':(80|443|6379)'`
   - Change ports in `.env` if needed:
     ```env
     HTTP_PORT=8080  # Use 8080 if 80 is taken
     HTTPS_PORT=8443 # Use 8443 if 443 is taken
     ```

2. **Container Communication**
   - App → Redis: `localhost:6379`
   - App → Database: `10.187.128.17:3306`
   - Nginx → App: `localhost:8000`

3. **Firewall**
   - QNAP firewall rules apply to containers
   - Ensure ports are open in QNAP firewall settings

---

## Troubleshooting

### Container Can't Connect to Database

**Error:**
```
django.db.utils.OperationalError: (2003, "Can't connect to MySQL server on '10.187.128.17'")
```

**Solutions:**

1. **Verify Database is Running**
   ```bash
   mysql -h 10.187.128.17 -u gemma.kelly -p -e "SELECT 1;"
   ```

2. **Check User Permissions**
   ```sql
   -- In MySQL
   SELECT User, Host FROM mysql.user WHERE User = 'gemma.kelly';
   
   -- Grant from all hosts if needed
   GRANT ALL PRIVILEGES ON `newhaul-corporate`.* TO 'gemma.kelly'@'%' IDENTIFIED BY 'Sidney24!';
   FLUSH PRIVILEGES;
   ```

3. **Verify Network Access**
   ```bash
   # From inside container
   docker-compose exec app bash
   apt-get update && apt-get install -y telnet
   telnet 10.187.128.17 3306
   ```

---

### Port Already in Use

**Error:**
```
Error starting userland proxy: listen tcp4 0.0.0.0:80: bind: address already in use
```

**Solution:**

Update `.env`:
```env
HTTP_PORT=8080
HTTPS_PORT=8443
```

Then access at: http://10.187.128.17:8080

---

### Redis Connection Failed

**Error:**
```
redis.exceptions.ConnectionError: Error connecting to localhost:6379
```

**Solution:**

1. **Check Redis is Running**
   ```bash
   docker-compose ps redis
   ```

2. **Verify Redis Port**
   ```bash
   netstat -tulpn | grep 6379
   ```

3. **Update REDIS_URL in .env**
   ```env
   REDIS_URL=redis://127.0.0.1:6379/0
   ```

---

## Performance Optimization

### For Production Use

1. **Increase Gunicorn Workers**
   
   Edit `docker-compose.yml`:
   ```yaml
   app:
     command: gunicorn --bind 0.0.0.0:8000 --workers 8 --threads 2 --timeout 120 formbuilder.wsgi:application
   ```

2. **MySQL Connection Pooling**
   
   Already configured in Django settings:
   ```python
   DATABASES['default']['CONN_MAX_AGE'] = 600
   ```

3. **Redis Memory Limit**
   
   Edit `docker-compose.yml`:
   ```yaml
   redis:
     command: redis-server --appendonly yes --maxmemory 512mb --maxmemory-policy allkeys-lru
   ```

---

## Backup Strategy

### Database Backup

Since database is on QNAP (not in container):

```bash
#!/bin/bash
# /share/Container/scripts/backup-formbuilder-db.sh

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

**Schedule with QNAP cron:**
```bash
# Edit crontab
crontab -e

# Add daily backup at 2 AM
0 2 * * * /share/Container/scripts/backup-formbuilder-db.sh
```

### Media Files Backup

```bash
# Backup uploaded files
docker run --rm \
  -v formbuilder_media_volume:/data \
  -v /share/Backups/form-builder:/backup \
  alpine tar -czf /backup/media_$(date +%Y%m%d).tar.gz /data
```

---

## Monitoring

### Container Status

```bash
# Check container health
docker-compose ps

# View logs
docker-compose logs -f app
docker-compose logs --tail=100 nginx
```

### Database Monitoring

```bash
# Check active connections
mysql -h 10.187.128.17 -u gemma.kelly -p -e "SHOW PROCESSLIST;"

# Check database size
mysql -h 10.187.128.17 -u gemma.kelly -p -e "
  SELECT 
    table_schema AS 'Database',
    ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS 'Size (MB)'
  FROM information_schema.tables
  WHERE table_schema = 'newhaul-corporate'
  GROUP BY table_schema;
"
```

---

## Maintenance

### Update Application

```bash
cd /share/Container/form-builder

# Pull latest code
git pull origin main

# Rebuild containers
cd docker
docker-compose build app

# Apply migrations
docker-compose exec app python manage.py migrate

# Restart
docker-compose up -d
```

### Container Management

```bash
# Stop all containers
docker-compose down

# Start all containers
docker-compose up -d

# Restart single container
docker-compose restart app

# View container resource usage
docker stats
```

---

## Security Checklist

- ✅ Change default SECRET_KEY and DATASOURCE_ENCRYPTION_KEY
- ✅ Use strong database password (already configured)
- ✅ Configure firewall rules on QNAP
- ✅ Enable HTTPS with SSL certificate
- ✅ Set SESSION_COOKIE_SECURE=True when using HTTPS
- ✅ Regular database backups scheduled
- ✅ Keep Docker images updated
- ✅ Monitor container logs for errors
- ✅ Restrict SSH access to QNAP

---

## Support & Troubleshooting

### Logs Location

- **Container logs:** `docker-compose logs`
- **Application logs:** Volume `logs_volume` → `/var/lib/docker/volumes/`
- **QNAP system logs:** `/var/log/`

### Common Commands

```bash
# Access container shell
docker-compose exec app bash

# Run Django management commands
docker-compose exec app python manage.py <command>

# Check database connection from container
docker-compose exec app python manage.py dbshell

# View environment variables
docker-compose exec app env | grep DB_
```

---

## Configuration Summary

| Setting | Value |
|---------|-------|
| **Network Mode** | `host` (critical for NAS) |
| **Timezone** | `Australia/Perth` |
| **Database Host** | `10.187.128.17` |
| **Database Name** | `newhaul-corporate` |
| **Database User** | `gemma.kelly` |
| **Redis** | `localhost:6379` |
| **Web Access** | `http://10.187.128.17` |
| **Containers** | app, nginx, redis (3 total) |

---

**Deployment Type:** QNAP Container Station  
**Network Configuration:** Host mode for direct LAN access  
**Database:** External MySQL on same NAS  
**Status:** ✅ Ready for Production

**Updated:** 2026-01-12

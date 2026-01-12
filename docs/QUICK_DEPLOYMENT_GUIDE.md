# Quick Deployment Guide
<!-- Created: 2026-01-12 -->
<!-- Description: Fast-track guide to deploy Form Builder to production -->

## 🚀 Production Deployment in 10 Minutes

This guide gets your Form Builder system running in production quickly and safely.

---

## Prerequisites

✅ Server with Docker 20.10+ and Docker Compose 2.0+  
✅ Domain name pointing to server (optional for testing)  
✅ SMTP credentials (Gmail, SendGrid, etc.)  
✅ 15 minutes of time

--- 

## Step 1: Clone and Navigate (1 min)

```bash
# Clone repository
git clone <repository-url>
cd form-builder/docker
```

---

## Step 2: Generate Secrets (2 min)

```bash
# Generate Django SECRET_KEY
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# Generate DataSource encryption key
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

**💾 Save these outputs!** You'll need them in the next step.

---

## Step 3: Configure Environment (3 min)

```bash
# Create .env file from template
cp .env.example .env
nano .env  # or vim, vi, etc.
```

### Required Changes:

```env
# CRITICAL - Replace these values!
SECRET_KEY=<paste-your-generated-secret-key>
DATASOURCE_ENCRYPTION_KEY=<paste-your-generated-fernet-key>
DB_ROOT_PASSWORD=<strong-root-password>
DB_PASSWORD=<strong-db-password>

# Email (Gmail example)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-actual-email@gmail.com
EMAIL_HOST_PASSWORD=<your-app-password>
DEFAULT_FROM_EMAIL=noreply@yourdomain.com

# Domain (use your actual domain)
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
SITE_URL=https://yourdomain.com
CSRF_TRUSTED_ORIGINS=https://yourdomain.com
CORS_ALLOWED_ORIGINS=https://yourdomain.com
```

### Gmail Setup (if using Gmail):
1. Enable 2FA: https://myaccount.google.com/security
2. Generate App Password: https://myaccount.google.com/apppasswords
3. Use the 16-character password (no spaces)

**Save and exit** (Ctrl+X, Y, Enter in nano)

---

## Step 4: Start Services (1 min)

```bash
# Build and start all containers
docker-compose up -d

# Watch startup logs
docker-compose logs -f
```

**Wait for:** "ready for connections" from MySQL  
**Then press:** Ctrl+C to exit logs

---

## Step 5: Initialize Database (2 min)

```bash
# Run database migrations
docker-compose exec app python manage.py migrate

# Create admin user (follow prompts)
docker-compose exec app python manage.py createsuperuser

# Load initial themes
docker-compose exec app python manage.py loaddata initial_themes
```

---

## Step 6: Verify Deployment (1 min)

```bash
# Check all containers are running
docker-compose ps

# Test health endpoint
curl http://localhost/health/

# Test detailed health (includes DB and Redis)
curl http://localhost/health/?full=1
```

**Expected response:**
```json
{
  "status": "healthy",
  "timestamp": "2026-01-12T10:30:00Z",
  "database": "healthy",
  "cache": "healthy"
}
```

---

## Step 7: Access Your System

Open your browser and navigate to:

- **Application:** http://your-server-ip/
- **Admin Panel:** http://your-server-ip/admin/
- **API Docs:** http://your-server-ip/api/docs/

**Login** with the superuser credentials you created in Step 5.

---

## 🎉 Congratulations!

Your Form Builder is now running in production!

---

## Next Steps (Post-Deployment)

### 1. Configure SSL/HTTPS (Recommended)

```bash
# Install Certbot
sudo apt-get install certbot

# Obtain certificate
sudo certbot certonly --standalone -d yourdomain.com

# Copy certificates
sudo cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem docker/nginx/ssl/
sudo cp /etc/letsencrypt/live/yourdomain.com/privkey.pem docker/nginx/ssl/

# Update .env for HTTPS
nano .env
# Change:
SESSION_COOKIE_SECURE=True
SITE_URL=https://yourdomain.com

# Restart containers
docker-compose restart
```

**Enable HTTPS redirect** in `docker/nginx/conf.d/default.conf` (see comments in file).

### 2. Set Up Automated Backups

```bash
# Create backup script
mkdir -p /opt/backups
nano /opt/backups/backup-formbuilder.sh
```

**Paste this script:**
```bash
#!/bin/bash
BACKUP_DIR="/opt/backups/formbuilder"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR

# Backup database
cd /path/to/form-builder/docker
docker-compose exec -T db mysqldump \
  -u root -p$DB_ROOT_PASSWORD formbuilder \
  | gzip > $BACKUP_DIR/db_$DATE.sql.gz

# Backup media files
docker run --rm \
  -v formbuilder_media_volume:/data \
  -v $BACKUP_DIR:/backup \
  alpine tar -czf /backup/media_$DATE.tar.gz /data

# Keep last 30 days
find $BACKUP_DIR -name "db_*.sql.gz" -mtime +30 -delete
find $BACKUP_DIR -name "media_*.tar.gz" -mtime +30 -delete

echo "Backup completed: $DATE"
```

**Make executable and schedule:**
```bash
chmod +x /opt/backups/backup-formbuilder.sh

# Add to crontab (daily at 2 AM)
crontab -e
# Add line:
0 2 * * * /opt/backups/backup-formbuilder.sh >> /var/log/formbuilder-backup.log 2>&1
```

### 3. Configure Firewall

```bash
# Ubuntu/Debian with UFW
sudo ufw allow 22/tcp   # SSH (from your IP only!)
sudo ufw allow 80/tcp   # HTTP
sudo ufw allow 443/tcp  # HTTPS
sudo ufw enable

# Or manually restrict SSH
sudo ufw allow from YOUR_IP_ADDRESS to any port 22
```

### 4. Set Up Monitoring

**Option A: Simple Uptime Monitoring (Free)**
- https://uptimerobot.com/
- Add monitor: https://yourdomain.com/health/
- Get alerts via email/SMS

**Option B: Full Application Monitoring (Recommended)**
```bash
# Add to requirements.txt
echo "sentry-sdk>=1.40,<2.0" >> backend/requirements.txt

# Add to settings/production.py
import sentry_sdk
sentry_sdk.init(
    dsn="your-sentry-dsn",
    traces_sample_rate=0.1,
)

# Rebuild and restart
docker-compose build app
docker-compose restart app
```

### 5. Performance Tuning (For High Traffic)

**Increase Gunicorn workers** in `docker-compose.yml`:
```yaml
services:
  app:
    command: gunicorn --bind 0.0.0.0:8000 --workers 8 --threads 2 --timeout 120 formbuilder.wsgi:application
```

**Optimize MySQL** in `docker-compose.yml`:
```yaml
services:
  db:
    command: >
      --default-authentication-plugin=mysql_native_password
      --character-set-server=utf8mb4
      --collation-server=utf8mb4_unicode_ci
      --innodb_buffer_pool_size=1G
      --max_connections=200
```

**Restart services:**
```bash
docker-compose up -d
```

---

## Troubleshooting

### Container won't start

```bash
# Check logs
docker-compose logs app

# Common issues:
# 1. Missing SECRET_KEY or DATASOURCE_ENCRYPTION_KEY in .env
# 2. Database not ready (wait 30 seconds and try again)
# 3. Port 80/443 already in use (change HTTP_PORT/HTTPS_PORT in .env)
```

### Email not sending

```bash
# Test email configuration
docker-compose exec app python manage.py shell

# In Python shell:
from django.core.mail import send_mail
send_mail('Test', 'Test message', 'from@example.com', ['to@example.com'])

# Check for errors
# Common issues:
# - Wrong SMTP host/port
# - Gmail requires App Password (not account password)
# - EMAIL_USE_TLS should be True for port 587
```

### Database connection failed

```bash
# Verify database is running
docker-compose exec db mysql -u formbuilder -p

# Check environment variables
docker-compose exec app env | grep DB_

# Common issues:
# - DB_PASSWORD not matching in .env and docker-compose
# - MySQL not fully initialized (wait 1 minute after first start)
```

### Static files not loading

```bash
# Rebuild container (collects static files)
docker-compose build app
docker-compose restart nginx
```

---

## Maintenance Commands

```bash
# View logs
docker-compose logs -f app

# Restart single service
docker-compose restart app

# Stop all services
docker-compose down

# Start services
docker-compose up -d

# Update to latest code
git pull origin main
docker-compose build app
docker-compose exec app python manage.py migrate
docker-compose up -d

# Backup database manually
docker-compose exec -T db mysqldump -u root -p formbuilder > backup.sql

# Access Django shell
docker-compose exec app python manage.py shell

# Run management command
docker-compose exec app python manage.py <command>
```

---

## Security Checklist

Before going live:

- ✅ Changed all default passwords
- ✅ Generated unique SECRET_KEY
- ✅ Generated unique DATASOURCE_ENCRYPTION_KEY
- ✅ Configured SSL/HTTPS
- ✅ Set SESSION_COOKIE_SECURE=True
- ✅ Restricted SSH access to specific IPs
- ✅ Enabled firewall (UFW/iptables)
- ✅ Set up automated backups
- ✅ Configured monitoring/alerts
- ✅ Updated ALLOWED_HOSTS to actual domain
- ✅ Tested form submission and email notifications

---

## Support Resources

- **Full Documentation:** `docs/DEPLOYMENT_DEEP_DIVE.md`
- **API Reference:** `docs/api.md`
- **Production Audit:** `docs/PRODUCTION_READINESS_AUDIT.md`
- **Test Plan:** `docs/COMPREHENSIVE_TEST_PLAN.md`

---

## Quick Reference

| Service | Container | Port | URL |
|---------|-----------|------|-----|
| Application | formbuilder-app | 8000 | Internal only |
| Nginx | formbuilder-nginx | 80, 443 | http://localhost |
| MySQL | formbuilder-db | 3306 | Internal only |
| Redis | formbuilder-redis | 6379 | Internal only |

| Volume | Purpose |
|--------|---------|
| mysql_data | Database files |
| redis_data | Redis persistence |
| static_volume | Static files (CSS, JS) |
| media_volume | Uploaded files |
| logs_volume | Application logs |

---

**Deployed:** 2026-01-12  
**Version:** Form Builder v1.0  
**Status:** ✅ Production Ready

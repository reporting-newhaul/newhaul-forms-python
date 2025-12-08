# Form Builder - Deployment Guide

> **Last Updated:** 2025-12-07

This guide covers deploying Form Builder using Docker in on-premises or cloud environments.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Start](#quick-start)
3. [Configuration](#configuration)
4. [SSL/HTTPS Setup](#sslhttps-setup)
5. [Database Setup](#database-setup)
6. [Email Configuration](#email-configuration)
7. [File Storage](#file-storage)
8. [Scaling](#scaling)
9. [Monitoring](#monitoring)
10. [Backup & Recovery](#backup--recovery)
11. [Troubleshooting](#troubleshooting)
12. [Security Checklist](#security-checklist)

---

## Prerequisites

### Hardware Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 2 cores | 4+ cores |
| RAM | 2 GB | 4+ GB |
| Storage | 10 GB | 50+ GB |
| Network | 100 Mbps | 1 Gbps |

### Software Requirements

- Docker 20.10+
- Docker Compose 2.0+
- (Optional) Git for version control
- (Optional) SSL certificates for HTTPS

---

## Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd form-builder
```

### 2. Configure Environment

```bash
cd docker
cp .env.example .env
```

Edit `.env` with your settings:

```env
# Django Settings
SECRET_KEY=your-very-long-random-secret-key-here
DEBUG=False
ALLOWED_HOSTS=your-domain.com,localhost

# Database
DB_HOST=db
DB_PORT=3306
DB_NAME=formbuilder
DB_USER=formbuilder
DB_PASSWORD=strong-password-here
DB_ROOT_PASSWORD=strong-root-password-here

# Redis
REDIS_URL=redis://redis:6379/0

# Site URL (for emails and links)
SITE_URL=https://your-domain.com

# Email (optional)
EMAIL_HOST=smtp.your-provider.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@domain.com
EMAIL_HOST_PASSWORD=your-email-password
DEFAULT_FROM_EMAIL=noreply@your-domain.com
```

### 3. Start Services

```bash
docker-compose up -d
```

### 4. Initialize Application

```bash
# Run database migrations
docker-compose exec app python manage.py migrate

# Collect static files
docker-compose exec app python manage.py collectstatic --noinput

# Create admin user
docker-compose exec app python manage.py createsuperuser
```

### 5. Access the Application

| URL | Description |
|-----|-------------|
| `http://localhost/` | Form Builder UI |
| `http://localhost/admin/` | Django Admin |
| `http://localhost/api/docs/` | API Documentation |
| `http://localhost/health/` | Health Check |

---

## Configuration

### Environment Variables Reference

#### Core Settings

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `SECRET_KEY` | Django secret key (50+ chars) | - | ✅ |
| `DEBUG` | Enable debug mode | `False` | |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | `localhost` | |
| `SITE_URL` | Public URL for links/emails | `http://localhost` | |
| `TIME_ZONE` | Server timezone | `UTC` | |

#### Database

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DB_HOST` | MySQL host | `db` | |
| `DB_PORT` | MySQL port | `3306` | |
| `DB_NAME` | Database name | `formbuilder` | |
| `DB_USER` | Database user | `formbuilder` | |
| `DB_PASSWORD` | Database password | - | ✅ |
| `DB_ROOT_PASSWORD` | Root password | - | ✅ |

#### Redis Cache

| Variable | Description | Default |
|----------|-------------|---------|
| `REDIS_URL` | Redis connection URL | `redis://redis:6379/0` |
| `CACHE_TTL` | Default cache TTL (seconds) | `300` |

#### Email

| Variable | Description | Default |
|----------|-------------|---------|
| `EMAIL_HOST` | SMTP server | - |
| `EMAIL_PORT` | SMTP port | `587` |
| `EMAIL_HOST_USER` | SMTP username | - |
| `EMAIL_HOST_PASSWORD` | SMTP password | - |
| `EMAIL_USE_TLS` | Use TLS | `True` |
| `DEFAULT_FROM_EMAIL` | Default sender | `noreply@localhost` |

#### File Upload

| Variable | Description | Default |
|----------|-------------|---------|
| `UPLOAD_DIR` | Upload directory path | `/app/uploads` |
| `MAX_FILE_SIZE` | Max file size (bytes) | `10485760` (10MB) |
| `ALLOWED_FILE_TYPES` | Allowed MIME types | `image/*,application/pdf` |

---

## SSL/HTTPS Setup

### Option 1: Let's Encrypt (Recommended)

1. Install Certbot:
```bash
apt-get install certbot
```

2. Obtain certificate:
```bash
certbot certonly --standalone -d your-domain.com
```

3. Copy certificates:
```bash
cp /etc/letsencrypt/live/your-domain.com/fullchain.pem docker/nginx/ssl/
cp /etc/letsencrypt/live/your-domain.com/privkey.pem docker/nginx/ssl/
```

4. Update nginx config (`docker/nginx/conf.d/default.conf`):
```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    ssl_certificate /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;
    
    # ... rest of config
}

server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}
```

5. Restart nginx:
```bash
docker-compose restart nginx
```

### Option 2: Self-Signed (Development)

```bash
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout docker/nginx/ssl/privkey.pem \
  -out docker/nginx/ssl/fullchain.pem
```

---

## Database Setup

### External MySQL Database

To use an external MySQL server instead of the Docker container:

1. Update `.env`:
```env
DB_HOST=your-mysql-server.com
DB_PORT=3306
DB_NAME=formbuilder
DB_USER=formbuilder_user
DB_PASSWORD=your-password
```

2. Create database and user:
```sql
CREATE DATABASE formbuilder CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'formbuilder_user'@'%' IDENTIFIED BY 'your-password';
GRANT ALL PRIVILEGES ON formbuilder.* TO 'formbuilder_user'@'%';
FLUSH PRIVILEGES;
```

3. Remove `db` service from `docker-compose.yml` if not needed.

### MySQL Tuning

Add to `docker-compose.yml` under `db` service:

```yaml
command: >
  --innodb_buffer_pool_size=512M
  --max_connections=200
  --query_cache_type=1
  --query_cache_size=64M
```

---

## Email Configuration

### Gmail SMTP

```env
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
EMAIL_USE_TLS=True
```

> Note: Use [App Passwords](https://support.google.com/accounts/answer/185833) for Gmail.

### Amazon SES

```env
EMAIL_HOST=email-smtp.us-east-1.amazonaws.com
EMAIL_PORT=587
EMAIL_HOST_USER=AKIAIOSFODNN7EXAMPLE
EMAIL_HOST_PASSWORD=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
EMAIL_USE_TLS=True
```

### SendGrid

```env
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=SG.xxxxxxxxxxxxxxxxxxxx
EMAIL_USE_TLS=True
```

---

## File Storage

### Local Storage (Default)

Files are stored in `/app/uploads` inside the container, mounted to `./uploads` on the host.

### Cloud Storage (Future)

Configure in `settings.py`:
- AWS S3
- Google Cloud Storage
- Azure Blob Storage

---

## Scaling

### Horizontal Scaling

#### Multiple App Containers

```yaml
# docker-compose.yml
services:
  app:
    deploy:
      replicas: 3
```

Or use separate containers:

```bash
docker-compose up -d --scale app=3
```

#### Load Balancing

Update nginx config for upstream:

```nginx
upstream app_servers {
    server app1:8000;
    server app2:8000;
    server app3:8000;
}
```

### Gunicorn Workers

Edit `docker/Dockerfile`:

```dockerfile
CMD ["gunicorn", "--workers", "8", "--threads", "2", ...]
```

**Formula:** `workers = 2 × CPU_CORES + 1`

---

## Monitoring

### Health Check Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /health/` | Application health |
| `GET /health/?full=1` | Detailed health (DB, Redis) |

### Log Files

```bash
# View all logs
docker-compose logs -f

# App logs only
docker-compose logs -f app

# Last 100 lines
docker-compose logs --tail=100 app
```

### Log Locations (inside container)

| Log | Path |
|-----|------|
| Django | `/app/logs/django.log` |
| Gunicorn | `/app/logs/gunicorn.log` |
| Access | `/app/logs/access.log` |

### Metrics (Optional)

Integrate with:
- Prometheus + Grafana
- Datadog
- New Relic

---

## Backup & Recovery

### Database Backup

**Manual Backup:**
```bash
docker-compose exec db mysqldump -u root -p formbuilder > backup_$(date +%Y%m%d).sql
```

**Automated Backup Script:**
```bash
#!/bin/bash
BACKUP_DIR=/backups
DATE=$(date +%Y%m%d_%H%M%S)
docker-compose exec -T db mysqldump -u root -p$DB_ROOT_PASSWORD formbuilder > $BACKUP_DIR/db_$DATE.sql
gzip $BACKUP_DIR/db_$DATE.sql

# Keep last 30 days
find $BACKUP_DIR -name "db_*.sql.gz" -mtime +30 -delete
```

### Database Restore

```bash
gunzip backup_20231207.sql.gz
docker-compose exec -T db mysql -u root -p formbuilder < backup_20231207.sql
```

### File Uploads Backup

```bash
tar -czvf uploads_backup_$(date +%Y%m%d).tar.gz ./uploads/
```

---

## Troubleshooting

### Application Won't Start

1. Check logs:
```bash
docker-compose logs app
```

2. Verify database is ready:
```bash
docker-compose ps
docker-compose exec db mysqladmin ping -h localhost
```

3. Check environment variables:
```bash
docker-compose exec app env | grep DB_
```

### Database Connection Errors

1. Wait for MySQL to fully initialize (first start takes longer)
2. Verify password matches in app and db services
3. Check MySQL logs:
```bash
docker-compose logs db
```

### Static Files Not Loading

```bash
docker-compose exec app python manage.py collectstatic --noinput
docker-compose restart nginx
```

### Permission Denied Errors

```bash
# Fix upload directory permissions
docker-compose exec app chown -R www-data:www-data /app/uploads
```

### Out of Memory

Increase container memory limits in `docker-compose.yml`:

```yaml
services:
  app:
    deploy:
      resources:
        limits:
          memory: 2G
```

---

## Security Checklist

### Essential

- [ ] Change default `SECRET_KEY`
- [ ] Set `DEBUG=False` in production
- [ ] Configure `ALLOWED_HOSTS` properly
- [ ] Use strong database passwords
- [ ] Enable HTTPS with valid certificate
- [ ] Configure firewall (allow only 80/443)

### Recommended

- [ ] Enable rate limiting in nginx
- [ ] Set up fail2ban for brute force protection
- [ ] Configure CORS properly
- [ ] Enable HSTS headers
- [ ] Regular security updates
- [ ] Database backup encryption
- [ ] Audit logging enabled

### nginx Security Headers

Add to `docker/nginx/conf.d/default.conf`:

```nginx
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline';" always;
```

---

## Support

For issues and questions:
- Check the [Troubleshooting](#troubleshooting) section
- Review application logs
- Open a GitHub issue with logs and environment details

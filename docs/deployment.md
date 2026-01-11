# Form Builder - Deployment Guide
<!-- Updated: 2026-01-11 -->

This guide covers deploying Form Builder using Docker in on-premises or cloud environments.

**Docker deployment includes 4 services:**
- **app** - Django application with Gunicorn
- **nginx** - Reverse proxy (ports 80/443)
- **db** - MySQL 8.0 database
- **redis** - Redis 7 cache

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
SECRET_KEY=your-super-secret-key-change-in-production
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com
SITE_URL=https://your-domain.com

# Database (MySQL container)
DB_ROOT_PASSWORD=strong-root-password-here
DB_PASSWORD=strong-password-here

# Ports
HTTP_PORT=80
HTTPS_PORT=443

# Email (SMTP)
EMAIL_HOST=smtp.your-provider.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@domain.com
EMAIL_HOST_PASSWORD=your-email-password
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=noreply@your-domain.com

# File Upload
MAX_FILE_SIZE=5242880

# Security
CSRF_TRUSTED_ORIGINS=http://localhost,https://your-domain.com
```

> **Note:** Database host/port/name/user are configured in `docker-compose.yml`, not `.env`. Only passwords are in `.env` for security.

### 3. Start Services

```bash
docker-compose up -d
```

### 4. Initialize Application

```bash
# Run database migrations
docker-compose exec app python manage.py migrate

# Create admin user
docker-compose exec app python manage.py createsuperuser
```

> **Note:** Static files are collected automatically during Docker build (see Dockerfile).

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
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | `localhost,127.0.0.1` | |
| `SITE_URL` | Public URL for links/emails | `http://localhost` | |

#### Database

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DB_ROOT_PASSWORD` | MySQL root password | - | ✅ |
| `DB_PASSWORD` | MySQL formbuilder user password | - | ✅ |

> **Note:** Database name (`formbuilder`), user (`formbuilder`), host (`db`), and port (`3306`) are set in `docker-compose.yml`.

#### Ports

| Variable | Description | Default |
|----------|-------------|---------|
| `HTTP_PORT` | HTTP port mapping | `80` |
| `HTTPS_PORT` | HTTPS port mapping | `443` |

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
| `MAX_FILE_SIZE` | Max file size (bytes) | `5242880` (5MB) |

#### Security

| Variable | Description | Default |
|----------|-------------|---------|
| `CSRF_TRUSTED_ORIGINS` | Comma-separated trusted origins | `http://localhost` |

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

1. Update `docker-compose.yml` app environment:
```yaml
services:
  app:
    environment:
      - DATABASE_URL=mysql://formbuilder_user:your-password@your-mysql-server.com:3306/formbuilder
```

2. Create database and user on external server:
```sql
CREATE DATABASE formbuilder CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'formbuilder_user'@'%' IDENTIFIED BY 'your-password';
GRANT ALL PRIVILEGES ON formbuilder.* TO 'formbuilder_user'@'%';
FLUSH PRIVILEGES;
```

3. Remove or comment out `db` service and `depends_on: db` from `docker-compose.yml`.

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

### Docker Volumes

The deployment uses Docker volumes for persistent storage:

| Volume | Purpose | Container Path |
|--------|---------|----------------|
| `mysql_data` | Database files | `/var/lib/mysql` |
| `redis_data` | Redis persistence | `/data` |
| `static_volume` | Static files | `/app/static` |
| `media_volume` | Uploaded files | `/app/media` |
| `logs_volume` | Application logs | `/app/logs` |

### Backup Volumes

```bash
# List volumes
docker volume ls | grep formbuilder

# Backup media files
docker run --rm -v formbuilder_media_volume:/data -v $(pwd):/backup alpine tar -czvf /backup/media_backup.tar.gz /data
```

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

Default in `docker/Dockerfile`:

```dockerfile
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "4", "--threads", "2", "--timeout", "120", "formbuilder.wsgi:application"]
```

**Formula:** `workers = 2 × CPU_CORES + 1`

To increase workers, edit Dockerfile or override with environment:
```yaml
# docker-compose.override.yml
services:
  app:
    command: gunicorn --bind 0.0.0.0:8000 --workers 8 --threads 2 formbuilder.wsgi:application
```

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

### Log Locations

| Log | Path | Access |
|-----|------|--------|
| Application | `/app/logs/` | `docker-compose logs app` |
| Nginx | Container stdout | `docker-compose logs nginx` |
| MySQL | Container stdout | `docker-compose logs db` |
| Redis | Container stdout | `docker-compose logs redis` |

### Container Health Status

```bash
# Check all services
docker-compose ps

# Output shows health status for each container
```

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
gunzip db_20260111_120000.sql.gz
docker-compose exec -T db mysql -u root -p$DB_ROOT_PASSWORD formbuilder < db_20260111_120000.sql
```

### File Uploads Backup

```bash
# Backup media volume
docker run --rm -v formbuilder_media_volume:/data -v $(pwd):/backup alpine \
  tar -czvf /backup/media_$(date +%Y%m%d).tar.gz /data

# Restore media volume
docker run --rm -v formbuilder_media_volume:/data -v $(pwd):/backup alpine \
  tar -xzvf /backup/media_20260111.tar.gz -C /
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

Static files are collected during Docker build. If missing:

```bash
# Rebuild the app container
docker-compose build app
docker-compose up -d app
docker-compose restart nginx
```

### Permission Denied Errors

```bash
# Fix directory permissions (run as root)
docker-compose exec -u root app chown -R formbuilder:formbuilder /app/media
docker-compose exec -u root app chown -R formbuilder:formbuilder /app/logs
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

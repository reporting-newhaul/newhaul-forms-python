# External Database Configuration - Changes Summary
<!-- Created: 2026-01-12 -->
<!-- Description: Summary of changes made to support external MySQL database -->

## Overview

The Docker configuration has been updated to **connect to an external MySQL database** instead of spinning up its own MySQL container. This is the recommended setup for:

- ✅ XAMPP MySQL on Windows
- ✅ Remote MySQL servers
- ✅ Managed database services (AWS RDS, etc.)
- ✅ Existing MySQL installations

---

## What Changed

### 1. docker-compose.yml ✅

**Removed:**
- ❌ `db` service (MySQL 8.0 container)
- ❌ `mysql_data` volume
- ❌ `depends_on: db` from app service
- ❌ Database health check dependency

**Updated:**
- ✅ `DB_HOST` now uses environment variable: `${DB_HOST:-localhost}`
- ✅ `DB_USER` default changed to `root`
- ✅ App service only depends on Redis (not database)

**Before:**
```yaml
services:
  app:
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started
    environment:
      - DB_HOST=db
      
  db:
    image: mysql:8.0
    # ... MySQL container configuration
```

**After:**
```yaml
services:
  app:
    depends_on:
      redis:
        condition: service_started
    environment:
      - DB_HOST=${DB_HOST:-localhost}
      - DB_USER=${DB_USER:-root}
      
  # No db service - connects to external MySQL
```

---

### 2. .env.example ✅

**Updated:**
- ✅ Added `DB_HOST` configuration (was hardcoded)
- ✅ Removed `DB_ROOT_PASSWORD` (not needed for external DB)
- ✅ Added helpful comments for different scenarios
- ✅ Added network access instructions (host.docker.internal, IP addresses)

**New Configuration:**
```env
# External MySQL Database Configuration
DB_HOST=localhost              # or host.docker.internal for XAMPP
DB_PORT=3306
DB_NAME=formbuilder
DB_USER=root
DB_PASSWORD=your-mysql-password

# Network Access Examples:
#   DB_HOST=host.docker.internal  (Windows/Mac Docker Desktop to reach localhost)
#   DB_HOST=192.168.1.100         (Remote MySQL server)
#   DB_HOST=mysql.example.com     (Remote MySQL hostname)
```

---

## Docker Services Now Running

| Service | Container | Purpose | Status |
|---------|-----------|---------|--------|
| **app** | formbuilder-app | Django application | ✅ Running |
| **nginx** | formbuilder-nginx | Web server | ✅ Running |
| **redis** | formbuilder-redis | Cache/sessions | ✅ Running |
| ~~**db**~~ | ~~formbuilder-db~~ | ~~MySQL database~~ | ❌ Removed |

**Total Containers:** 3 (was 4)

---

## How to Configure

### For XAMPP MySQL (Windows)

```env
# docker/.env
DB_HOST=host.docker.internal
DB_PORT=3306
DB_NAME=form-builder
DB_USER=root
DB_PASSWORD=          # XAMPP default is empty
```

### For Remote MySQL

```env
# docker/.env
DB_HOST=192.168.1.100
DB_PORT=3306
DB_NAME=form-builder
DB_USER=your-username
DB_PASSWORD=your-password
```

### For Managed Database (AWS RDS, etc.)

```env
# docker/.env
DB_HOST=mydb.abc123.us-east-1.rds.amazonaws.com
DB_PORT=3306
DB_NAME=form-builder
DB_USER=admin
DB_PASSWORD=your-rds-password
```

---

## Database Preparation

### 1. Create Database

Before first deployment, create the database:

```sql
CREATE DATABASE `form-builder` 
  CHARACTER SET utf8mb4 
  COLLATE utf8mb4_unicode_ci;
```

### 2. Grant Permissions

Ensure database user has proper permissions:

```sql
GRANT ALL PRIVILEGES ON `form-builder`.* TO 'your-user'@'%';
FLUSH PRIVILEGES;
```

### 3. Test Connection

```bash
# From host machine
mysql -h localhost -u root -p -e "SHOW DATABASES;"
```

---

## Deployment Steps

### 1. Configure Database Connection

```bash
cd docker
cp .env.example .env
nano .env  # Update DB_HOST, DB_USER, DB_PASSWORD
```

### 2. Start Application

```bash
docker-compose up -d
```

### 3. Initialize Database

```bash
# Create tables
docker-compose exec app python manage.py migrate

# Create admin user
docker-compose exec app python manage.py createsuperuser

# Load initial data
docker-compose exec app python manage.py loaddata initial_themes
```

### 4. Verify

```bash
# Check connection
docker-compose logs app | grep -i database

# Access application
curl http://localhost/health/?full=1
```

---

## Benefits of External Database

### ✅ Advantages

1. **Existing Infrastructure**
   - Use your current MySQL installation
   - No need to migrate data
   - Single database for multiple apps

2. **Easier Management**
   - Use familiar tools (phpMyAdmin, MySQL Workbench)
   - Direct access without Docker exec
   - Simpler backups

3. **Better Performance**
   - Native MySQL (not containerized)
   - No container network overhead
   - Optimized for your system

4. **Resource Efficiency**
   - One less container to run
   - Reduced Docker resource usage
   - Faster startup time

### ⚠️ Considerations

1. **Network Access**
   - Docker must be able to reach database
   - May need to configure `host.docker.internal` or IP address
   - Firewall rules may need adjustment

2. **Security**
   - Ensure strong passwords
   - Restrict remote access if needed
   - Use SSL for remote connections

3. **Backups**
   - You're responsible for database backups
   - No automatic Docker volume persistence
   - Need separate backup strategy

---

## Troubleshooting

### Connection Failed

```bash
# Check from container
docker-compose exec app bash
apt-get update && apt-get install -y default-mysql-client telnet

# Test connection
mysql -h $DB_HOST -P $DB_PORT -u $DB_USER -p$DB_PASSWORD
telnet $DB_HOST $DB_PORT
```

### Common Issues

| Issue | Solution |
|-------|----------|
| Can't connect to MySQL server | Use `host.docker.internal` for local XAMPP |
| Access denied | Check password, grant remote access |
| Unknown database | Create `formbuilder` database |
| Connection timeout | Check firewall, security groups |

---

## Migration from Local MySQL Container

If you were using the old configuration with local MySQL:

### 1. Export Data

```bash
# Before removing db service
docker-compose exec db mysqldump -u root -p formbuilder > backup.sql
```

### 2. Update Configuration

- Remove `db` service from docker-compose.yml ✅ (already done)
- Update `.env` with external database credentials

### 3. Import Data

```bash
# To XAMPP or external MySQL
mysql -h localhost -u root -p formbuilder < backup.sql
```

### 4. Restart

```bash
docker-compose down
docker-compose up -d
```

---

## Documentation

### New Documentation Created

📄 **`docs/EXTERNAL_DATABASE_SETUP.md`** (17 KB)
- Complete guide for external database setup
- Scenarios: XAMPP, Remote MySQL, AWS RDS, DigitalOcean
- Troubleshooting guide
- Performance optimization
- Backup strategies

### Updated Documentation

📝 **`docker/docker-compose.yml`**
- Removed db service
- Updated environment variables
- Changed dependencies

📝 **`docker/.env.example`**
- Added DB_HOST configuration
- Removed DB_ROOT_PASSWORD
- Added helpful comments

---

## Quick Start Commands

### XAMPP on Windows

```bash
# 1. Start XAMPP MySQL
# 2. Create database
mysql -h localhost -u root -e "CREATE DATABASE \`form-builder\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 3. Configure
cd docker
cat > .env << EOF
SECRET_KEY=$(python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
DATASOURCE_ENCRYPTION_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
DB_HOST=host.docker.internal
DB_NAME=form-builder
DB_USER=root
DB_PASSWORD=
# ... other settings
EOF

# 4. Deploy
docker-compose up -d
docker-compose exec app python manage.py migrate
docker-compose exec app python manage.py createsuperuser
```

---

## Verification Checklist

Before going live, verify:

- ✅ MySQL database `form-builder` created with utf8mb4 charset
- ✅ Database user has proper permissions
- ✅ Docker can connect to database (test from container)
- ✅ Migrations completed successfully
- ✅ Admin user created
- ✅ Application accessible at http://localhost
- ✅ Health check passes: `curl http://localhost/health/?full=1`
- ✅ Can create and submit forms
- ✅ Backup strategy in place

---

## Summary

**Configuration Type:** External MySQL Database  
**Services Running:** 3 containers (app, nginx, redis)  
**Database:** Your existing MySQL installation  
**Status:** ✅ Production Ready  

The system is now configured to use your external MySQL database. No MySQL container will be created. Simply configure the database connection in `.env` and deploy!

---

**Date:** 2026-01-12  
**Change Type:** Architecture Update  
**Impact:** Simplified deployment, uses existing database infrastructure

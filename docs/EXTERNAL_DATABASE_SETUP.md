# External MySQL Database Setup
<!-- Created: 2026-01-12 -->
<!-- Description: Guide for connecting Form Builder to external MySQL databases -->

## Overview

Form Builder is configured to connect to your **existing MySQL database** instead of spinning up its own MySQL container. This is ideal for:

- ✅ Using XAMPP MySQL on Windows
- ✅ Connecting to remote MySQL servers
- ✅ Using managed database services (AWS RDS, DigitalOcean, etc.)
- ✅ Sharing database with other applications

---

## Quick Start

### 1. Configure Database Connection

Edit `docker/.env`:

```env
# External MySQL Database
DB_HOST=your-database-host
DB_PORT=3306
DB_NAME=formbuilder
DB_USER=root
DB_PASSWORD=your-mysql-password
```

### 2. Start Application

```bash
cd docker
docker-compose up -d
```

The application will connect to your external MySQL database automatically.

---

## Common Scenarios

### Scenario 1: XAMPP MySQL (Windows)

**Setup:**

1. **Start XAMPP MySQL**
   - Open XAMPP Control Panel
   - Start MySQL service

2. **Create Database**
   ```sql
   -- Open phpMyAdmin or MySQL CLI
   CREATE DATABASE `form-builder` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

3. **Configure .env**
   ```env
   # For Docker Desktop on Windows to reach localhost
   DB_HOST=host.docker.internal
   DB_PORT=3306
   DB_NAME=form-builder
   DB_USER=root
   DB_PASSWORD=          # XAMPP default is empty password
   ```

4. **Alternative: Use IP Address**
   ```env
   # Find your machine's IP
   # CMD: ipconfig
   # Look for IPv4 Address (e.g., 192.168.1.100)
   
   DB_HOST=192.168.1.100
   DB_PORT=3306
   DB_NAME=formbuilder
   DB_USER=root
   DB_PASSWORD=
   ```

5. **Allow Remote Connections** (if needed)
   
   Edit `C:\xampp\mysql\bin\my.ini`:
   ```ini
   [mysqld]
   # Comment out or change this line:
   # bind-address=127.0.0.1
   bind-address=0.0.0.0
   ```
   
   Restart MySQL in XAMPP.

6. **Grant Permissions** (if needed)
   ```sql
   -- In phpMyAdmin or MySQL CLI
   GRANT ALL PRIVILEGES ON `form-builder`.* TO 'root'@'%' IDENTIFIED BY 'your-password';
   FLUSH PRIVILEGES;
   ```

---

### Scenario 2: Remote MySQL Server

**Setup:**

1. **Get Database Credentials**
   - Host: `mysql.example.com` or IP address
   - Port: Usually `3306`
   - Username: Provided by admin
   - Password: Provided by admin
   - Database name: Create or get existing

2. **Configure .env**
   ```env
   DB_HOST=mysql.example.com
   DB_PORT=3306
   DB_NAME=form-builder
   DB_USER=your-username
   DB_PASSWORD=your-password
   ```

3. **Ensure Database Exists**
   ```sql
   CREATE DATABASE `form-builder` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

4. **Grant Permissions**
   ```sql
   GRANT ALL PRIVILEGES ON `form-builder`.* TO 'your-username'@'%';
   FLUSH PRIVILEGES;
   ```

---

### Scenario 3: AWS RDS MySQL

**Setup:**

1. **Get RDS Endpoint**
   - AWS Console → RDS → Databases → Your Instance
   - Copy the Endpoint (e.g., `mydb.abc123.us-east-1.rds.amazonaws.com`)

2. **Configure .env**
   ```env
   DB_HOST=mydb.abc123.us-east-1.rds.amazonaws.com
   DB_PORT=3306
   DB_NAME=form-builder
   DB_USER=admin
   DB_PASSWORD=your-rds-password
   ```

3. **Security Group**
   - Ensure RDS security group allows inbound connections on port 3306
   - From your server's IP address

4. **Create Database**
   ```bash
   # Connect via MySQL client
   mysql -h mydb.abc123.us-east-1.rds.amazonaws.com -u admin -p
   
   # Create database
   CREATE DATABASE `form-builder` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

---

### Scenario 4: DigitalOcean Managed Database

**Setup:**

1. **Get Connection Details**
   - DigitalOcean Console → Databases → Connection Details
   - Copy host, port, user, password, database

2. **Configure .env**
   ```env
   DB_HOST=db-mysql-nyc3-12345-do-user-1234567-0.db.ondigitalocean.com
   DB_PORT=25060
   DB_NAME=form-builder
   DB_USER=doadmin
   DB_PASSWORD=your-password
   ```

3. **SSL Certificate (Optional)**
   - Download CA certificate if required
   - Place in `docker/mysql/ca-cert.pem`
   - Update Django settings to use SSL

---

## Database Requirements

### MySQL Version
- ✅ MySQL 5.7+
- ✅ MySQL 8.0+ (recommended)
- ✅ MariaDB 10.3+

### Character Set
```sql
-- Database MUST use utf8mb4
CREATE DATABASE `form-builder` 
  CHARACTER SET utf8mb4 
  COLLATE utf8mb4_unicode_ci;
```

### Required Permissions
```sql
-- User needs these permissions
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER 
ON `form-builder`.* TO 'your-user'@'%';
```

---

## Initialization Steps

### 1. Start Application
```bash
cd docker
docker-compose up -d
```

### 2. Run Migrations
```bash
docker-compose exec app python manage.py migrate
```

This creates all necessary tables in your external database.

### 3. Create Admin User
```bash
docker-compose exec app python manage.py createsuperuser
```

### 4. Load Initial Data
```bash
docker-compose exec app python manage.py loaddata initial_themes
```

---

## Connection Testing

### Test from Docker Container

```bash
# Access app container shell
docker-compose exec app bash

# Install mysql client (if needed)
apt-get update && apt-get install -y default-mysql-client

# Test connection
mysql -h $DB_HOST -P $DB_PORT -u $DB_USER -p$DB_PASSWORD $DB_NAME -e "SELECT 1;"
```

### Test from Host Machine

```bash
# Windows (if MySQL client installed)
mysql -h localhost -P 3306 -u root -p -e "SHOW DATABASES;"

# Or use phpMyAdmin if using XAMPP
# http://localhost/phpmyadmin/
```

---

## Troubleshooting

### Issue: Can't connect to MySQL server

**Error:**
```
django.db.utils.OperationalError: (2002, "Can't connect to MySQL server on 'host.docker.internal'")
```

**Solutions:**

1. **Check MySQL is Running**
   ```bash
   # Windows (XAMPP)
   # Open XAMPP Control Panel, ensure MySQL is green/running
   
   # Linux
   sudo systemctl status mysql
   ```

2. **Check Host Configuration**
   
   For **XAMPP on Windows with Docker Desktop**:
   ```env
   DB_HOST=host.docker.internal
   ```
   
   For **Linux Docker**:
   ```env
   # Use host network mode OR
   # Use actual IP address
   DB_HOST=172.17.0.1  # Docker bridge gateway
   # OR
   DB_HOST=192.168.1.100  # Your machine's IP
   ```

3. **Check Firewall**
   - Ensure port 3306 is not blocked
   - Windows Firewall: Allow MySQL through firewall

4. **Verify Credentials**
   ```bash
   docker-compose exec app env | grep DB_
   ```

---

### Issue: Access denied for user

**Error:**
```
django.db.utils.OperationalError: (1045, "Access denied for user 'root'@'172.17.0.1'")
```

**Solutions:**

1. **Check Password**
   ```bash
   # Test directly
   mysql -h localhost -u root -p
   ```

2. **Grant Remote Access**
   ```sql
   -- Allow access from Docker network
   GRANT ALL PRIVILEGES ON formbuilder.* TO 'root'@'%' IDENTIFIED BY 'your-password';
   FLUSH PRIVILEGES;
   ```

3. **Check User Exists**
   ```sql
   SELECT User, Host FROM mysql.user;
   ```

---

### Issue: Unknown database 'formbuilder'

**Error:**
```
django.db.utils.OperationalError: (1049, "Unknown database 'form-builder'")
```

**Solution:**

Create the database:
```sql
CREATE DATABASE `form-builder` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

---

### Issue: Connection timeout

**Error:**
```
django.db.utils.OperationalError: (2003, "Can't connect to MySQL server (timed out)")
```

**Solutions:**

1. **Check Network**
   - Ping the database host
   - Verify port 3306 is open

2. **Check Security Groups** (Cloud)
   - AWS: Security group inbound rules
   - DigitalOcean: Firewall trusted sources

3. **Test from Container**
   ```bash
   docker-compose exec app bash
   apt-get update && apt-get install -y telnet
   telnet $DB_HOST $DB_PORT
   ```

---

## Performance Optimization

### Connection Pooling

Django automatically pools connections. Configure in `settings/base.py`:

```python
DATABASES = {
    'default': {
        'CONN_MAX_AGE': 600,  # Keep connections open for 10 minutes
    }
}
```

### Indexes

Ensure indexes are created (done automatically by migrations):
```bash
docker-compose exec app python manage.py migrate
```

### Query Optimization

Monitor slow queries:
```sql
-- Enable slow query log
SET GLOBAL slow_query_log = 'ON';
SET GLOBAL long_query_time = 1;

-- View slow queries
SELECT * FROM mysql.slow_log ORDER BY query_time DESC LIMIT 10;
```

---

## Backup Strategies

### Manual Backup

```bash
# From host machine
mysqldump -h localhost -u root -p form-builder > backup_$(date +%Y%m%d).sql

# From Docker container
docker-compose exec app bash
apt-get update && apt-get install -y default-mysql-client
mysqldump -h $DB_HOST -u $DB_USER -p$DB_PASSWORD $DB_NAME > /app/logs/backup.sql
```

### Automated Backup Script

```bash
#!/bin/bash
# backup-external-db.sh

BACKUP_DIR="/backups/formbuilder"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR

# Load database credentials
source /path/to/form-builder/docker/.env

# Backup
mysqldump -h $DB_HOST -P $DB_PORT -u $DB_USER -p$DB_PASSWORD $DB_NAME \
  | gzip > $BACKUP_DIR/db_$DATE.sql.gz

# Keep last 30 days
find $BACKUP_DIR -name "db_*.sql.gz" -mtime +30 -delete

echo "Backup completed: $DATE"
```

**Schedule with cron:**
```bash
crontab -e
# Add:
0 2 * * * /path/to/backup-external-db.sh >> /var/log/formbuilder-backup.log 2>&1
```

---

## Migration from Local to External Database

If you were using the local MySQL container and want to migrate:

### 1. Export Data from Container

```bash
# Backup from old container
docker-compose exec db mysqldump -u root -p formbuilder > migration.sql
```

### 2. Update Configuration

Update `docker/.env` with external database credentials.

### 3. Import to External Database

```bash
# Create database on external server
mysql -h your-external-host -u root -p -e "CREATE DATABASE formbuilder CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# Import data
mysql -h your-external-host -u root -p formbuilder < migration.sql
```

### 4. Restart Application

```bash
docker-compose down
docker-compose up -d
```

---

## Docker Compose Summary

**What's Running:**
- ✅ **app** - Django application (connects to your external MySQL)
- ✅ **nginx** - Web server
- ✅ **redis** - Cache server
- ❌ **db** - Not running (using external MySQL)

**Network Connectivity:**
```
[Docker Network]
    ↓
  [App Container] 
    ↓
[External MySQL]
 (XAMPP/Remote)
```

---

## Security Considerations

### For Production

1. **Use Strong Passwords**
   ```env
   DB_PASSWORD=use-a-strong-password-here
   ```

2. **Restrict Database Access**
   ```sql
   -- Only allow from specific IPs
   GRANT ALL ON formbuilder.* TO 'user'@'your-server-ip';
   ```

3. **Use SSL Connections** (for remote databases)
   ```python
   # settings/production.py
   DATABASES['default']['OPTIONS'] = {
       'ssl': {
           'ca': '/path/to/ca-cert.pem',
       }
   }
   ```

4. **Regular Backups**
   - Automate daily backups
   - Test restore procedures
   - Store backups off-site

---

## Quick Reference

| Scenario | DB_HOST Value |
|----------|---------------|
| XAMPP on Windows (Docker Desktop) | `host.docker.internal` |
| XAMPP on Windows (IP) | `192.168.x.x` (your IP) |
| Remote MySQL | `mysql.example.com` |
| AWS RDS | `xxx.region.rds.amazonaws.com` |
| DigitalOcean | `xxx.db.ondigitalocean.com` |
| Docker host network | `172.17.0.1` (Linux) |

---

## Support

For issues:
1. Check container logs: `docker-compose logs app`
2. Test database connection from container
3. Verify MySQL is accepting remote connections
4. Check firewall rules
5. Verify database user permissions

---

**Updated:** 2026-01-12  
**Configuration:** External MySQL Database  
**Status:** ✅ Ready for Production

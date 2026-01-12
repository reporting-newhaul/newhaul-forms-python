# REQUIRED: Setup Before Container Station Deployment
<!-- Created: 2026-01-12 -->

## ⚠️ CRITICAL: Files Must Be In Place Before Deploying

Container Station needs config files at **absolute paths**. Follow these steps exactly.

---

## Step-by-Step Setup

### 1. SSH into QNAP

```bash
ssh admin@10.187.128.17
```

### 2. Create Directory Structure

```bash
# Create all required directories
mkdir -p /share/Container/form-builder/docker/nginx/conf.d
mkdir -p /share/Container/form-builder/docker/nginx/ssl
mkdir -p /share/docker/form-builder/{static,media,logs,redis}

# Set permissions
chmod -R 755 /share/Container/form-builder/
chmod -R 755 /share/docker/form-builder/
```

### 3. Create Nginx Main Config

```bash
cat > /share/Container/form-builder/docker/nginx/nginx.conf << 'EOF'
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
    multi_accept on;
    use epoll;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for" '
                    'rt=$request_time uct="$upstream_connect_time" '
                    'uht="$upstream_header_time" urt="$upstream_response_time"';

    access_log /var/log/nginx/access.log main;

    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    server_tokens off;

    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_types text/plain text/css text/xml application/json application/javascript 
               application/xml application/xml+rss text/javascript application/x-font-ttf
               font/opentype image/svg+xml;

    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;

    upstream django {
        server localhost:8000;
        keepalive 32;
    }

    include /etc/nginx/conf.d/*.conf;
}
EOF
```

### 4. Create Nginx Server Config

```bash
cat > /share/Container/form-builder/docker/nginx/conf.d/default.conf << 'EOF'
server {
    listen 80;
    server_name _;

    location /health/ {
        proxy_pass http://django;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /static/ {
        alias /app/static/;
        expires max;
        add_header Cache-Control "public, immutable";
        access_log off;
    }

    location /media/ {
        alias /app/media/;
        expires 1d;
        add_header Cache-Control "public";
    }

    location /api/ {
        limit_req zone=api burst=20 nodelay;
        
        proxy_pass http://django;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Connection "";
        
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        add_header Access-Control-Allow-Origin $http_origin always;
        add_header Access-Control-Allow-Methods "GET, POST, PUT, PATCH, DELETE, OPTIONS" always;
        add_header Access-Control-Allow-Headers "Authorization, Content-Type, X-CSRFToken" always;
        add_header Access-Control-Allow-Credentials "true" always;
        
        if ($request_method = OPTIONS) {
            return 204;
        }
    }

    location /api/auth/login/ {
        limit_req zone=login burst=5 nodelay;
        
        proxy_pass http://django;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location / {
        proxy_pass http://django;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Connection "";
        
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header X-XSS-Protection "1; mode=block" always;
        add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    }

    location ~ /\. {
        deny all;
        access_log off;
        log_not_found off;
    }

    location ~ ^/(\.git|\.env|\.htaccess) {
        deny all;
    }

    client_max_body_size 10M;
}
EOF
```

### 5. Verify Files Created

```bash
# Check directory structure
ls -la /share/Container/form-builder/docker/nginx/

# Should show:
# nginx.conf
# conf.d/
# ssl/

# Check conf.d
ls -la /share/Container/form-builder/docker/nginx/conf.d/

# Should show:
# default.conf

# Check volumes
ls -la /share/docker/form-builder/

# Should show:
# static/
# media/
# logs/
# redis/
```

### 6. Test Config Files Are Readable

```bash
# Test nginx.conf
cat /share/Container/form-builder/docker/nginx/nginx.conf | head -n 5

# Test default.conf
cat /share/Container/form-builder/docker/nginx/conf.d/default.conf | head -n 5
```

---

## Now Deploy in Container Station

### Method 1: Container Station UI

1. **Open Container Station**
2. **Click "Create" → "Create Application"**
3. **Paste your docker-compose.yml content**
4. **Click "Validate"** - should show no errors
5. **Click "Create"**
6. **Wait for containers to start**

### Method 2: SSH Command Line

```bash
# Copy docker-compose.yml to QNAP
# (Use File Station, WinSCP, or scp)

# Then deploy
ssh admin@10.187.128.17
cd /share/Container/form-builder/docker
docker-compose up -d
```

---

## Verification Checklist

Before deploying, verify:

- [ ] Directory `/share/Container/form-builder/docker/nginx/` exists
- [ ] File `/share/Container/form-builder/docker/nginx/nginx.conf` exists (447 bytes)
- [ ] File `/share/Container/form-builder/docker/nginx/conf.d/default.conf` exists (2.1 KB)
- [ ] Directory `/share/docker/form-builder/static/` exists
- [ ] Directory `/share/docker/form-builder/media/` exists
- [ ] Directory `/share/docker/form-builder/logs/` exists
- [ ] Directory `/share/docker/form-builder/redis/` exists
- [ ] All directories have 755 permissions

**Command to verify all:**

```bash
ssh admin@10.187.128.17 '
echo "Checking required files and directories..."
echo ""
echo "Config files:"
ls -lh /share/Container/form-builder/docker/nginx/nginx.conf
ls -lh /share/Container/form-builder/docker/nginx/conf.d/default.conf
echo ""
echo "Volume directories:"
ls -ld /share/docker/form-builder/{static,media,logs,redis}
echo ""
echo "✓ All checks passed if no errors above"
'
```

---

## After Deployment

### Check Container Status

```bash
ssh admin@10.187.128.17
docker ps | grep form

# Should show 3 containers running:
# form-builder (app)
# formbuilder-nginx
# formbuilder-redis
```

### Run Database Migrations

```bash
docker exec form-builder python manage.py migrate
```

### Collect Static Files

```bash
docker exec form-builder python manage.py collectstatic --noinput
```

### Test Application

```bash
# Health check
curl http://10.187.128.17/health/

# Should return: {"status": "healthy"}
```

### Access in Browser

```
http://10.187.128.17
```

---

## Complete Setup Script

Save this as `setup-qnap.sh` and run once:

```bash
#!/bin/bash
# Run on QNAP via SSH

# Create directories
mkdir -p /share/Container/form-builder/docker/nginx/conf.d
mkdir -p /share/Container/form-builder/docker/nginx/ssl
mkdir -p /share/docker/form-builder/{static,media,logs,redis}

# Set permissions
chmod -R 755 /share/Container/form-builder/
chmod -R 755 /share/docker/form-builder/

# Create nginx.conf
cat > /share/Container/form-builder/docker/nginx/nginx.conf << 'NGINX_CONF'
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
    multi_accept on;
    use epoll;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;
    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for" '
                    'rt=$request_time uct="$upstream_connect_time" '
                    'uht="$upstream_header_time" urt="$upstream_response_time"';
    access_log /var/log/nginx/access.log main;
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    server_tokens off;
    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_types text/plain text/css text/xml application/json application/javascript application/xml application/xml+rss text/javascript application/x-font-ttf font/opentype image/svg+xml;
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;
    upstream django {
        server localhost:8000;
        keepalive 32;
    }
    include /etc/nginx/conf.d/*.conf;
}
NGINX_CONF

# Create default.conf
cat > /share/Container/form-builder/docker/nginx/conf.d/default.conf << 'DEFAULT_CONF'
server {
    listen 80;
    server_name _;
    location /health/ {
        proxy_pass http://django;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    location /static/ {
        alias /app/static/;
        expires max;
        add_header Cache-Control "public, immutable";
        access_log off;
    }
    location /media/ {
        alias /app/media/;
        expires 1d;
        add_header Cache-Control "public";
    }
    location /api/ {
        limit_req zone=api burst=20 nodelay;
        proxy_pass http://django;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Connection "";
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        add_header Access-Control-Allow-Origin $http_origin always;
        add_header Access-Control-Allow-Methods "GET, POST, PUT, PATCH, DELETE, OPTIONS" always;
        add_header Access-Control-Allow-Headers "Authorization, Content-Type, X-CSRFToken" always;
        add_header Access-Control-Allow-Credentials "true" always;
        if ($request_method = OPTIONS) {
            return 204;
        }
    }
    location /api/auth/login/ {
        limit_req zone=login burst=5 nodelay;
        proxy_pass http://django;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    location / {
        proxy_pass http://django;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Connection "";
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header X-XSS-Protection "1; mode=block" always;
        add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    }
    location ~ /\. {
        deny all;
        access_log off;
        log_not_found off;
    }
    location ~ ^/(\.git|\.env|\.htaccess) {
        deny all;
    }
    client_max_body_size 10M;
}
DEFAULT_CONF

echo "✓ Setup complete!"
echo ""
echo "Verify files:"
ls -lh /share/Container/form-builder/docker/nginx/nginx.conf
ls -lh /share/Container/form-builder/docker/nginx/conf.d/default.conf
echo ""
echo "Volume directories:"
ls -ld /share/docker/form-builder/*
echo ""
echo "✓ Ready to deploy in Container Station!"
```

**Run it:**

```bash
# Copy script to QNAP
scp setup-qnap.sh admin@10.187.128.17:/tmp/

# SSH in and run
ssh admin@10.187.128.17
chmod +x /tmp/setup-qnap.sh
/tmp/setup-qnap.sh
```

---

## Summary

**Problem:** Container Station can't find nginx config files  
**Solution:** Create config files at absolute paths before deploying  
**Required Paths:**
- `/share/Container/form-builder/docker/nginx/nginx.conf`
- `/share/Container/form-builder/docker/nginx/conf.d/default.conf`
- `/share/docker/form-builder/{static,media,logs,redis}/`

**Status:** Follow steps above, then deploy in Container Station ✅

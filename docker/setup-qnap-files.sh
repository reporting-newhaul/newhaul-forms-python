#!/bin/bash
# =============================================================================
# Form Builder - QNAP Files Setup Script
# Created: 2026-01-12
# Description: Creates all required files and directories on QNAP NAS
# =============================================================================

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "=================================="
echo "Form Builder - QNAP Setup"
echo "=================================="
echo ""

echo -e "${YELLOW}Creating directories...${NC}"
mkdir -p /share/Container/form-builder/docker/nginx/conf.d
mkdir -p /share/Container/form-builder/docker/nginx/ssl
mkdir -p /share/docker/form-builder/{static,media,logs,redis}
chmod -R 755 /share/Container/form-builder/
chmod -R 755 /share/docker/form-builder/
echo -e "${GREEN}✓ Directories created${NC}"
echo ""

echo -e "${YELLOW}Creating nginx.conf...${NC}"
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
    gzip_types text/plain text/css text/xml application/json application/javascript application/xml application/xml+rss text/javascript application/x-font-ttf font/opentype image/svg+xml;
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;
    upstream django {
        server localhost:8000;
        keepalive 32;
    }
    include /etc/nginx/conf.d/*.conf;
}
EOF
echo -e "${GREEN}✓ nginx.conf created${NC}"
echo ""

echo -e "${YELLOW}Creating default.conf...${NC}"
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
echo -e "${GREEN}✓ default.conf created${NC}"
echo ""

echo -e "${YELLOW}Verifying files...${NC}"
ls -lh /share/Container/form-builder/docker/nginx/nginx.conf
ls -lh /share/Container/form-builder/docker/nginx/conf.d/default.conf
echo ""
ls -ld /share/docker/form-builder/*
echo ""

echo -e "${GREEN}=================================="
echo "✓ Setup Complete!"
echo "==================================${NC}"
echo ""
echo "Config files created at:"
echo "  /share/Container/form-builder/docker/nginx/nginx.conf"
echo "  /share/Container/form-builder/docker/nginx/conf.d/default.conf"
echo ""
echo "Volume directories created at:"
echo "  /share/docker/form-builder/static/"
echo "  /share/docker/form-builder/media/"
echo "  /share/docker/form-builder/logs/"
echo "  /share/docker/form-builder/redis/"
echo ""
echo "✓ Ready to deploy in Container Station!"
echo ""

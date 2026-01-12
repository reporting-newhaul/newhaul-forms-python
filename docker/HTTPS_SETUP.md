# HTTPS/SSL Setup Guide
<!-- Created: 2026-01-12 -->

## Current Status

Application is running on **HTTP only** (port 8088).

**If getting SSL errors:** Make sure you're using `http://` not `https://`

```
✅ http://10.187.128.17:8088
❌ https://10.187.128.17:8088
```

---

## Browser Auto-HTTPS Fix

If your browser automatically redirects to HTTPS:

### Chrome/Edge
1. Go to: `chrome://net-internals/#hsts`
2. Under "Delete domain security policies"
3. Enter: `10.187.128.17`
4. Click **Delete**

### Firefox
1. Open: `about:config`
2. Search: `network.stricttransportsecurity.preloadlist`
3. Set to: `false`
4. Or clear cookies/history

### Safari
1. Safari → Preferences → Privacy
2. Click **Manage Website Data**
3. Find and remove `10.187.128.17`

---

## Enable HTTPS (Optional)

If you need HTTPS, follow these steps:

### Step 1: Generate SSL Certificate

**Option A: Self-Signed Certificate (Testing)**

```bash
ssh admin@10.187.128.17

# Create SSL directory
mkdir -p /share/Container/form-builder/docker/nginx/ssl
cd /share/Container/form-builder/docker/nginx/ssl

# Generate self-signed certificate
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout privkey.pem \
  -out fullchain.pem \
  -subj "/C=AU/ST=WA/L=Perth/O=Newhaul/CN=10.187.128.17"

# Set permissions
chmod 600 privkey.pem
chmod 644 fullchain.pem
```

**Option B: Let's Encrypt (Production - Requires Domain)**

```bash
# Install certbot
apt-get update && apt-get install -y certbot

# Get certificate (requires domain name)
certbot certonly --standalone -d yourdomain.com

# Copy certificates
cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem /share/Container/form-builder/docker/nginx/ssl/
cp /etc/letsencrypt/live/yourdomain.com/privkey.pem /share/Container/form-builder/docker/nginx/ssl/
```

### Step 2: Update Nginx Configuration

```bash
cd /share/Container/form-builder/docker/nginx/conf.d

# Backup current config
cp default.conf default.conf.backup

# Use the HTTPS config
cat > default.conf << 'EOF'
# HTTP server - redirect to HTTPS
server {
    listen 8088;
    server_name _;
    return 301 https://$host:8443$request_uri;
}

# HTTPS server
server {
    listen 8443 ssl http2;
    server_name _;

    ssl_certificate /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';
    ssl_prefer_server_ciphers off;
    ssl_session_timeout 1d;
    ssl_session_cache shared:SSL:50m;

    location /health/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto https;
    }

    location /static/ {
        alias /app/static/;
        expires max;
    }

    location /media/ {
        alias /app/media/;
        expires 1d;
    }

    location / {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        
        add_header Strict-Transport-Security "max-age=31536000" always;
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-Content-Type-Options "nosniff" always;
    }

    client_max_body_size 10M;
}
EOF
```

### Step 3: Update Django Settings

Update CSRF and CORS to use HTTPS:

```bash
# Update docker-compose.yml environment variables:
- CSRF_TRUSTED_ORIGINS=https://10.187.128.17:8443
- CORS_ALLOWED_ORIGINS=https://10.187.128.17:8443
- SESSION_COOKIE_SECURE=True
- SITE_URL=https://10.187.128.17:8443
```

### Step 4: Restart Nginx

```bash
docker restart formbuilder-nginx
```

### Step 5: Access via HTTPS

```
https://10.187.128.17:8443
```

**Note:** Self-signed certificates will show a browser warning. Click "Advanced" → "Proceed to site" (this is safe for internal use).

---

## Self-Signed Certificate Browser Warnings

When using self-signed certificates:

### Chrome/Edge
1. Click **Advanced**
2. Click **Proceed to 10.187.128.17 (unsafe)**

### Firefox
1. Click **Advanced**
2. Click **Accept the Risk and Continue**

### Trust Certificate Permanently (Windows)

1. In browser, click the ⚠️ in address bar
2. Click **Certificate** → **Details** → **Export**
3. Save as `form-builder.cer`
4. Double-click the file
5. Click **Install Certificate**
6. Choose **Local Machine**
7. Select **Place all certificates in the following store**
8. Browse → **Trusted Root Certification Authorities**
9. Click **OK** → **Finish**

---

## Port Reference

| Port | Protocol | Service |
|------|----------|---------|
| 8088 | HTTP | Nginx (current) |
| 8443 | HTTPS | Nginx (if SSL enabled) |
| 8000 | HTTP | Django/Gunicorn (internal) |
| 6379 | TCP | Redis (internal) |

---

## Troubleshooting

### Certificate Not Found

```bash
# Check SSL files exist
ls -la /share/Container/form-builder/docker/nginx/ssl/

# Should show:
# fullchain.pem
# privkey.pem
```

### Nginx Won't Start

```bash
# Check nginx logs
docker logs formbuilder-nginx

# Common issue: invalid certificate paths
# Verify paths in default.conf match actual file locations
```

### Still Getting HTTP

```bash
# Check nginx is listening on 8443
docker exec formbuilder-nginx netstat -tlnp | grep 8443

# Should show:
# tcp  0  0  0.0.0.0:8443  0.0.0.0:*  LISTEN
```

---

## Recommendation

For **internal QNAP use**, HTTP is fine. No need for SSL unless:
- Accessing from outside your network
- Company security policy requires it
- You have a domain name

**Current setup (HTTP) is simpler and works perfectly for internal use.**

---

**Current URL:** `http://10.187.128.17:8088` ✅  
**With HTTPS:** `https://10.187.128.17:8443` (requires setup above)

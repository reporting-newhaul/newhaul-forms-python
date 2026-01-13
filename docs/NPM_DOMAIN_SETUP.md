# Domain Setup with Nginx Proxy Manager

**Date:** 2026-01-13  
**Domain:** `https://forms.newhaul.com.au`  
**Backend:** QNAP NAS at `10.187.128.17:8088`

## Overview

The form-builder app is now accessible via:
- ✅ **Public Domain:** `https://forms.newhaul.com.au` (via NPM with SSL)
- ✅ **Direct Access:** `http://10.187.128.17:8088` (local network)

**Nginx Proxy Manager (NPM)** handles:
- SSL/TLS termination (Let's Encrypt or custom certificate)
- Domain routing
- Proxying requests to the form-builder backend

## 1. Deploy Updated Configuration

SSH to your QNAP and deploy the updated compose file:

```bash
ssh carlo.fardella@10.187.128.17
cd /share/Container/form-builder/docker

# Stop containers
docker-compose down

# Copy updated docker-compose.yml from your local machine
# (or edit directly on QNAP if needed)

# Restart
docker-compose up -d

# Verify app is running
docker ps | grep form-builder
docker logs form-builder --tail 50
```

## 2. Configure Nginx Proxy Manager

### Access NPM Admin Panel
1. Open NPM web interface (usually `http://your-npm-host:81`)
2. Log in with your admin credentials

### Add Proxy Host

**Settings:**

| Field | Value |
|-------|-------|
| **Domain Names** | `forms.newhaul.com.au` |
| **Scheme** | `http` (NPM → backend uses HTTP) |
| **Forward Hostname/IP** | `10.187.128.17` |
| **Forward Port** | `8088` |
| **Cache Assets** | ✅ Enabled |
| **Block Common Exploits** | ✅ Enabled |
| **Websockets Support** | ✅ Enabled (if using real-time features) |

**SSL Tab:**

| Field | Value |
|-------|-------|
| **SSL Certificate** | Request New (Let's Encrypt) OR use existing |
| **Force SSL** | ✅ Enabled |
| **HTTP/2 Support** | ✅ Enabled |
| **HSTS Enabled** | ✅ Enabled |
| **HSTS Subdomains** | Optional |

**Advanced Tab (Custom Nginx Config):**

Add these headers to ensure Django receives correct information:

```nginx
# Proxy headers for Django
proxy_set_header Host $host;
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;
proxy_set_header X-Forwarded-Host $host;
proxy_set_header X-Forwarded-Port $server_port;

# Increase timeouts for large form imports
proxy_connect_timeout 60s;
proxy_send_timeout 60s;
proxy_read_timeout 60s;

# Buffer settings for file uploads
client_max_body_size 100M;
proxy_buffering off;
```

## 3. DNS Verification

Verify DNS is resolving correctly:

```bash
# Check DNS resolution
nslookup forms.newhaul.com.au

# Should return your NPM server's public IP
# If using internal DNS, should return NPM's internal IP
```

## 4. Test the Setup

### Test SSL Certificate
```bash
curl -I https://forms.newhaul.com.au
```

Should return `200 OK` and show SSL certificate info.

### Test Web Interface

1. Open browser: `https://forms.newhaul.com.au`
2. Should see the form-builder login page
3. Check browser console for errors
4. Log in and verify functionality

### Verify Request Flow

**Request Path:**
```
User Browser (HTTPS)
    ↓
Nginx Proxy Manager (SSL termination)
    ↓
form-builder nginx:8088 (HTTP)
    ↓
Django app:8000 (HTTP)
```

## 5. Troubleshooting

### Still Getting 502 Bad Gateway?

**Check NPM can reach backend:**
```bash
# From NPM host, test connection
curl http://10.187.128.17:8088/health/

# Should return: {"status": "healthy"}
```

**Check form-builder logs:**
```bash
docker logs form-builder --tail 100

# Look for:
# ✅ "Listening at: http://0.0.0.0:8000" - Django running
# ✅ No "DisallowedHost" errors
```

**Check nginx logs:**
```bash
docker logs formbuilder-nginx --tail 100

# Look for:
# ✅ No "upstream timed out" errors
# ✅ Successful proxy_pass to localhost:8000
```

### DisallowedHost Error?

If you see `DisallowedHost at / Invalid HTTP_HOST header: 'forms.newhaul.com.au'`:

**Fix:** Update `ALLOWED_HOSTS` in `docker-compose.yml`:
```yaml
- ALLOWED_HOSTS=forms.newhaul.com.au,10.187.128.17,localhost,127.0.0.1
```

Then restart: `docker-compose restart app`

### CSRF Verification Failed?

If forms show CSRF errors:

**Fix:** Update `CSRF_TRUSTED_ORIGINS` in `docker-compose.yml`:
```yaml
- CSRF_TRUSTED_ORIGINS=https://forms.newhaul.com.au,http://10.187.128.17:8088
```

Then restart: `docker-compose restart app`

### Let's Encrypt Certificate Fails?

**Requirements:**
- Domain must be publicly accessible (port 80/443 open)
- DNS must point to NPM's public IP
- No firewall blocking Let's Encrypt validation

**Alternative:** Use NPM with a custom certificate or self-signed cert for internal use.

## 6. Environment Variables Summary

After setup, your `docker-compose.yml` should have:

```yaml
environment:
  - ALLOWED_HOSTS=forms.newhaul.com.au,10.187.128.17,localhost,127.0.0.1
  - SITE_URL=https://forms.newhaul.com.au
  - CSRF_TRUSTED_ORIGINS=https://forms.newhaul.com.au,http://10.187.128.17:8088
  - CORS_ALLOWED_ORIGINS=https://forms.newhaul.com.au,http://10.187.128.17:8088
  - SECURE_SSL_REDIRECT=False
  - SESSION_COOKIE_SECURE=False
  - CSRF_COOKIE_SECURE=False
```

**Why `False` for cookie security?**
- NPM handles SSL termination
- Backend connection (NPM → Django) is HTTP
- Setting these to `True` would break the proxy setup

## 7. Post-Deployment Checklist

- [ ] DNS resolves to NPM IP
- [ ] NPM proxy host configured with correct backend IP/port
- [ ] SSL certificate installed and valid
- [ ] `docker-compose.yml` updated with domain
- [ ] Containers restarted
- [ ] Can access `https://forms.newhaul.com.au`
- [ ] Can log in successfully
- [ ] Forms load and save correctly
- [ ] File uploads work
- [ ] No console errors

---

**Status:** Ready to deploy  
**Next:** Run the deployment steps above and configure NPM

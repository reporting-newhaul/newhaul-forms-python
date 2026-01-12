# Automatic SSL Certificate Deployment
<!-- Created: 2026-01-12 -->

## Overview

SSL certificates are now **automatically generated** when the nginx container starts.

---

## What Happens Automatically

### On First Start

1. ✅ Nginx container builds with OpenSSL
2. ✅ Self-signed SSL certificate is generated
3. ✅ Certificate stored in `/share/docker/form-builder/ssl/`
4. ✅ Nginx starts with both HTTP and HTTPS

### On Subsequent Starts

- ✅ Uses existing certificates (no regeneration)
- ✅ Certificates persist across container restarts

---

## Access URLs

| Protocol | URL | Status |
|----------|-----|--------|
| **HTTP** | `http://10.187.128.17:8088` | ✅ Works immediately |
| **HTTPS** | `https://10.187.128.17:8443` | ✅ Auto SSL (self-signed) |

---

## Deployment Steps

### Step 1: Update SSL Volume Directory

```bash
ssh admin@10.187.128.17

# Create SSL directory
mkdir -p /share/docker/form-builder/ssl
chmod 777 /share/docker/form-builder/ssl
```

### Step 2: Choose Your Nginx Config

**Option A: HTTP Only (Current - No Changes Needed)**

Keep current `default.conf` - only HTTP on port 8088.

**Option B: HTTP + HTTPS with Auto-Redirect**

Use the new config with automatic SSL:

```bash
# On QNAP
cd /share/Container/form-builder/docker/nginx/conf.d

# Backup current config
cp default.conf default-http-only.conf

# Use SSL config
cp default-with-ssl.conf default.conf
```

### Step 3: Build and Deploy

**On your development machine:**

```bash
cd c:\xampp\htdocs\form-builder

# Build both images
docker build -t cfardella/form-builder:v1.11 -f docker/Dockerfile .
docker build -t cfardella/form-builder-nginx:latest -f docker/Dockerfile.nginx .

# Push to Docker Hub
docker push cfardella/form-builder:v1.11
docker push cfardella/form-builder-nginx:latest
```

**On QNAP:**

```bash
cd /share/Container/form-builder/docker

# Pull new images
docker-compose pull

# Recreate containers
docker-compose up -d --build

# Watch SSL generation
docker logs -f formbuilder-nginx
```

### Step 4: Verify

```bash
# Check SSL certificates were generated
ls -la /share/docker/form-builder/ssl/

# Should show:
# fullchain.pem
# privkey.pem

# Test HTTP
curl -I http://10.187.128.17:8088/health/

# Test HTTPS
curl -k -I https://10.187.128.17:8443/health/
```

---

## Expected Nginx Startup Logs

```
==========================================
Nginx - Starting with SSL Support
==========================================

Generating self-signed SSL certificates...
✓ SSL certificates generated
  Certificate: /etc/nginx/ssl/fullchain.pem
  Private Key: /etc/nginx/ssl/privkey.pem

Note: This is a self-signed certificate. Browsers will show a warning.
      Click 'Advanced' → 'Proceed' to accept the certificate.

Starting Nginx...

/docker-entrypoint.sh: Configuration complete; ready for start up
```

---

## Browser Certificate Warning

When accessing `https://10.187.128.17:8443`, you'll see a warning:

### Chrome/Edge
1. Click **Advanced**
2. Click **Proceed to 10.187.128.17 (unsafe)**

### Firefox
1. Click **Advanced**
2. Click **Accept the Risk and Continue**

This is normal for self-signed certificates. The connection IS encrypted.

---

## Trust Certificate Permanently (Optional)

### Windows

1. Access `https://10.187.128.17:8443`
2. Click padlock icon → **Certificate is not valid**
3. Click **Details** → **Copy to File**
4. Save as `form-builder.cer`
5. Double-click the file
6. Click **Install Certificate**
7. Choose **Local Machine**
8. Select **Trusted Root Certification Authorities**
9. Click **OK** → **Finish**
10. Restart browser

### macOS

```bash
# Download certificate
curl -k https://10.187.128.17:8443 2>&1 | \
  openssl s_client -connect 10.187.128.17:8443 -showcerts | \
  openssl x509 -outform PEM > form-builder.pem

# Add to keychain
sudo security add-trusted-cert -d -r trustRoot \
  -k /Library/Keychains/System.keychain form-builder.pem
```

### Linux

```bash
# Download certificate
echo -n | openssl s_client -connect 10.187.128.17:8443 | \
  sed -ne '/-BEGIN CERTIFICATE-/,/-END CERTIFICATE-/p' > form-builder.crt

# Add to trusted certificates
sudo cp form-builder.crt /usr/local/share/ca-certificates/
sudo update-ca-certificates
```

---

## Files Created

| File | Purpose |
|------|---------|
| `docker/Dockerfile.nginx` | Custom nginx image with SSL support |
| `docker/generate-ssl-certs.sh` | SSL certificate generation script |
| `docker/nginx-entrypoint.sh` | Custom entrypoint for nginx |
| `docker/nginx/conf.d/default-with-ssl.conf` | Nginx config with HTTPS |
| `docker/setup-volumes-with-ssl.sh` | Volume setup including SSL directory |

---

## Configuration Details

### SSL Certificate Details

- **Type:** Self-signed X.509
- **Validity:** 365 days
- **Algorithm:** RSA 2048-bit
- **Subject:** C=AU, ST=WA, L=Perth, O=Form Builder, CN=10.187.128.17
- **SAN:** IP:10.187.128.17

### Nginx SSL Settings

```nginx
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:...';
ssl_session_timeout 1d;
ssl_session_cache shared:SSL:50m;
```

### Certificate Storage

- **Container Path:** `/etc/nginx/ssl/`
- **Host Path:** `/share/docker/form-builder/ssl/`
- **Persists:** Yes (bind mount)

---

## Behavior Options

### Option 1: HTTP Only (Default - No Changes)

**Current setup** - just HTTP on port 8088.

```
http://10.187.128.17:8088 → Django App ✅
```

### Option 2: HTTP + HTTPS (Both Work)

Replace `default.conf` with `default-with-ssl.conf` (without redirect).

```
http://10.187.128.17:8088 → Django App ✅
https://10.187.128.17:8443 → Django App ✅
```

### Option 3: HTTPS Only with Auto-Redirect

Use `default-with-ssl.conf` as-is (has redirect in HTTP block).

```
http://10.187.128.17:8088 → Redirects to HTTPS
https://10.187.128.17:8443 → Django App ✅
```

---

## Replacing with Real Certificate

To use a real certificate (from Let's Encrypt or purchased):

```bash
# On QNAP
cd /share/docker/form-builder/ssl

# Backup auto-generated certs
mv fullchain.pem fullchain.pem.self-signed
mv privkey.pem privkey.pem.self-signed

# Copy your real certificates
cp /path/to/your/fullchain.pem .
cp /path/to/your/privkey.pem .

# Set permissions
chmod 644 fullchain.pem
chmod 600 privkey.pem

# Restart nginx
docker restart formbuilder-nginx
```

---

## Troubleshooting

### Certificates Not Generated

```bash
# Check nginx logs
docker logs formbuilder-nginx | head -20

# Manually generate
docker exec formbuilder-nginx /generate-ssl-certs.sh

# Check permissions
ls -la /share/docker/form-builder/ssl/
```

### Permission Denied

```bash
# Fix SSL directory permissions
chmod 777 /share/docker/form-builder/ssl/

# Restart nginx
docker restart formbuilder-nginx
```

### Certificate Expired (After 365 Days)

```bash
# Delete old certificates
rm /share/docker/form-builder/ssl/*.pem

# Restart nginx (will regenerate)
docker restart formbuilder-nginx
```

---

## Summary

**What Changed:**
- ✅ Custom nginx Dockerfile with OpenSSL
- ✅ Automatic SSL certificate generation script
- ✅ SSL volume mount added
- ✅ HTTPS config available (port 8443)

**What You Need to Do:**
1. Create `/share/docker/form-builder/ssl/` directory
2. Build new nginx image
3. Choose HTTP-only or HTTPS config
4. Deploy

**Access:**
- HTTP: `http://10.187.128.17:8088` (always works)
- HTTPS: `https://10.187.128.17:8443` (after SSL setup)

---

**Status:** ✅ Ready for deployment  
**Certificate:** Auto-generated self-signed  
**Validity:** 365 days  
**Browser Warning:** Yes (can be trusted permanently)

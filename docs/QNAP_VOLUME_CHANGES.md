# QNAP Volume Path Changes
<!-- Created: 2026-01-12 -->
<!-- Description: Summary of volume path changes to /share/docker/form-builder/ -->

## Changes Applied

All Docker volumes have been updated to use bind mounts to `/share/docker/form-builder/` on your QNAP NAS.

---

## Updated Files

### 1. `docker/docker-compose.yml`

**App Service Volumes:**
```yaml
volumes:
  - /share/docker/form-builder/static:/app/static
  - /share/docker/form-builder/media:/app/media
  - /share/docker/form-builder/logs:/app/logs
```

**Nginx Service Volumes:**
```yaml
volumes:
  - /share/docker/form-builder/static:/app/static:ro
  - /share/docker/form-builder/media:/app/media:ro
```

**Redis Service Volumes:**
```yaml
volumes:
  - /share/docker/form-builder/redis:/data
```

### 2. `docker/setup-volumes.sh`

Updated base path:
```bash
BASE_PATH="/share/docker/form-builder"
```

### 3. Documentation

- ✅ Created: `docs/QNAP_VOLUME_SETUP_UPDATED.md`
- ✅ Updated: Docker Compose comments with correct paths

---

## Before Deployment

**Required one-time setup on QNAP:**

```bash
# SSH into QNAP
ssh admin@10.187.128.17

# Create directories
mkdir -p /share/docker/form-builder/{static,media,logs,redis}

# Set permissions
chmod -R 755 /share/docker/form-builder/

# Verify
ls -la /share/docker/form-builder/
```

**Expected output:**
```
drwxr-xr-x  static
drwxr-xr-x  media
drwxr-xr-x  logs
drwxr-xr-x  redis
```

---

## Volume Paths Summary

| Purpose | Container Path | QNAP Host Path |
|---------|---------------|----------------|
| Static files | `/app/static` | `/share/docker/form-builder/static` |
| User uploads | `/app/media` | `/share/docker/form-builder/media` |
| App logs | `/app/logs` | `/share/docker/form-builder/logs` |
| Redis data | `/data` | `/share/docker/form-builder/redis` |

---

## Deployment Steps

1. **Setup volumes** (one-time):
   ```bash
   cd /share/Container/form-builder/docker
   chmod +x setup-volumes.sh
   ./setup-volumes.sh
   ```

2. **Deploy**:
   ```bash
   docker-compose up -d
   ```

3. **Verify**:
   ```bash
   docker-compose exec app ls -la /app/media
   docker-compose exec app ls -la /app/static
   docker-compose exec redis ls -la /data
   ```

---

## Benefits

✅ **Direct Access** - Files accessible via QNAP File Station  
✅ **Easy Backup** - Standard QNAP backup tools work  
✅ **Performance** - Native file system I/O  
✅ **Monitoring** - Standard disk usage monitoring  
✅ **No Volume Management** - No Docker volume overhead  

---

## Status

- [x] `docker-compose.yml` updated with `/share/docker/form-builder/` paths
- [x] `setup-volumes.sh` updated with correct base path
- [x] Documentation created
- [ ] **TODO: Create directories on QNAP before deployment**
- [ ] **TODO: Deploy and verify**

---

**Base Path:** `/share/docker/form-builder/`  
**Updated:** 2026-01-12  
**Status:** ✅ Ready for deployment (after volume setup)

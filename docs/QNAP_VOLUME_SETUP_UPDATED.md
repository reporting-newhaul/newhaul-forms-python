# QNAP Volume Setup - Quick Guide
<!-- Created: 2026-01-12 -->
<!-- Description: Setup guide for /share/docker/form-builder/ volumes on QNAP NAS -->

## Volume Path: `/share/docker/form-builder/`

All Docker volumes are configured to use bind mounts to `/share/docker/form-builder/` on your QNAP NAS.

---

## Quick Setup

### One Command Setup

```bash
# SSH into QNAP
ssh admin@10.187.128.17

# Create all directories
mkdir -p /share/docker/form-builder/{static,media,logs,redis}

# Set permissions
chmod -R 755 /share/docker/form-builder/

# Verify
ls -la /share/docker/form-builder/
```

### Or Use the Setup Script

```bash
# From your project directory
cd /share/Container/form-builder/docker

# Make script executable
chmod +x setup-volumes.sh

# Run setup
./setup-volumes.sh
```

---

## Directory Structure

```
/share/docker/form-builder/
├── static/          → Static files (CSS, JS, images)
├── media/           → User uploads (form responses, files)
├── logs/            → Application logs
└── redis/           → Redis persistence data
```

---

## Volume Mappings

| Container Path | QNAP Host Path |
|----------------|----------------|
| `/app/static` | `/share/docker/form-builder/static` |
| `/app/media` | `/share/docker/form-builder/media` |
| `/app/logs` | `/share/docker/form-builder/logs` |
| `/data` (redis) | `/share/docker/form-builder/redis` |

---

## Verification

```bash
# Check directories exist
ls -la /share/docker/form-builder/

# Test write permissions
touch /share/docker/form-builder/media/test.txt
rm /share/docker/form-builder/media/test.txt

# After deployment, check mounts
docker-compose exec app ls -la /app/media
docker-compose exec app ls -la /app/static
```

---

## Backup

```bash
# Backup all volumes
tar -czf formbuilder-volumes-$(date +%Y%m%d).tar.gz /share/docker/form-builder/

# Backup just media (most important)
tar -czf formbuilder-media-$(date +%Y%m%d).tar.gz /share/docker/form-builder/media/
```

---

## Troubleshooting

### Permission Issues

```bash
# Fix permissions
chmod -R 777 /share/docker/form-builder/media/
chmod -R 777 /share/docker/form-builder/logs/

# Or change ownership
chown -R admin:administrators /share/docker/form-builder/
```

### Directory Not Found Error

```bash
# Recreate directories
mkdir -p /share/docker/form-builder/{static,media,logs,redis}
chmod -R 755 /share/docker/form-builder/
```

---

## Disk Usage Monitoring

```bash
# Check volume sizes
du -sh /share/docker/form-builder/*

# Total usage
du -sh /share/docker/form-builder/
```

---

**Base Path:** `/share/docker/form-builder/`  
**Setup Time:** ~1 minute  
**Required:** Before first deployment  
**Status:** ✅ Ready

# Quick Fix: Permission Denied Error

**Error:** `PermissionError: [Errno 13] Permission denied: '/app/media/responses/30'`

## Immediate Fix (Run on Server)

### Option 1: Fix from Inside Container (Recommended)

```bash
# Fix permissions as root inside container
docker exec -u root form-builder chmod -R 755 /app/media
docker exec -u root form-builder chown -R formbuilder:formbuilder /app/media
```

### Option 2: Fix on Host (if using bind mounts)

```bash
# Get container user info
docker exec form-builder id
# Output: uid=999(formbuilder) gid=999(formbuilder)

# Fix permissions on host
chmod -R 755 /share/docker/form-builder/media
chown -R 999:999 /share/docker/form-builder/media
```

### Option 3: Quick Permissive Fix (Less Secure)

```bash
# Make directory world-writable (quick fix, less secure)
docker exec -u root form-builder chmod -R 777 /app/media
```

## Verify Fix

```bash
# Test write access
docker exec form-builder touch /app/media/test.txt
docker exec form-builder rm /app/media/test.txt

# Check logs
docker logs form-builder | grep FILE-UPLOAD | tail -20
```

## Root Cause

The directory `/app/media/responses/30` was created by a different user (likely root or host user), but the container runs as `formbuilder` user and can't write to directories owned by others.

## Permanent Solution

Ensure the media directory is created with correct permissions:

1. **In docker-compose.yml**, ensure volumes are properly configured
2. **On first deployment**, run the fix script before starting containers
3. **In entrypoint.sh**, add permission fix on startup (if needed)

## Updated Code

The code has been updated to:
- Check permissions on each parent directory
- Attempt to fix permissions automatically (if possible)
- Provide clearer error messages with fix instructions

After deploying v1.26, the error messages will include specific instructions for fixing permissions.

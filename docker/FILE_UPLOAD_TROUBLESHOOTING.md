# File Upload Troubleshooting Guide

**Updated:** 2026-02-09

## Problem: 500 Error on File Uploads

If you're seeing a 500 error when users try to upload files, this is typically a **permissions issue** with the media directory.

### Symptoms

- HTTP 500 error on `POST /api/forms/{slug}/upload/`
- Nginx warning: "a client request body is buffered to a temporary file"
- No error details in response (silent failure)

### Quick Fix

Run the diagnostic script first to identify the issue:

```bash
# On your QNAP NAS (or wherever Docker is running)
cd /share/docker/form-builder/docker
chmod +x diagnose-file-upload.sh
./diagnose-file-upload.sh
```

Then fix permissions:

```bash
chmod +x fix-media-permissions.sh
./fix-media-permissions.sh
```

### Manual Fix Steps

1. **Check if media directory exists:**
   ```bash
   ls -la /share/docker/form-builder/media
   ```

2. **Create directory if missing:**
   ```bash
   mkdir -p /share/docker/form-builder/media/responses
   ```

3. **Fix permissions (choose one method):**

   **Method A: Permissive (777) - Quick but less secure:**
   ```bash
   chmod -R 777 /share/docker/form-builder/media
   ```

   **Method B: Proper permissions (755) - Recommended:**
   ```bash
   chmod -R 755 /share/docker/form-builder/media
   ```

4. **Check container user:**
   ```bash
   docker exec form-builder id
   ```
   
   If the container runs as a specific UID/GID (e.g., 1000:1000), change ownership:
   ```bash
   chown -R 1000:1000 /share/docker/form-builder/media
   ```

5. **Test write access:**
   ```bash
   docker exec form-builder touch /app/media/test.txt
   docker exec form-builder rm /app/media/test.txt
   ```

### Debugging with Enhanced Logging

The updated `FileUploadView` now includes comprehensive logging. To see detailed logs:

```bash
# Watch logs in real-time
docker logs -f form-builder | grep FILE-UPLOAD

# Or view all logs
docker logs form-builder --tail 100
```

You'll see logs like:
```
📤 [FILE-UPLOAD] Starting upload for form slug: my-form
📋 [FILE-UPLOAD] Looking up form: my-form
✅ [FILE-UPLOAD] Form found: ID=1, Title=My Form
📦 [FILE-UPLOAD] Request data - question_id: 123, response_id: 456
📄 [FILE-UPLOAD] File received: name=document.pdf, size=12345 bytes
...
❌ [FILE-UPLOAD] Failed to create upload directory: Permission denied
```

### Common Issues

#### 1. Directory Doesn't Exist
**Error:** `MEDIA_ROOT does not exist`
**Fix:** Create the directory:
```bash
mkdir -p /share/docker/form-builder/media/responses
chmod 755 /share/docker/form-builder/media
```

#### 2. Permission Denied
**Error:** `Failed to create upload directory` or `Upload directory is not writable`
**Fix:** 
```bash
chmod -R 755 /share/docker/form-builder/media
# Or if needed:
chmod -R 777 /share/docker/form-builder/media
```

#### 3. Wrong Ownership
**Error:** Container user can't write
**Fix:** Check container user and fix ownership:
```bash
# Find container user
docker exec form-builder id
# Output: uid=1000(app) gid=1000(app)

# Fix ownership
chown -R 1000:1000 /share/docker/form-builder/media
```

#### 4. Volume Mount Issue
**Error:** Directory exists but container can't see it
**Fix:** Check docker-compose.yml volume mount:
```yaml
volumes:
  - /share/docker/form-builder/media:/app/media
```

Restart container:
```bash
docker-compose restart app
```

### Verification

After fixing permissions, test the upload:

1. **Check logs are working:**
   ```bash
   docker logs form-builder | grep FILE-UPLOAD | tail -20
   ```

2. **Try uploading a file through the form**

3. **Check if file was created:**
   ```bash
   ls -la /share/docker/form-builder/media/responses/
   ```

### Nginx Configuration

Ensure nginx has proper upload size limits:

```nginx
# In docker/nginx/conf.d/default.conf
client_max_body_size 10M;  # Adjust as needed
```

### Production Checklist

- [ ] Media directory exists: `/share/docker/form-builder/media`
- [ ] Directory is writable: `test -w /share/docker/form-builder/media`
- [ ] Container can write: `docker exec form-builder touch /app/media/test.txt`
- [ ] Nginx can read: `docker exec formbuilder-nginx ls /app/media`
- [ ] Logs show successful uploads: `docker logs form-builder | grep "Upload completed"`
- [ ] Files appear in directory after upload

### Still Having Issues?

1. **Check Django logs:**
   ```bash
   docker logs form-builder --tail 200
   ```

2. **Check nginx logs:**
   ```bash
   docker logs formbuilder-nginx --tail 200
   ```

3. **Test Django shell:**
   ```bash
   docker exec -it form-builder python manage.py shell
   ```
   ```python
   from django.conf import settings
   import os
   
   print(f"MEDIA_ROOT: {settings.MEDIA_ROOT}")
   print(f"Exists: {os.path.exists(settings.MEDIA_ROOT)}")
   print(f"Writable: {os.access(settings.MEDIA_ROOT, os.W_OK)}")
   
   # Test write
   test_file = os.path.join(settings.MEDIA_ROOT, 'test.txt')
   with open(test_file, 'w') as f:
       f.write('test')
   print(f"Write test: {os.path.exists(test_file)}")
   os.remove(test_file)
   ```

4. **Check file system:**
   ```bash
   df -h /share/docker/form-builder/media  # Check disk space
   mount | grep docker  # Check mount points
   ```

### Security Note

While `chmod 777` fixes permissions quickly, it's less secure. For production:

1. Identify the container user: `docker exec form-builder id`
2. Set proper ownership: `chown -R <uid>:<gid> /share/docker/form-builder/media`
3. Use `chmod 755` for directories and `644` for files
4. Consider using Docker named volumes instead of bind mounts for better permission handling

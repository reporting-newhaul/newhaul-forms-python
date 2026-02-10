#!/bin/bash
# =============================================================================
# File Upload Diagnostic Script
# Updated: 2026-02-09
# Description: Diagnoses file upload issues by checking permissions, directories, and Docker setup
# =============================================================================

set -e

BASE_PATH="/share/docker/form-builder"
MEDIA_PATH="${BASE_PATH}/media"
CONTAINER_NAME="form-builder"

echo "🔍 File Upload Diagnostic Tool"
echo "================================"
echo ""

# Check if container is running
echo "1️⃣ Checking Docker container..."
if docker ps | grep -q "$CONTAINER_NAME"; then
    echo "   ✅ Container '$CONTAINER_NAME' is running"
else
    echo "   ❌ Container '$CONTAINER_NAME' is NOT running"
    exit 1
fi

# Check media directory exists
echo ""
echo "2️⃣ Checking media directory..."
if [ -d "$MEDIA_PATH" ]; then
    echo "   ✅ Media directory exists: $MEDIA_PATH"
else
    echo "   ❌ Media directory does NOT exist: $MEDIA_PATH"
    echo "   Creating it now..."
    mkdir -p "$MEDIA_PATH"
    chmod 755 "$MEDIA_PATH"
fi

# Check permissions
echo ""
echo "3️⃣ Checking permissions..."
PERMS=$(stat -c "%a" "$MEDIA_PATH" 2>/dev/null || stat -f "%OLp" "$MEDIA_PATH" 2>/dev/null || echo "unknown")
echo "   📊 Media directory permissions: $PERMS"

if [ -w "$MEDIA_PATH" ]; then
    echo "   ✅ Directory is writable"
else
    echo "   ❌ Directory is NOT writable"
fi

# Check ownership
echo ""
echo "4️⃣ Checking ownership..."
OWNER=$(stat -c "%U:%G" "$MEDIA_PATH" 2>/dev/null || stat -f "%Su:%Sg" "$MEDIA_PATH" 2>/dev/null || echo "unknown")
echo "   👤 Owner: $OWNER"

# Check container user
echo ""
echo "5️⃣ Checking container user..."
CONTAINER_USER=$(docker exec "$CONTAINER_NAME" id 2>/dev/null || echo "unknown")
echo "   👤 Container user: $CONTAINER_USER"

# Check if container can write to media directory
echo ""
echo "6️⃣ Testing container write access..."
TEST_FILE="${MEDIA_PATH}/.write_test_$(date +%s)"
if docker exec "$CONTAINER_NAME" touch "$TEST_FILE" 2>/dev/null; then
    echo "   ✅ Container can write to media directory"
    rm -f "$TEST_FILE"
else
    echo "   ❌ Container CANNOT write to media directory"
    echo "   Error: $(docker exec "$CONTAINER_NAME" touch "$TEST_FILE" 2>&1 || true)"
fi

# Check MEDIA_ROOT setting
echo ""
echo "7️⃣ Checking Django MEDIA_ROOT setting..."
MEDIA_ROOT=$(docker exec "$CONTAINER_NAME" python -c "from django.conf import settings; print(settings.MEDIA_ROOT)" 2>/dev/null || echo "unknown")
echo "   📁 MEDIA_ROOT: $MEDIA_ROOT"

# Check if MEDIA_ROOT exists in container
if docker exec "$CONTAINER_NAME" test -d "$MEDIA_ROOT" 2>/dev/null; then
    echo "   ✅ MEDIA_ROOT directory exists in container"
else
    echo "   ❌ MEDIA_ROOT directory does NOT exist in container"
fi

# Check if MEDIA_ROOT is writable in container
if docker exec "$CONTAINER_NAME" test -w "$MEDIA_ROOT" 2>/dev/null; then
    echo "   ✅ MEDIA_ROOT is writable in container"
else
    echo "   ❌ MEDIA_ROOT is NOT writable in container"
fi

# Check volume mount
echo ""
echo "8️⃣ Checking volume mount..."
MOUNT_INFO=$(docker inspect "$CONTAINER_NAME" --format '{{range .Mounts}}{{.Source}} -> {{.Destination}} ({{.Type}}){{"\n"}}{{end}}' | grep media || echo "not found")
echo "   📦 Mount: $MOUNT_INFO"

# Check nginx configuration
echo ""
echo "9️⃣ Checking nginx configuration..."
if docker exec formbuilder-nginx test -d /app/media 2>/dev/null; then
    echo "   ✅ Nginx can see /app/media"
else
    echo "   ❌ Nginx cannot see /app/media"
fi

# Summary
echo ""
echo "================================"
echo "📋 Summary"
echo "================================"
echo ""
echo "If you see any ❌ errors above, fix them using:"
echo "  ./docker/fix-media-permissions.sh"
echo ""
echo "To view detailed logs during upload:"
echo "  docker logs -f form-builder | grep FILE-UPLOAD"
echo ""
echo "To test upload manually:"
echo "  docker exec form-builder python manage.py shell"
echo "  >>> from django.core.files.uploadedfile import SimpleUploadedFile"
echo "  >>> f = SimpleUploadedFile('test.txt', b'content')"
echo "  >>> from django.conf import settings"
echo "  >>> import os"
echo "  >>> test_path = os.path.join(settings.MEDIA_ROOT, 'test.txt')"
echo "  >>> with open(test_path, 'wb') as dest:"
echo "  ...     dest.write(b'test')"
echo ""

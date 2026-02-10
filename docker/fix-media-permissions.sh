#!/bin/bash
# =============================================================================
# Fix Media Directory Permissions (Host Script)
# Updated: 2026-02-09
# Description: Fixes permissions for media directory to allow file uploads
# Run this on the HOST (QNAP/server), not inside the container
# =============================================================================

set -e

BASE_PATH="/share/docker/form-builder"
MEDIA_PATH="${BASE_PATH}/media"
CONTAINER_NAME="form-builder"

echo "🔧 Fixing media directory permissions..."
echo ""

# Check if container is running
if ! docker ps | grep -q "$CONTAINER_NAME"; then
    echo "⚠️  Container '$CONTAINER_NAME' is not running"
    echo "   Starting container first..."
    docker start "$CONTAINER_NAME" 2>/dev/null || true
    sleep 2
fi

# Get container user info
echo "📋 Checking container user..."
CONTAINER_USER=$(docker exec "$CONTAINER_NAME" id 2>/dev/null || echo "unknown")
echo "   Container user: $CONTAINER_USER"

# Extract UID and GID
CONTAINER_UID=$(docker exec "$CONTAINER_NAME" id -u 2>/dev/null || echo "")
CONTAINER_GID=$(docker exec "$CONTAINER_NAME" id -g 2>/dev/null || echo "")

echo ""
echo "📁 Checking media directory..."

# Check if directory exists
if [ ! -d "$MEDIA_PATH" ]; then
    echo "📁 Creating media directory: $MEDIA_PATH"
    mkdir -p "$MEDIA_PATH"
fi

# Create responses subdirectory if it doesn't exist
RESPONSES_PATH="${MEDIA_PATH}/responses"
if [ ! -d "$RESPONSES_PATH" ]; then
    echo "📁 Creating responses directory: $RESPONSES_PATH"
    mkdir -p "$RESPONSES_PATH"
fi

# Set permissions (755 for directories)
echo ""
echo "🔐 Setting permissions on $MEDIA_PATH"
chmod -R 755 "$MEDIA_PATH"

# Set ownership if we have UID/GID
if [ -n "$CONTAINER_UID" ] && [ -n "$CONTAINER_GID" ]; then
    echo "👤 Setting ownership to container user (UID:$CONTAINER_UID GID:$CONTAINER_GID)..."
    chown -R "$CONTAINER_UID:$CONTAINER_GID" "$MEDIA_PATH" 2>/dev/null || {
        echo "⚠️  Could not change ownership (may need sudo)"
        echo "   Try: sudo chown -R $CONTAINER_UID:$CONTAINER_GID $MEDIA_PATH"
    }
else
    echo "⚠️  Could not determine container UID/GID"
    echo "   You may need to set ownership manually"
fi

# Also fix permissions inside container (as root)
echo ""
echo "🔧 Fixing permissions inside container (as root)..."
docker exec -u root "$CONTAINER_NAME" chmod -R 755 /app/media 2>/dev/null && echo "✅ Container permissions fixed" || echo "⚠️  Could not fix container permissions"

# Try to set ownership inside container (if formbuilder user exists)
docker exec -u root "$CONTAINER_NAME" chown -R formbuilder:formbuilder /app/media 2>/dev/null && echo "✅ Container ownership fixed" || echo "⚠️  Could not fix container ownership"

# Check current permissions
echo ""
echo "📊 Current permissions (host):"
ls -ld "$MEDIA_PATH"
if [ -d "$RESPONSES_PATH" ]; then
    ls -ld "$RESPONSES_PATH"
fi

# Test write access from container
echo ""
echo "🧪 Testing write access from container..."
TEST_FILE="/app/media/.write_test_$(date +%s)"
if docker exec "$CONTAINER_NAME" touch "$TEST_FILE" 2>/dev/null; then
    echo "✅ Container can write to media directory"
    docker exec "$CONTAINER_NAME" rm -f "$TEST_FILE"
else
    echo "❌ Container CANNOT write to media directory"
    echo ""
    echo "💡 Additional steps to try:"
    echo "   1. Run as root: sudo chmod -R 777 $MEDIA_PATH"
    echo "   2. Or fix ownership: sudo chown -R $CONTAINER_UID:$CONTAINER_GID $MEDIA_PATH"
    echo "   3. Check volume mount: docker inspect $CONTAINER_NAME | grep -A 10 Mounts"
fi

echo ""
echo "✅ Permissions fix complete!"

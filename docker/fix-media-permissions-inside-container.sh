#!/bin/bash
# =============================================================================
# Fix Media Directory Permissions (Run Inside Container)
# Updated: 2026-02-09
# Description: Fixes permissions for media directory from inside the container
# Run this inside the form-builder container
# =============================================================================

set -e

MEDIA_PATH="/app/media"

echo "🔧 Fixing media directory permissions inside container..."
echo ""

# Check if running as root (we'll need root to fix permissions)
if [ "$(id -u)" != "0" ]; then
    echo "⚠️  Running as non-root user. Attempting to fix what we can..."
    echo "   (Some fixes may require root - run container with --user root if needed)"
    echo ""
fi

# Check if directory exists
if [ ! -d "$MEDIA_PATH" ]; then
    echo "📁 Creating media directory: $MEDIA_PATH"
    mkdir -p "$MEDIA_PATH"
fi

# Create responses directory if it doesn't exist
RESPONSES_PATH="${MEDIA_PATH}/responses"
if [ ! -d "$RESPONSES_PATH" ]; then
    echo "📁 Creating responses directory: $RESPONSES_PATH"
    mkdir -p "$RESPONSES_PATH"
fi

# Try to fix permissions (will fail if not root, but worth trying)
echo "🔐 Attempting to fix permissions..."
if [ "$(id -u)" = "0" ]; then
    # Running as root - can fix permissions
    chmod -R 755 "$MEDIA_PATH"
    chown -R formbuilder:formbuilder "$MEDIA_PATH" 2>/dev/null || true
    echo "✅ Permissions fixed (running as root)"
else
    # Not root - try chmod only (won't work if we don't own the files)
    chmod -R 755 "$MEDIA_PATH" 2>/dev/null && echo "✅ Permissions updated" || echo "⚠️  Could not update permissions (may need root)"
fi

# Check current permissions
echo ""
echo "📊 Current permissions:"
ls -ld "$MEDIA_PATH"
if [ -d "$RESPONSES_PATH" ]; then
    ls -ld "$RESPONSES_PATH"
fi

# Check if writable
echo ""
if [ -w "$MEDIA_PATH" ]; then
    echo "✅ Media directory is writable"
else
    echo "❌ Media directory is NOT writable"
    echo ""
    echo "💡 To fix this, run on the HOST (not in container):"
    echo "   docker exec -u root form-builder chmod -R 755 /app/media"
    echo "   docker exec -u root form-builder chown -R formbuilder:formbuilder /app/media"
    echo ""
    echo "   Or if using volumes on host:"
    echo "   chmod -R 755 /share/docker/form-builder/media"
    echo "   chown -R <uid>:<gid> /share/docker/form-builder/media"
    echo "   (Get uid/gid with: docker exec form-builder id)"
fi

echo ""
echo "✅ Diagnostic complete!"

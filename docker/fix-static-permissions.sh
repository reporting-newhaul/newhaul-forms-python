#!/bin/bash
# =============================================================================
# Fix Static Files Permissions on QNAP
# Created: 2026-01-12
# =============================================================================

echo "Fixing static files permissions..."

# Remove old static files (owned by root from build)
rm -rf /share/docker/form-builder/static/*

# Set permissions (make writable by all)
chmod -R 777 /share/docker/form-builder/static/

echo "✓ Permissions fixed"
echo ""
echo "Now restart the form-builder container:"
echo "  docker restart form-builder"

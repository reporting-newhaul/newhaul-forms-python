#!/bin/bash
# =============================================================================
# Form Builder - QNAP Volume Setup Script
# Created: 2026-01-12
# Description: Creates required /share/docker/ directories on QNAP NAS
# =============================================================================

set -e

echo "=================================="
echo "Form Builder - Volume Setup"
echo "=================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Base path
BASE_PATH="/share/docker/form-builder"

# Required directories
DIRECTORIES=(
    "static"
    "media"
    "logs"
    "redis"
)

echo "Creating directories under: $BASE_PATH"
echo ""

# Create base directory if it doesn't exist
if [ ! -d "$BASE_PATH" ]; then
    echo -e "${YELLOW}Creating base directory: $BASE_PATH${NC}"
    mkdir -p "$BASE_PATH"
fi

# Create all required directories
for dir in "${DIRECTORIES[@]}"; do
    FULL_PATH="$BASE_PATH/$dir"
    
    if [ -d "$FULL_PATH" ]; then
        echo -e "${GREEN}✓${NC} $FULL_PATH (already exists)"
    else
        mkdir -p "$FULL_PATH"
        echo -e "${GREEN}✓${NC} $FULL_PATH (created)"
    fi
done

echo ""
echo "Setting permissions..."

# Set permissions (755 = rwxr-xr-x)
chmod -R 755 "$BASE_PATH"
echo -e "${GREEN}✓${NC} Permissions set to 755"

echo ""
echo "Verifying setup..."
echo ""

# Verify each directory
ALL_OK=true
for dir in "${DIRECTORIES[@]}"; do
    FULL_PATH="$BASE_PATH/$dir"
    
    if [ -d "$FULL_PATH" ] && [ -w "$FULL_PATH" ]; then
        echo -e "${GREEN}✓${NC} $FULL_PATH - OK"
    else
        echo -e "${RED}✗${NC} $FULL_PATH - FAILED"
        ALL_OK=false
    fi
done

echo ""
echo "Directory structure:"
ls -la "$BASE_PATH/"

echo ""
if [ "$ALL_OK" = true ]; then
    echo -e "${GREEN}=================================="
    echo "✓ Setup completed successfully!"
    echo "==================================${NC}"
    echo ""
    echo "You can now deploy Form Builder with:"
    echo "  cd /share/Container/form-builder/docker"
    echo "  docker-compose up -d"
else
    echo -e "${RED}=================================="
    echo "✗ Setup encountered errors"
    echo "==================================${NC}"
    echo ""
    echo "Please fix the issues above and run this script again."
    exit 1
fi

echo ""
echo "Volume paths configured:"
echo "  Static files:  $BASE_PATH/static"
echo "  Media uploads: $BASE_PATH/media"
echo "  Logs:          $BASE_PATH/logs"
echo "  Redis data:    $BASE_PATH/redis"
echo ""

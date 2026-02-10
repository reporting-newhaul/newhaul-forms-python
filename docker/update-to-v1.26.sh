#!/bin/bash
# =============================================================================
# Update to v1.26 - Server Side Script
# Updated: 2026-02-09
# Description: Updates running containers to v1.26 on the server
# Run this on your QNAP/server where Docker is running
# =============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}=================================="
echo "Update to v1.26"
echo "File Upload Debugging Update"
echo "==================================${NC}"
echo ""

# Check if docker-compose.yml exists
if [ ! -f "docker-compose.yml" ]; then
    echo -e "${RED}Error: docker-compose.yml not found${NC}"
    echo "Please run this script from the directory containing docker-compose.yml"
    exit 1
fi

# Step 1: Pull new images
echo -e "${YELLOW}Step 1: Pulling new images (v1.26)...${NC}"
docker-compose pull
echo -e "${GREEN}✓ Images pulled${NC}"
echo ""

# Step 2: Stop containers
echo -e "${YELLOW}Step 2: Stopping containers...${NC}"
docker-compose stop
echo -e "${GREEN}✓ Containers stopped${NC}"
echo ""

# Step 3: Start containers with new images
echo -e "${YELLOW}Step 3: Starting containers with v1.26...${NC}"
docker-compose up -d
echo -e "${GREEN}✓ Containers started${NC}"
echo ""

# Step 4: Wait for health checks
echo -e "${YELLOW}Step 4: Waiting for services to be healthy (30s)...${NC}"
sleep 30
echo -e "${GREEN}✓ Services ready${NC}"
echo ""

# Step 5: Check status
echo -e "${YELLOW}Step 5: Checking container status...${NC}"
docker-compose ps
echo ""

# Step 6: Show logs
echo -e "${YELLOW}Step 6: Recent logs (last 20 lines)...${NC}"
docker-compose logs --tail=20 app
echo ""

echo -e "${GREEN}=================================="
echo "Update Complete!"
echo "==================================${NC}"
echo ""
echo "To monitor file upload logs:"
echo "  docker-compose logs -f app | grep FILE-UPLOAD"
echo ""
echo "To run diagnostics:"
echo "  chmod +x diagnose-file-upload.sh"
echo "  ./diagnose-file-upload.sh"
echo ""

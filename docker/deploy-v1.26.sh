#!/bin/bash
# =============================================================================
# Deploy v1.26 - File Upload Debugging Update
# Updated: 2026-02-09
# Description: Builds and deploys v1.26 with file upload debugging improvements
# =============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}=================================="
echo "Form Builder v1.26 Deployment"
echo "File Upload Debugging Update"
echo "==================================${NC}"
echo ""

# Check if running from project root
if [ ! -f "docker/docker-compose.yml" ]; then
    echo -e "${RED}Error: Must run from project root directory${NC}"
    exit 1
fi

# Step 1: Build Django app image
echo -e "${YELLOW}Step 1: Building Django app image (v1.26)...${NC}"
docker build -f docker/Dockerfile -t cfardella/form-builder:v1.26 .
docker tag cfardella/form-builder:v1.26 cfardella/form-builder:latest
echo -e "${GREEN}✓ Django app image built${NC}"
echo ""

# Step 2: Build Nginx image
echo -e "${YELLOW}Step 2: Building Nginx image (v1.26)...${NC}"
docker build -f docker/nginx/Dockerfile -t cfardella/formbuilder-nginx:v1.26 docker/nginx/
docker tag cfardella/formbuilder-nginx:v1.26 cfardella/formbuilder-nginx:latest
echo -e "${GREEN}✓ Nginx image built${NC}"
echo ""

# Step 3: Push to Docker Hub
read -p "Push images to Docker Hub? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Step 3: Pushing images to Docker Hub...${NC}"
    docker push cfardella/form-builder:v1.26
    docker push cfardella/form-builder:latest
    docker push cfardella/formbuilder-nginx:v1.26
    docker push cfardella/formbuilder-nginx:latest
    echo -e "${GREEN}✓ Images pushed to Docker Hub${NC}"
    echo ""
fi

echo -e "${GREEN}=================================="
echo "Build Complete!"
echo "==================================${NC}"
echo ""
echo "Next steps on your server:"
echo "1. cd /path/to/docker"
echo "2. docker-compose pull"
echo "3. docker-compose up -d"
echo "4. docker-compose logs -f app | grep FILE-UPLOAD"
echo ""

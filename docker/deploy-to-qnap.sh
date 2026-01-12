#!/bin/bash
# =============================================================================
# Form Builder - QNAP Deployment Script
# Created: 2026-01-12
# Description: Copies project files to QNAP and deploys containers
# =============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
QNAP_HOST="10.187.128.17"
QNAP_USER="admin"
QNAP_PROJECT_DIR="/share/Container/form-builder"

echo -e "${BLUE}=================================="
echo "Form Builder - QNAP Deployment"
echo "==================================${NC}"
echo ""

# Check if running from project root
if [ ! -f "docker/docker-compose.yml" ]; then
    echo -e "${RED}Error: Must run from project root directory${NC}"
    echo "Current directory: $(pwd)"
    exit 1
fi

echo -e "${YELLOW}Step 1: Creating project directory on QNAP...${NC}"
ssh ${QNAP_USER}@${QNAP_HOST} "mkdir -p ${QNAP_PROJECT_DIR}/docker/nginx/conf.d"
echo -e "${GREEN}✓ Directory created${NC}"
echo ""

echo -e "${YELLOW}Step 2: Copying Docker configuration files...${NC}"
scp docker/docker-compose.yml ${QNAP_USER}@${QNAP_HOST}:${QNAP_PROJECT_DIR}/docker/
scp docker/Dockerfile ${QNAP_USER}@${QNAP_HOST}:${QNAP_PROJECT_DIR}/docker/
scp docker/.env.qnap ${QNAP_USER}@${QNAP_HOST}:${QNAP_PROJECT_DIR}/docker/.env
scp docker/setup-volumes.sh ${QNAP_USER}@${QNAP_HOST}:${QNAP_PROJECT_DIR}/docker/
echo -e "${GREEN}✓ Docker files copied${NC}"
echo ""

echo -e "${YELLOW}Step 3: Copying Nginx configuration files...${NC}"
scp docker/nginx/nginx.conf ${QNAP_USER}@${QNAP_HOST}:${QNAP_PROJECT_DIR}/docker/nginx/
scp docker/nginx/conf.d/default.conf ${QNAP_USER}@${QNAP_HOST}:${QNAP_PROJECT_DIR}/docker/nginx/conf.d/
echo -e "${GREEN}✓ Nginx files copied${NC}"
echo ""

echo -e "${YELLOW}Step 4: Creating SSL directory (if needed)...${NC}"
ssh ${QNAP_USER}@${QNAP_HOST} "mkdir -p ${QNAP_PROJECT_DIR}/docker/nginx/ssl"
echo -e "${GREEN}✓ SSL directory created${NC}"
echo ""

echo -e "${YELLOW}Step 5: Setting up volumes...${NC}"
ssh ${QNAP_USER}@${QNAP_HOST} "cd ${QNAP_PROJECT_DIR}/docker && chmod +x setup-volumes.sh && ./setup-volumes.sh"
echo -e "${GREEN}✓ Volumes setup complete${NC}"
echo ""

echo -e "${YELLOW}Step 6: Pulling Docker image...${NC}"
ssh ${QNAP_USER}@${QNAP_HOST} "cd ${QNAP_PROJECT_DIR}/docker && docker-compose pull"
echo -e "${GREEN}✓ Image pulled${NC}"
echo ""

echo -e "${YELLOW}Step 7: Starting containers...${NC}"
ssh ${QNAP_USER}@${QNAP_HOST} "cd ${QNAP_PROJECT_DIR}/docker && docker-compose up -d"
echo -e "${GREEN}✓ Containers started${NC}"
echo ""

echo -e "${YELLOW}Step 8: Waiting for services to start (30s)...${NC}"
sleep 30
echo -e "${GREEN}✓ Ready${NC}"
echo ""

echo -e "${YELLOW}Step 9: Running database migrations...${NC}"
ssh ${QNAP_USER}@${QNAP_HOST} "cd ${QNAP_PROJECT_DIR}/docker && docker-compose exec -T app python manage.py migrate"
echo -e "${GREEN}✓ Migrations complete${NC}"
echo ""

echo -e "${YELLOW}Step 10: Collecting static files...${NC}"
ssh ${QNAP_USER}@${QNAP_HOST} "cd ${QNAP_PROJECT_DIR}/docker && docker-compose exec -T app python manage.py collectstatic --noinput"
echo -e "${GREEN}✓ Static files collected${NC}"
echo ""

echo -e "${YELLOW}Step 11: Checking container status...${NC}"
ssh ${QNAP_USER}@${QNAP_HOST} "cd ${QNAP_PROJECT_DIR}/docker && docker-compose ps"
echo ""

echo -e "${GREEN}=================================="
echo "✓ Deployment Complete!"
echo "==================================${NC}"
echo ""
echo "Application URL: http://${QNAP_HOST}"
echo "Health Check: http://${QNAP_HOST}/health/"
echo ""
echo "Useful commands:"
echo "  View logs:      ssh ${QNAP_USER}@${QNAP_HOST} 'cd ${QNAP_PROJECT_DIR}/docker && docker-compose logs -f'"
echo "  Restart:        ssh ${QNAP_USER}@${QNAP_HOST} 'cd ${QNAP_PROJECT_DIR}/docker && docker-compose restart'"
echo "  Stop:           ssh ${QNAP_USER}@${QNAP_HOST} 'cd ${QNAP_PROJECT_DIR}/docker && docker-compose down'"
echo "  Shell access:   ssh ${QNAP_USER}@${QNAP_HOST} 'cd ${QNAP_PROJECT_DIR}/docker && docker-compose exec app bash'"
echo ""

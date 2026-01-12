# Docker Build & Push Commands
<!-- Created: 2026-01-12 -->
<!-- Description: Commands to build and push Form Builder image to Docker Hub -->

## Docker Hub Repository: cfardella/form-builder

---

## Prerequisites

```bash
# 1. Login to Docker Hub
docker login

# Enter your credentials when prompted:
# Username: cfardella
# Password: <your-docker-hub-password>
```

---

## Build Commands

### Single Platform Build (Current Architecture)

```bash
# Navigate to project root
cd /path/to/form-builder

# Build the image
docker build -f docker/Dockerfile -t cfardella/form-builder:latest .

# Or with specific version tag
docker build -f docker/Dockerfile -t cfardella/form-builder:v1.0.0 .

# Build with both latest and version tags
docker build -f docker/Dockerfile \
  -t cfardella/form-builder:latest \
  -t cfardella/form-builder:v1.0.0 \
  .
```

### Multi-Platform Build (AMD64 + ARM64)

```bash
# Create buildx builder (one-time setup)
docker buildx create --name formbuilder-builder --use
docker buildx inspect --bootstrap

# Build for multiple platforms
docker buildx build \
  --platform linux/amd64,linux/arm64 \
  -f docker/Dockerfile \
  -t cfardella/form-builder:latest \
  -t cfardella/form-builder:v1.0.0 \
  --push \
  .
```

---

## Push Commands

### Push Single Platform Image

```bash
# Push latest tag
docker push cfardella/form-builder:latest

# Push specific version
docker push cfardella/form-builder:v1.0.0

# Push all tags
docker push cfardella/form-builder --all-tags
```

### Verify Push

```bash
# Check image on Docker Hub
docker search cfardella/form-builder

# Pull image to verify
docker pull cfardella/form-builder:latest
```

---

## Complete Build & Push Workflow

### Option 1: Standard Workflow (Single Platform)

```bash
#!/bin/bash
# build-and-push.sh

VERSION="v1.0.0"

# Navigate to project root
cd "$(dirname "$0")/.."

# Build the image
echo "Building cfardella/form-builder:$VERSION..."
docker build -f docker/Dockerfile \
  -t cfardella/form-builder:latest \
  -t cfardella/form-builder:$VERSION \
  .

# Push to Docker Hub
echo "Pushing to Docker Hub..."
docker push cfardella/form-builder:latest
docker push cfardella/form-builder:$VERSION

echo "✅ Done! Image available at:"
echo "   docker pull cfardella/form-builder:latest"
echo "   docker pull cfardella/form-builder:$VERSION"
```

### Option 2: Multi-Platform Workflow (Recommended)

```bash
#!/bin/bash
# build-and-push-multiplatform.sh

VERSION="v1.0.0"

# Navigate to project root
cd "$(dirname "$0")/.."

# Ensure buildx builder exists
docker buildx create --name formbuilder-builder --use 2>/dev/null || docker buildx use formbuilder-builder

# Build and push for multiple platforms
echo "Building and pushing cfardella/form-builder:$VERSION for AMD64 and ARM64..."
docker buildx build \
  --platform linux/amd64,linux/arm64 \
  -f docker/Dockerfile \
  -t cfardella/form-builder:latest \
  -t cfardella/form-builder:$VERSION \
  --push \
  .

echo "✅ Done! Multi-platform image available at:"
echo "   docker pull cfardella/form-builder:latest"
echo "   docker pull cfardella/form-builder:$VERSION"
echo ""
echo "Supported platforms: linux/amd64, linux/arm64"
```

---

## Update docker-compose.yml for Docker Hub Image

Once pushed, update your `docker-compose.yml` to use the Docker Hub image instead of building locally:

```yaml
services:
  app:
    # BEFORE (build locally):
    # build:
    #   context: ..
    #   dockerfile: docker/Dockerfile
    
    # AFTER (pull from Docker Hub):
    image: cfardella/form-builder:latest
    # Or specific version:
    # image: cfardella/form-builder:v1.0.0
    
    container_name: formbuilder-app
    restart: unless-stopped
    # ... rest of configuration
```

---

## Deployment Using Docker Hub Image

### On Production Server

```bash
# 1. Pull the image
docker pull cfardella/form-builder:latest

# 2. Update docker-compose.yml to use the image
# (See example above)

# 3. Start services
cd /path/to/form-builder/docker
docker-compose up -d

# 4. Initialize (first time only)
docker-compose exec app python manage.py migrate
docker-compose exec app python manage.py createsuperuser
docker-compose exec app python manage.py loaddata initial_themes
```

---

## Version Tagging Strategy

### Semantic Versioning

```bash
# Major version (breaking changes)
docker tag cfardella/form-builder:latest cfardella/form-builder:v2.0.0
docker tag cfardella/form-builder:latest cfardella/form-builder:v2.0
docker tag cfardella/form-builder:latest cfardella/form-builder:v2

# Minor version (new features)
docker tag cfardella/form-builder:latest cfardella/form-builder:v1.1.0
docker tag cfardella/form-builder:latest cfardella/form-builder:v1.1

# Patch version (bug fixes)
docker tag cfardella/form-builder:latest cfardella/form-builder:v1.0.1

# Push all tags
docker push cfardella/form-builder --all-tags
```

### Environment-Specific Tags

```bash
# Production
docker tag cfardella/form-builder:latest cfardella/form-builder:production

# Staging
docker tag cfardella/form-builder:latest cfardella/form-builder:staging

# Development
docker tag cfardella/form-builder:latest cfardella/form-builder:dev

# Push
docker push cfardella/form-builder:production
docker push cfardella/form-builder:staging
docker push cfardella/form-builder:dev
```

---

## Automated Build with GitHub Actions

Create `.github/workflows/docker-build-push.yml`:

```yaml
name: Build and Push Docker Image

on:
  push:
    branches: [main]
    tags: ['v*']
  pull_request:
    branches: [main]

env:
  DOCKER_IMAGE: cfardella/form-builder

jobs:
  build-and-push:
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v3
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v2
      
      - name: Login to Docker Hub
        if: github.event_name != 'pull_request'
        uses: docker/login-action@v2
        with:
          username: cfardella
          password: ${{ secrets.DOCKER_HUB_TOKEN }}
      
      - name: Extract metadata
        id: meta
        uses: docker/metadata-action@v4
        with:
          images: ${{ env.DOCKER_IMAGE }}
          tags: |
            type=ref,event=branch
            type=semver,pattern={{version}}
            type=semver,pattern={{major}}.{{minor}}
            type=semver,pattern={{major}}
            type=raw,value=latest,enable={{is_default_branch}}
      
      - name: Build and push
        uses: docker/build-push-action@v4
        with:
          context: .
          file: docker/Dockerfile
          platforms: linux/amd64,linux/arm64
          push: ${{ github.event_name != 'pull_request' }}
          tags: ${{ steps.meta.outputs.tags }}
          labels: ${{ steps.meta.outputs.labels }}
          cache-from: type=registry,ref=${{ env.DOCKER_IMAGE }}:buildcache
          cache-to: type=registry,ref=${{ env.DOCKER_IMAGE }}:buildcache,mode=max
```

**Setup:**
1. Create Docker Hub access token: https://hub.docker.com/settings/security
2. Add to GitHub Secrets as `DOCKER_HUB_TOKEN`
3. Push to main branch or create version tag

---

## Quick Reference Commands

```bash
# Build
docker build -f docker/Dockerfile -t cfardella/form-builder:latest .

# Tag with version
docker tag cfardella/form-builder:latest cfardella/form-builder:v1.0.0

# Push latest
docker push cfardella/form-builder:latest

# Push version
docker push cfardella/form-builder:v1.0.0

# Pull on production
docker pull cfardella/form-builder:latest

# Check image size
docker images cfardella/form-builder

# Inspect image
docker inspect cfardella/form-builder:latest

# View image history
docker history cfardella/form-builder:latest

# Remove local image
docker rmi cfardella/form-builder:latest
```

---

## Image Information

| Property | Value |
|----------|-------|
| Repository | cfardella/form-builder |
| Registry | Docker Hub |
| Base Image | python:3.12-slim |
| Platforms | linux/amd64, linux/arm64 (if multi-platform) |
| Compressed Size | ~200-250 MB |
| Uncompressed Size | ~600-700 MB |

---

## Troubleshooting

### Build fails with "permission denied"

```bash
# Run with sudo (Linux)
sudo docker build -f docker/Dockerfile -t cfardella/form-builder:latest .

# Or add user to docker group
sudo usermod -aG docker $USER
# Log out and back in
```

### Push fails with "authentication required"

```bash
# Login again
docker login
# Enter credentials

# Or use token
docker login -u cfardella -p <your-docker-hub-token>
```

### Multi-platform build fails

```bash
# Install QEMU
docker run --privileged --rm tonistiigi/binfmt --install all

# Create new builder
docker buildx rm formbuilder-builder
docker buildx create --name formbuilder-builder --use
docker buildx inspect --bootstrap
```

### Image size too large

```bash
# Check layer sizes
docker history cfardella/form-builder:latest

# Optimize Dockerfile:
# - Use multi-stage builds (already implemented)
# - Clean apt cache (already implemented)
# - Use .dockerignore
```

---

## .dockerignore File

Create `.dockerignore` in project root to exclude unnecessary files:

```
# Python
**/__pycache__
**/*.pyc
**/*.pyo
**/*.pyd
.Python
**/*.so
**/*.egg
**/*.egg-info
**/dist
**/build
**/.pytest_cache
**/.coverage
**/htmlcov

# Virtual environments
**/venv
**/env
**/.venv

# Git
.git
.gitignore
.gitattributes

# Documentation
docs/
*.md
LICENSE

# IDE
.vscode
.idea
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Docker
docker/.env
docker/nginx/ssl/*.pem
docker/nginx/ssl/*.key

# Uploads (use volumes instead)
backend/uploads/responses/*
backend/staticfiles/

# Logs
backend/logs/
*.log

# Temporary files
*.tmp
*.bak
```

---

## Next Steps

1. **Build the image:**
   ```bash
   docker build -f docker/Dockerfile -t cfardella/form-builder:v1.0.0 .
   ```

2. **Test locally:**
   ```bash
   docker run -d -p 8000:8000 cfardella/form-builder:v1.0.0
   ```

3. **Push to Docker Hub:**
   ```bash
   docker push cfardella/form-builder:v1.0.0
   docker tag cfardella/form-builder:v1.0.0 cfardella/form-builder:latest
   docker push cfardella/form-builder:latest
   ```

4. **Deploy on production:**
   - Update docker-compose.yml to use `image: cfardella/form-builder:latest`
   - Run `docker-compose up -d`

---

**Created:** 2026-01-12  
**Docker Hub:** https://hub.docker.com/r/cfardella/form-builder  
**Repository:** cfardella/form-builder

# QNAP Docker Hub Login Guide
<!-- Created: 2026-01-12 -->

## Login to Docker Hub on QNAP

### Method 1: Via SSH (Recommended)

```bash
# SSH into QNAP
ssh admin@10.187.128.17

# Login to Docker Hub
docker login

# Enter credentials:
# Username: cfardella
# Password: (your Docker Hub password)
```

### Method 2: Via Container Station UI

1. Open **Container Station**
2. Click **Settings** (gear icon in top right)
3. Go to **Registry** tab
4. Click **+ Add Registry**
5. Select **Docker Hub**
6. Enter credentials:
   - **Username:** cfardella
   - **Password:** (your Docker Hub password)
7. Click **Test Connection**
8. Click **Create**

---

## Verify Login

```bash
ssh admin@10.187.128.17
docker info | grep Username

# Should show: Username: cfardella
```

---

## Then Pull Images

```bash
# Pull both images
docker pull cfardella/form-builder:v1.12
docker pull cfardella/form-builder-nginx:v1.2

# Verify
docker images | grep cfardella
```

---

## Then Deploy

After successful login and pull, deploy in Container Station:

1. **Applications** → **Create** → **Create Application**
2. Paste `docker-compose.yml`
3. Click **Create**

---

**Status:** Required before first deployment

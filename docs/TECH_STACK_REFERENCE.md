# Web Application Tech Stack Reference
<!-- Created: 2026-01-11 -->

> **Purpose:** Template for building Django REST + Alpine.js web applications  
> **Based on:** Form Builder production system

---

## Table of Contents

1. [Tech Stack Overview](#tech-stack-overview)
2. [Project Structure](#project-structure)
3. [Backend Architecture](#backend-architecture)
4. [Frontend Architecture](#frontend-architecture)
5. [Database Patterns](#database-patterns)
6. [API Design](#api-design)
7. [Authentication](#authentication)
8. [Docker Deployment](#docker-deployment)
9. [Code Conventions](#code-conventions)
10. [Dependencies](#dependencies)

---

## Tech Stack Overview

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Backend** | Django 5.x + DRF | REST API, business logic, ORM |
| **Frontend** | Alpine.js 3.x | Reactive UI, component state |
| **Styling** | TailwindCSS (CDN) | Utility-first CSS |
| **Database** | MySQL 8.0 | Primary data store |
| **Cache** | Redis 7 (Docker only) | Session/query caching |
| **Server** | Gunicorn + Nginx | WSGI server, reverse proxy |
| **Container** | Docker Compose | Production deployment |

### Why This Stack?

- **Django REST Framework:** Mature, well-documented, excellent serialization
- **Alpine.js:** Lightweight (15KB), no build step, pairs well with server-rendered HTML
- **TailwindCSS CDN:** Zero build config, instant prototyping, production-ready
- **MySQL:** Reliable, widely supported, good for relational data
- **No Node.js required:** Entire frontend runs via CDN scripts

---

## Project Structure

```
project-root/
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── projectname/
│   │   ├── __init__.py
│   │   ├── urls.py
│   │   ├── wsgi.py
│   │   ├── asgi.py
│   │   └── settings/
│   │       ├── __init__.py
│   │       ├── base.py          # Shared settings
│   │       ├── development.py   # Local dev settings
│   │       └── production.py    # Production settings
│   ├── apps/
│   │   ├── __init__.py
│   │   ├── core/                # Shared utilities
│   │   │   ├── models.py        # Base model classes
│   │   │   ├── mixins.py        # View mixins
│   │   │   ├── permissions.py   # Custom permissions
│   │   │   ├── pagination.py    # Custom pagination
│   │   │   └── exceptions.py    # Custom exceptions
│   │   ├── authentication/      # Auth app
│   │   ├── users/               # User management
│   │   └── [feature_apps]/      # Domain-specific apps
│   └── templates/
│       ├── base.html            # Master layout
│       ├── auth/                # Login, register pages
│       └── [app]/               # App-specific templates
├── docker/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── .env.example
│   └── nginx/
│       ├── nginx.conf
│       └── conf.d/default.conf
├── docs/
└── .env.example
```

### App Structure (per feature)

```
apps/feature_name/
├── __init__.py
├── admin.py          # Django admin config
├── apps.py           # App config
├── models.py         # Database models
├── serializers.py    # DRF serializers
├── views.py          # API views (ViewSets)
├── urls.py           # API URL routes
├── ui_urls.py        # Template URL routes (optional)
├── ui_views.py       # Template views (optional)
├── permissions.py    # App-specific permissions (optional)
├── signals.py        # Signal handlers (optional)
└── migrations/
```

---

## Backend Architecture

### Base Models

Create abstract base models in `apps/core/models.py`:

```python
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    """Auto-updating created_at and updated_at fields."""
    
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        abstract = True
        ordering = ['-created_at']


class SoftDeleteModel(models.Model):
    """Soft delete instead of hard delete."""
    
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        abstract = True
    
    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=['is_deleted', 'deleted_at', 'updated_at'])
    
    def restore(self):
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=['is_deleted', 'deleted_at', 'updated_at'])


class OrderedModel(models.Model):
    """Manual ordering via order_index field."""
    
    order_index = models.PositiveIntegerField(default=0, db_index=True)
    
    class Meta:
        abstract = True
        ordering = ['order_index']


class BaseModel(TimeStampedModel, SoftDeleteModel):
    """Standard base model with timestamps and soft delete."""
    
    class Meta:
        abstract = True
        ordering = ['-created_at']
```

### View Mixins

Create reusable mixins in `apps/core/mixins.py`:

```python
from rest_framework.response import Response
from rest_framework import status


class SuccessResponseMixin:
    """Consistent JSON response format."""
    
    def success_response(self, data=None, message=None, status_code=status.HTTP_200_OK):
        response_data = {'success': True, 'data': data}
        if message:
            response_data['message'] = message
        return Response(response_data, status=status_code)
    
    def created_response(self, data=None, message='Resource created successfully.'):
        return self.success_response(data=data, message=message, status_code=status.HTTP_201_CREATED)
    
    def no_content_response(self):
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    def error_response(self, message, errors=None, status_code=status.HTTP_400_BAD_REQUEST):
        response_data = {'success': False, 'message': message}
        if errors:
            response_data['errors'] = errors
        return Response(response_data, status=status_code)


class OrderingMixin:
    """Reorder items via drag-and-drop."""
    
    def reorder_items(self, model_class, item_ids, parent_field=None, parent_id=None):
        filters = {}
        if parent_field and parent_id:
            filters[parent_field] = parent_id
        
        updated_count = 0
        for index, item_id in enumerate(item_ids):
            filters['id'] = item_id
            updated = model_class.objects.filter(**filters).update(order_index=index)
            updated_count += updated
        return updated_count
```

### Custom Permissions

Create role-based permissions in `apps/core/permissions.py`:

```python
from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdmin(BasePermission):
    """Admin-only access."""
    message = 'Admin access required.'
    
    def has_permission(self, request, view):
        return (request.user and request.user.is_authenticated and 
                request.user.role == 'admin')


class IsOwnerOrAdmin(BasePermission):
    """Object owners or admins can access."""
    
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.role == 'admin':
            return True
        owner = getattr(obj, 'owner', None) or getattr(obj, 'user', None)
        return owner == request.user
```

### ViewSet Pattern

```python
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from apps.core.mixins import SuccessResponseMixin

class ItemViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """CRUD ViewSet with consistent response format."""
    
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'category']
    search_fields = ['name', 'description']
    ordering_fields = ['created_at', 'name']
    
    def get_queryset(self):
        # Filter by owner or admin sees all
        if self.request.user.role == 'admin':
            return Item.objects.all()
        return Item.objects.filter(owner=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
    
    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return self.success_response(data=serializer.data)
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return self.created_response(data=serializer.data)
    
    @action(detail=True, methods=['post'])
    def duplicate(self, request, pk=None):
        """Custom action example."""
        instance = self.get_object()
        # ... duplicate logic
        return self.created_response(data=serializer.data)
```

---

## Frontend Architecture

### Base Template Structure

`templates/base.html`:

```html
<!DOCTYPE html>
<html lang="en" class="h-full bg-gray-50">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="{{ csrf_token }}">
    <title>{% block title %}App{% endblock %}</title>
    
    <!-- TailwindCSS CDN -->
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        tailwind.config = {
            theme: {
                extend: {
                    colors: {
                        primary: {
                            50: '#eff6ff', 100: '#dbeafe', 200: '#bfdbfe',
                            300: '#93c5fd', 400: '#60a5fa', 500: '#3b82f6',
                            600: '#2563eb', 700: '#1d4ed8', 800: '#1e40af', 900: '#1e3a8a',
                        }
                    }
                }
            }
        }
    </script>
    
    <!-- Alpine.js -->
    <script defer src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js"></script>
    
    <!-- Optional: SortableJS for drag-drop -->
    <script src="https://cdn.jsdelivr.net/npm/sortablejs@1.15.0/Sortable.min.js"></script>
    
    <style>[x-cloak] { display: none !important; }</style>
    {% block extra_head %}{% endblock %}
</head>
<body class="h-full" x-data="{ sidebarOpen: true }">
    <!-- Sidebar -->
    {% block sidebar %}{% endblock %}
    
    <!-- Main Content -->
    <div class="transition-all duration-300" :class="sidebarOpen ? 'lg:pl-64' : 'lg:pl-16'">
        {% block header %}{% endblock %}
        <main class="p-4 sm:p-6 lg:p-8">
            {% block content %}{% endblock %}
        </main>
    </div>
    
    <!-- Toast Container -->
    <div id="toast-container" class="fixed bottom-4 right-4 z-50 space-y-2"></div>
    
    <!-- Base JS -->
    <script>
        const CSRF_TOKEN = document.querySelector('meta[name="csrf-token"]').content;
        
        // API helper with auth
        async function api(endpoint, options = {}) {
            const url = endpoint.startsWith('/') ? endpoint : `/api/${endpoint}`;
            const response = await fetch(url, {
                ...options,
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': CSRF_TOKEN,
                    ...options.headers
                }
            });
            
            if (response.status === 204) return { success: true };
            if (!response.ok) {
                const data = await response.json();
                throw new Error(data.message || 'An error occurred');
            }
            return response.json();
        }
        
        // Toast notifications
        function showToast(message, type = 'info') {
            const container = document.getElementById('toast-container');
            const colors = {
                success: 'bg-green-500', error: 'bg-red-500',
                warning: 'bg-yellow-500', info: 'bg-blue-500'
            };
            const toast = document.createElement('div');
            toast.className = `${colors[type]} text-white px-4 py-3 rounded-lg shadow-lg`;
            toast.innerHTML = `<span>${message}</span>`;
            container.appendChild(toast);
            setTimeout(() => toast.remove(), 5000);
        }
    </script>
    {% block extra_js %}{% endblock %}
</body>
</html>
```

### Alpine.js Component Pattern

```html
<div x-data="itemManager()" x-init="init()">
    <!-- Loading State -->
    <div x-show="loading" class="flex justify-center p-8">
        <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
    </div>
    
    <!-- Content -->
    <div x-show="!loading" x-cloak>
        <template x-for="item in items" :key="item.id">
            <div class="p-4 border rounded-lg mb-2" @click="selectItem(item)">
                <h3 x-text="item.name"></h3>
                <p x-text="item.description" class="text-gray-500"></p>
            </div>
        </template>
    </div>
    
    <!-- Modal -->
    <div x-show="showModal" x-cloak class="fixed inset-0 z-50 flex items-center justify-center">
        <div class="fixed inset-0 bg-black/50" @click="showModal = false"></div>
        <div class="relative bg-white rounded-lg p-6 max-w-lg w-full mx-4">
            <h2 class="text-xl font-semibold mb-4">Edit Item</h2>
            <form @submit.prevent="saveItem()">
                <input type="text" x-model="currentItem.name" 
                       class="w-full border rounded-lg px-3 py-2 mb-4">
                <div class="flex justify-end gap-3">
                    <button type="button" @click="showModal = false" 
                            class="px-4 py-2 border rounded-lg">Cancel</button>
                    <button type="submit" 
                            class="px-4 py-2 bg-primary-600 text-white rounded-lg">Save</button>
                </div>
            </form>
        </div>
    </div>
</div>

<script>
function itemManager() {
    return {
        items: [],
        loading: true,
        showModal: false,
        currentItem: null,
        
        async init() {
            try {
                const response = await api('items/');
                this.items = response.data.results || response.data;
            } catch (error) {
                showToast(error.message, 'error');
            } finally {
                this.loading = false;
            }
        },
        
        selectItem(item) {
            this.currentItem = { ...item };
            this.showModal = true;
        },
        
        async saveItem() {
            try {
                const response = await api(`items/${this.currentItem.id}/`, {
                    method: 'PATCH',
                    body: JSON.stringify(this.currentItem)
                });
                
                const index = this.items.findIndex(i => i.id === this.currentItem.id);
                if (index !== -1) this.items[index] = response.data;
                
                this.showModal = false;
                showToast('Item saved successfully', 'success');
            } catch (error) {
                showToast(error.message, 'error');
            }
        }
    };
}
</script>
```

---

## Database Patterns

### Model Definition Example

```python
from django.db import models
from apps.core.models import TimeStampedModel, OrderedModel


class Category(TimeStampedModel):
    """Example category model."""
    
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    
    class Meta:
        verbose_name_plural = 'categories'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Item(TimeStampedModel, OrderedModel):
    """Example item model with relationships."""
    
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        ACTIVE = 'active', 'Active'
        ARCHIVED = 'archived', 'Archived'
    
    owner = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='items'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='items'
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True
    )
    config = models.JSONField(default=dict, blank=True)
    
    class Meta:
        ordering = ['order_index', '-created_at']
        indexes = [
            models.Index(fields=['owner', 'status']),
            models.Index(fields=['category', 'status']),
        ]
    
    def __str__(self):
        return self.name
```

### Custom User Model

```python
# apps/users/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user with role-based access."""
    
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Administrator'
        MANAGER = 'manager', 'Manager'
        USER = 'user', 'User'
    
    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.USER
    )
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    
    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN
    
    class Meta:
        ordering = ['username']
```

---

## API Design

### URL Configuration

```python
# projectname/urls.py
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # Health check
    path('health/', HealthCheckView.as_view(), name='health-check'),
    
    # API Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    
    # API endpoints
    path('api/auth/', include('apps.authentication.urls')),
    path('api/users/', include('apps.users.urls')),
    path('api/', include('apps.items.urls')),
    
    # UI routes
    path('', include('apps.items.ui_urls')),
]
```

### Nested Routes with drf-nested-routers

```python
# apps/items/urls.py
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers

from .views import ItemViewSet, SubItemViewSet

router = DefaultRouter()
router.register('items', ItemViewSet, basename='item')

# Nested router for sub-items under items
items_router = routers.NestedDefaultRouter(router, 'items', lookup='item')
items_router.register('subitems', SubItemViewSet, basename='item-subitems')

urlpatterns = [
    path('', include(router.urls)),
    path('', include(items_router.urls)),
]
```

### Response Format

All API responses follow this structure:

```json
// Success
{
    "success": true,
    "data": { ... },
    "message": "Optional success message"
}

// Error
{
    "success": false,
    "message": "Error description",
    "errors": {
        "field_name": ["Error 1", "Error 2"]
    }
}

// Paginated
{
    "success": true,
    "data": {
        "count": 100,
        "next": "/api/items/?page=2",
        "previous": null,
        "results": [...]
    }
}
```

---

## Authentication

### JWT + Session Hybrid

Support both session (for UI) and JWT (for API):

```python
# settings/base.py
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
}
```

### Login View

```python
class LoginView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = authenticate(
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password']
        )
        
        if not user:
            return Response({'success': False, 'message': 'Invalid credentials'}, status=401)
        
        # Session login
        login(request, user)
        
        # JWT tokens (if requested)
        if request.query_params.get('auth_type') == 'jwt':
            refresh = RefreshToken.for_user(user)
            return Response({
                'success': True,
                'data': {
                    'access': str(refresh.access_token),
                    'refresh': str(refresh),
                    'user': UserSerializer(user).data
                }
            })
        
        return Response({
            'success': True,
            'data': {'user': UserSerializer(user).data}
        })
```

---

## Docker Deployment

### Dockerfile

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    pkg-config default-libmysqlclient-dev build-essential libmagic1 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY backend/ .

# Collect static files
RUN python manage.py collectstatic --noinput

# Create directories
RUN mkdir -p /app/media /app/logs /app/static \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "4", "--threads", "2", "projectname.wsgi:application"]
```

### docker-compose.yml

```yaml
version: '3.8'

services:
  app:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    environment:
      - DJANGO_SETTINGS_MODULE=projectname.settings.production
      - DATABASE_URL=mysql://app:${DB_PASSWORD}@db:3306/appdb
      - REDIS_URL=redis://redis:6379/0
      - SECRET_KEY=${SECRET_KEY}
      - DEBUG=False
      - ALLOWED_HOSTS=${ALLOWED_HOSTS:-localhost}
    volumes:
      - static_volume:/app/static
      - media_volume:/app/media
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started
    networks:
      - app-network

  nginx:
    image: nginx:1.25-alpine
    ports:
      - "${HTTP_PORT:-80}:80"
    volumes:
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      - static_volume:/app/static:ro
      - media_volume:/app/media:ro
    depends_on:
      - app
    networks:
      - app-network

  db:
    image: mysql:8.0
    environment:
      - MYSQL_ROOT_PASSWORD=${DB_ROOT_PASSWORD}
      - MYSQL_DATABASE=appdb
      - MYSQL_USER=app
      - MYSQL_PASSWORD=${DB_PASSWORD}
    volumes:
      - mysql_data:/var/lib/mysql
    networks:
      - app-network
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 30s
      timeout: 10s
      retries: 5

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    networks:
      - app-network

networks:
  app-network:
    driver: bridge

volumes:
  mysql_data:
  redis_data:
  static_volume:
  media_volume:
```

---

## Code Conventions

### File Headers

Every file should have a header comment:

```python
# =============================================================================
# Project Name - Module Description
# Created: YYYY-MM-DD
# Updated: YYYY-MM-DD
# Changes: List of recent changes
# Description: What this module does
# =============================================================================
```

### PHPDoc-style Docstrings

```python
def process_data(input_data, options=None):
    """
    Process input data with optional configuration.
    
    @param input_data: The data to process (dict or list).
    @param options: Optional processing options.
    @return: Processed data dictionary.
    @raises ValueError: If input_data is invalid.
    """
    pass
```

### Django Model Docstrings

```python
class Item(TimeStampedModel):
    """
    Represents an item in the system.
    
    Attributes:
        owner: User who owns this item.
        name: Display name of the item.
        status: Current status (draft, active, archived).
        config: JSON configuration options.
    """
```

### Frontend JavaScript

```javascript
// Use async/await for API calls
async function loadItems() {
    try {
        const response = await api('items/');
        return response.data;
    } catch (error) {
        showToast(error.message, 'error');
        return [];
    }
}

// Alpine.js components return objects
function itemComponent() {
    return {
        items: [],
        loading: true,
        async init() { /* ... */ },
        async save() { /* ... */ }
    };
}
```

---

## Dependencies

### requirements.txt

```txt
# Django Core
Django>=5.0,<6.0
djangorestframework>=3.14,<4.0
django-cors-headers>=4.3,<5.0
django-filter>=23.5,<24.0

# Database
mysqlclient>=2.2,<3.0

# Authentication
djangorestframework-simplejwt>=5.3,<6.0
PyJWT>=2.8,<3.0

# File Handling
Pillow>=10.1,<11.0
python-magic>=0.4,<0.5

# API & Serialization
drf-spectacular>=0.27,<0.28
drf-nested-routers>=0.93,<1.0
orjson>=3.9,<4.0

# Caching
django-redis>=5.4,<6.0

# Utilities
python-decouple>=3.8,<4.0
whitenoise>=6.6,<7.0

# HTTP Client (for webhooks/external APIs)
httpx>=0.25,<0.26

# Production Server
gunicorn>=21.2,<22.0
```

### CDN Dependencies (Frontend)

```html
<!-- TailwindCSS -->
<script src="https://cdn.tailwindcss.com"></script>

<!-- Alpine.js -->
<script defer src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js"></script>

<!-- Optional: SortableJS (drag-drop) -->
<script src="https://cdn.jsdelivr.net/npm/sortablejs@1.15.0/Sortable.min.js"></script>

<!-- Optional: Chart.js (charts) -->
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
```

---

## Quick Start Commands

```bash
# Create project structure
mkdir -p backend/{apps,templates} docker/nginx/conf.d docs

# Initialize Django
cd backend
django-admin startproject projectname .
python manage.py startapp core apps/core

# Create settings structure
mkdir projectname/settings
mv projectname/settings.py projectname/settings/base.py

# Run locally
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver

# Docker deployment
cd docker
cp .env.example .env
# Edit .env with your settings
docker-compose up -d
docker-compose exec app python manage.py migrate
docker-compose exec app python manage.py createsuperuser
```

---

## Key Patterns Summary

| Pattern | Implementation |
|---------|----------------|
| **Base Models** | TimeStampedModel, SoftDeleteModel, OrderedModel |
| **API Response** | SuccessResponseMixin with consistent JSON |
| **Authentication** | JWT + Session hybrid |
| **Permissions** | Role-based (IsAdmin, IsOwnerOrAdmin) |
| **Frontend State** | Alpine.js x-data components |
| **Styling** | TailwindCSS utilities |
| **API Docs** | drf-spectacular (Swagger/ReDoc) |
| **Deployment** | Docker Compose (Django, Nginx, MySQL, Redis) |

---

> **Note:** This reference is based on a production Form Builder system. Adapt patterns to your specific domain requirements.

# Installation Guide

## Complete Setup Instructions for UI Kit

---

## Prerequisites

Before you begin, ensure you have:

- ✅ Python 3.10+ installed
- ✅ Django 5.0+ installed
- ✅ A Django project created
- ✅ Basic understanding of Django templates

---

## Installation Methods

Choose the method that works best for your project:

### Method 1: Copy Everything (Recommended)

**Best for:** New projects or complete UI overhaul

```bash
# Navigate to your Django project root
cd /path/to/your-project/

# Copy the entire ui-kit
cp -r /path/to/ui-kit/* .

# Your project structure should now look like:
# your-project/
# ├── templates/
# ├── static/
# ├── manage.py
# └── ...
```

### Method 2: Selective Copy

**Best for:** Existing projects with established UI

```bash
# Copy only what you need
cp ui-kit/templates/base.html your-project/templates/
cp -r ui-kit/templates/components your-project/templates/
cp -r ui-kit/static/* your-project/static/
```

### Method 3: Symlink (Development)

**Best for:** Development/testing before committing

```bash
ln -s /path/to/ui-kit/templates/* your-project/templates/
ln -s /path/to/ui-kit/static/* your-project/static/
```

---

## Django Configuration

### Step 1: Update settings.py

```python
# settings.py

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Template Configuration
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            BASE_DIR / 'templates',  # Add this line
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',  # Required for {% url %}
                'django.contrib.auth.context_processors.auth',  # Required for user object
                'django.contrib.messages.context_processors.messages',  # Required for messages
            ],
        },
    },
]

# Static Files Configuration
STATIC_URL = '/static/'
STATICFILES_DIRS = [
    BASE_DIR / 'static',  # Add this line
]
STATIC_ROOT = BASE_DIR / 'staticfiles'  # For production

# Media Files (if you need file uploads)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
```

### Step 2: Configure Authentication (Optional)

If using the JWT authentication features:

```python
# settings.py

INSTALLED_APPS = [
    # ... default apps
    'rest_framework',
    'rest_framework_simplejwt',
]

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
}

from datetime import timedelta

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
}
```

### Step 3: Update URLs

```python
# urls.py

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    # Add your app URLs here
]

# Serve static files in development
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

---

## Create Your First View

### Step 1: Create a View

```python
# views.py (in your app)

from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def dashboard(request):
    context = {
        'stats': {
            'total_items': 150,
            'active_items': 45,
            'pending_items': 12,
            'monthly_growth': 23,
        }
    }
    return render(request, 'examples/dashboard-example.html', context)

# If you don't need authentication, remove @login_required
def public_page(request):
    return render(request, 'your_template.html')
```

### Step 2: Add URL Pattern

```python
# urls.py (in your app or main urls.py)

from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('public/', views.public_page, name='public-page'),
]
```

### Step 3: Create a Template

```django
{# templates/dashboard.html #}
{% extends 'base.html' %}

{% block title %}Dashboard - My App{% endblock %}
{% block page_title %}Dashboard{% endblock %}

{% block content %}
<div class="grid grid-cols-1 md:grid-cols-4 gap-6">
    {% include 'components/stat-card.html' with icon='chart' label='Total Items' value=stats.total_items color='blue' %}
    {% include 'components/stat-card.html' with icon='check' label='Active' value=stats.active_items color='green' %}
    {% include 'components/stat-card.html' with icon='clock' label='Pending' value=stats.pending_items color='yellow' %}
    {% include 'components/stat-card.html' with icon='trending-up' label='Growth' value=stats.monthly_growth suffix='%' color='purple' %}
</div>
{% endblock %}
```

---

## Collect Static Files

### Development

```bash
# Django automatically serves static files in DEBUG=True mode
python manage.py runserver
```

### Production

```bash
# Collect all static files to STATIC_ROOT
python manage.py collectstatic --noinput

# Configure your web server (nginx/apache) to serve from STATIC_ROOT
```

---

## Test Your Installation

### Step 1: Run the Development Server

```bash
python manage.py runserver
```

### Step 2: Visit Your Page

Open your browser to: `http://localhost:8000/`

### Step 3: Check for Errors

Open browser DevTools (F12):
- **Console Tab:** Check for JavaScript errors
- **Network Tab:** Ensure CSS/JS files are loading (status 200)
- **Elements Tab:** Verify TailwindCSS classes are applied

---

## Common Setup Issues

### Issue 1: Template Not Found

**Error:** `TemplateDoesNotExist at /`

**Solution:**
```python
# settings.py - Verify DIRS is set correctly
TEMPLATES = [
    {
        'DIRS': [BASE_DIR / 'templates'],  # Must point to your templates folder
    }
]
```

### Issue 2: Static Files Not Loading

**Error:** 404 errors for CSS/JS in browser console

**Solution:**
```python
# settings.py
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

# Run collectstatic
python manage.py collectstatic
```

### Issue 3: Alpine.js Not Working

**Symptom:** Sidebar won't collapse, dropdowns don't work

**Solution:**
- Check browser console for CDN loading errors
- Verify `x-data` attribute exists on body tag in base.html
- Ensure Alpine.js script is loaded before closing </body> tag

### Issue 4: CSRF Token Errors

**Error:** `CSRF verification failed`

**Solution:**
```python
# settings.py - Add CSRF trusted origins for development
CSRF_TRUSTED_ORIGINS = [
    'http://localhost:8000',
    'http://127.0.0.1:8000',
]
```

### Issue 5: User Object Not Available

**Error:** `'user' is undefined` in templates

**Solution:**
```python
# settings.py - Ensure auth context processor is enabled
'OPTIONS': {
    'context_processors': [
        'django.contrib.auth.context_processors.auth',  # Add this
    ],
}
```

---

## Optional Dependencies

### For API Features

```bash
pip install djangorestframework djangorestframework-simplejwt
```

### For Enhanced Forms

```bash
pip install django-crispy-forms crispy-tailwind
```

### For Production

```bash
pip install gunicorn whitenoise
```

---

## Production Deployment

### Step 1: Update settings.py for Production

```python
# settings.py

DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com']

# Use WhiteNoise for static files
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Add this
    # ... other middleware
]

STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
```

### Step 2: Collect Static Files

```bash
python manage.py collectstatic --noinput
```

### Step 3: Run with Gunicorn

```bash
gunicorn your_project.wsgi:application --bind 0.0.0.0:8000
```

---

## Docker Deployment (Optional)

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --noinput

CMD ["gunicorn", "your_project.wsgi:application", "--bind", "0.0.0.0:8000"]
```

Build and run:

```bash
docker build -t your-app .
docker run -p 8000:8000 your-app
```

---

## Verification Checklist

After installation, verify:

- [ ] Home page loads without errors
- [ ] Sidebar navigation works (collapse/expand)
- [ ] Mobile menu works (hamburger icon)
- [ ] User dropdown menu appears
- [ ] Toast notifications work (test with JavaScript console)
- [ ] All static files load (check Network tab)
- [ ] Responsive design works (test different screen sizes)
- [ ] Theme colors match your brand (or customize them)

---

## Next Steps

1. ✅ Read `COMPONENTS.md` to learn about available UI components
2. ✅ Read `CUSTOMIZATION.md` to customize colors and branding
3. ✅ Explore example templates in `templates/examples/`
4. ✅ Build your first custom page using the components

---

## Need Help?

- Review the example templates in `templates/examples/`
- Check the main `README.md` for troubleshooting
- Inspect the browser console for JavaScript errors
- Use Django's `{% debug %}` template tag to inspect context variables

**Installation Complete! 🎉**

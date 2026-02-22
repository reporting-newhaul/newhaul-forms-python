# =============================================================================
# Form Builder - Development Settings
# Updated: 2025-12-24
# Changes: Email backend now uses .env setting instead of hardcoded console
# Description: Development-specific settings (extends base.py)
# =============================================================================
"""
Development settings for Form Builder project.
DO NOT use in production!
"""

from .base import *

# =============================================================================
# Debug Settings
# =============================================================================

DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0', '10.187.32.179', '*']

# =============================================================================
# Development Apps
# =============================================================================

INSTALLED_APPS += [
    'django_extensions',
]

# Add debug toolbar if installed
try:
    import debug_toolbar
    INSTALLED_APPS += ['debug_toolbar']
    MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')
    INTERNAL_IPS = ['127.0.0.1', 'localhost']
except ImportError:
    pass

# =============================================================================
# Development Database (can use SQLite for quick testing)
# =============================================================================

# Local MySQL (synced from NAS)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'form-builder',
        'USER': 'root',
        'PASSWORD': '',
        'HOST': 'localhost',
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4',
        },
    }
}

# =============================================================================
# Email Backend (Uses .env setting - SMTP or Console)
# =============================================================================
# EMAIL_BACKEND is now configured via .env file
# Set EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend for console output
# Set EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend for real emails

# =============================================================================
# CORS (Allow all in development)
# =============================================================================

CORS_ALLOW_ALL_ORIGINS = True

# =============================================================================
# Disable password validators for easier testing
# =============================================================================

AUTH_PASSWORD_VALIDATORS = []

# =============================================================================
# Static Files (No compression in development)
# =============================================================================

STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.StaticFilesStorage'

# =============================================================================
# REST Framework (Add Browsable API in development)
# =============================================================================

REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = [
    'rest_framework.renderers.JSONRenderer',
    'rest_framework.renderers.BrowsableAPIRenderer',
]

# Disable throttling in development
REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = []
REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {}

# =============================================================================
# Logging (Reduced noise for cleaner output)
# =============================================================================

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'WARNING',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.server': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

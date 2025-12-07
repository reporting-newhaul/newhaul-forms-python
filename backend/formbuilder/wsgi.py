# =============================================================================
# Form Builder - WSGI Configuration
# Created: 2025-12-07
# Description: WSGI entry point for production deployment
# =============================================================================
"""
WSGI config for Form Builder project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.0/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'formbuilder.settings.production')

application = get_wsgi_application()

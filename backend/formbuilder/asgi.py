# =============================================================================
# Form Builder - ASGI Configuration
# Created: 2025-12-07
# Description: ASGI entry point for async deployment
# =============================================================================
"""
ASGI config for Form Builder project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.0/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'formbuilder.settings.production')

application = get_asgi_application()

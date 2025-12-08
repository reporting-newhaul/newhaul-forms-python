# =============================================================================
# Form Builder - Webhook URLs
# Updated: 2025-12-07
# Description: URL configuration for webhook API
# =============================================================================
"""
Webhook URL patterns.

Routes are nested under forms via forms/urls.py
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

# Webhook routes are defined in forms/urls.py as nested routes
urlpatterns = []

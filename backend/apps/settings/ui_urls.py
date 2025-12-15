# =============================================================================
# Form Builder - Settings UI URL Configuration
# Created: 2025-12-08
# Description: URL routes for settings UI pages
# =============================================================================
"""
URL configuration for settings UI pages.
"""

from django.urls import path
from . import ui_views

urlpatterns = [
    path('settings/', ui_views.settings_page, name='settings'),
    path('users/', ui_views.users_management, name='users-management'),
]

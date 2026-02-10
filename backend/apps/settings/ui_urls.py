# =============================================================================
# Form Builder - Settings UI URL Configuration
# Updated: 2026-02-10
# Changes: Added email templates management page route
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
    path('admin/email-templates/', ui_views.email_templates_page, name='email-templates'),
]

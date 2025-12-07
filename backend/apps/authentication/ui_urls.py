# =============================================================================
# Form Builder - Authentication UI URL Configuration
# Created: 2025-12-07
# Description: URL routes for authentication UI pages
# =============================================================================
"""
URL configuration for authentication UI pages.
"""

from django.urls import path
from . import ui_views

urlpatterns = [
    path('login/', ui_views.login_view, name='login'),
    path('register/', ui_views.register_view, name='register'),
    path('logout/', ui_views.logout_view, name='logout'),
]

# =============================================================================
# Form Builder - Authentication UI URL Configuration
# Updated: 2025-12-24
# Changes: Added forgot password and password reset UI routes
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
    path('forgot-password/', ui_views.forgot_password_view, name='forgot-password'),
    path('password-reset/<str:token>/', ui_views.password_reset_view, name='password-reset'),
    path('change-password/', ui_views.force_password_change_view, name='force-password-change'),
]

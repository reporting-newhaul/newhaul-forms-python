# =============================================================================
# Form Builder - Authentication URLs
# Created: 2025-12-07
# Description: URL patterns for authentication endpoints
# =============================================================================
"""
URL patterns for authentication endpoints.

Routes:
    POST /api/auth/login/       - User login (session or JWT)
    POST /api/auth/logout/      - User logout
    POST /api/auth/refresh/     - Refresh JWT token
    POST /api/auth/register/    - User registration
    GET  /api/auth/status/      - Get current auth status
"""

from django.urls import path

from .views import (
    LoginView,
    LogoutView,
    TokenRefreshView,
    RegisterView,
    CurrentAuthView,
)

urlpatterns = [
    path('login/', LoginView.as_view(), name='auth-login'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('refresh/', TokenRefreshView.as_view(), name='auth-refresh'),
    path('register/', RegisterView.as_view(), name='auth-register'),
    path('status/', CurrentAuthView.as_view(), name='auth-status'),
]

# =============================================================================
# Form Builder - Authentication URLs
# Updated: 2025-12-24
# Changes: Added password reset (forgot password) endpoints
# Description: URL patterns for authentication endpoints
# =============================================================================
"""
URL patterns for authentication endpoints.

Routes:
    POST /api/auth/login/                       - User login (session or JWT)
    POST /api/auth/logout/                      - User logout
    POST /api/auth/refresh/                     - Refresh JWT token
    POST /api/auth/register/                    - User registration
    GET  /api/auth/status/                      - Get current auth status
    POST /api/auth/password-reset/              - Request password reset
    POST /api/auth/password-reset/confirm/      - Confirm password reset
    GET  /api/auth/password-reset/validate/<token>/ - Validate reset token
"""

from django.urls import path

from .views import (
    LoginView,
    LogoutView,
    TokenRefreshView,
    RegisterView,
    CurrentAuthView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    PasswordResetValidateView,
)

urlpatterns = [
    path('login/', LoginView.as_view(), name='auth-login'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('refresh/', TokenRefreshView.as_view(), name='auth-refresh'),
    path('register/', RegisterView.as_view(), name='auth-register'),
    path('status/', CurrentAuthView.as_view(), name='auth-status'),
    path('password-reset/', PasswordResetRequestView.as_view(), name='auth-password-reset-request'),
    path('password-reset/confirm/', PasswordResetConfirmView.as_view(), name='auth-password-reset-confirm'),
    path('password-reset/validate/<str:token>/', PasswordResetValidateView.as_view(), name='auth-password-reset-validate'),
]

# =============================================================================
# Form Builder - User URLs
# Created: 2025-12-07
# Description: URL patterns for user management
# =============================================================================
"""
URL patterns for user management endpoints.

Routes:
    /api/users/me/              - Current user profile
    /api/users/me/password/     - Change password
    /api/users/                 - Admin user management (CRUD)
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import CurrentUserView, PasswordChangeView, UserViewSet

router = DefaultRouter()
router.register('', UserViewSet, basename='user')

urlpatterns = [
    # Current user endpoints (must come before router)
    path('me/', CurrentUserView.as_view(), name='current-user'),
    path('me/password/', PasswordChangeView.as_view(), name='change-password'),
    
    # Admin user management
    path('', include(router.urls)),
]

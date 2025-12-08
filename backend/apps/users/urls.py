# =============================================================================
# Form Builder - User URLs
# Updated: 2025-12-08
# Changes: Fixed URL names to match test expectations (user-me, user-change-password)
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
    path('me/', CurrentUserView.as_view(), name='user-me'),
    path('me/password/', PasswordChangeView.as_view(), name='user-change-password'),
    
    # Admin user management
    path('', include(router.urls)),
]

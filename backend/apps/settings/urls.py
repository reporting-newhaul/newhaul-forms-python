# =============================================================================
# Form Builder - Settings URLs
# Created: 2025-12-08
# Description: URL patterns for settings endpoints
# =============================================================================
"""
URL patterns for settings endpoints.

Routes:
    GET /api/settings/public/   - Public settings (no auth required)
    GET /api/settings/          - Get settings (admin only)
    PUT /api/settings/          - Update settings (admin only)
    PATCH /api/settings/        - Partial update (admin only)
"""

from django.urls import path
from .views import PublicSettingsView, SystemSettingsView

urlpatterns = [
    path('public/', PublicSettingsView.as_view(), name='settings-public'),
    path('', SystemSettingsView.as_view(), name='settings'),
]

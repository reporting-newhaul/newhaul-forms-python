# =============================================================================
# Form Builder - Settings URLs
# Created: 2025-12-08
# Updated: 2026-02-10
# Changes:
# - Added email template endpoints (2026-02-10)
# - Added theme endpoints (2026-01-11)
# - Fixed URL order to prevent router from blocking SystemSettingsView PATCH (2026-01-11)
# - Added background images endpoints (2026-01-08)
# Description: URL patterns for settings, theme, and email template endpoints
# =============================================================================
"""
URL patterns for settings endpoints.

Routes:
    GET /api/settings/public/                       - Public settings (no auth required)
    GET /api/settings/                              - Get settings (admin only)
    PUT /api/settings/                              - Update settings (admin only)
    PATCH /api/settings/                            - Partial update (admin only)
    
    GET /api/settings/themes/                       - List themes (authenticated)
    POST /api/settings/themes/                      - Create theme (admin only)
    GET /api/settings/themes/default/               - Get default theme (authenticated)
    GET /api/settings/themes/slug/{slug}/           - Get theme by slug (authenticated)
    GET /api/settings/themes/{id}/                  - Get theme details (authenticated)
    PUT /api/settings/themes/{id}/                  - Update theme (admin only)
    PATCH /api/settings/themes/{id}/                - Partial update (admin only)
    DELETE /api/settings/themes/{id}/               - Delete theme (admin only)
    
    GET /api/settings/background-images/            - List background images (admin)
    POST /api/settings/background-images/           - Upload background image (admin)
    GET /api/settings/background-images/{id}/       - Get background image (admin)
    PUT /api/settings/background-images/{id}/       - Update background image (admin)
    PATCH /api/settings/background-images/{id}/     - Partial update (admin)
    DELETE /api/settings/background-images/{id}/    - Delete background image (admin)
    GET /api/settings/background-images/active/     - List active images (authenticated)
    
    GET    /api/settings/email-templates/                     - List email templates (admin)
    POST   /api/settings/email-templates/                     - Create email template (admin)
    GET    /api/settings/email-templates/{id}/                - Get template details (admin)
    PUT    /api/settings/email-templates/{id}/                - Update template (admin)
    PATCH  /api/settings/email-templates/{id}/                - Partial update (admin)
    DELETE /api/settings/email-templates/{id}/                - Delete template (admin)
    GET    /api/settings/email-templates/for-form/{form_id}/ - Templates for a form (authenticated)
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    PublicSettingsView, 
    SystemSettingsView, 
    DefaultBackgroundImageViewSet,
    ActiveBackgroundImagesView,
    ThemeViewSet,
    EmailTemplateViewSet,
)

# Router for ViewSets
router = DefaultRouter()
router.register('background-images', DefaultBackgroundImageViewSet, basename='background-images')
router.register('themes', ThemeViewSet, basename='themes')
router.register('email-templates', EmailTemplateViewSet, basename='email-templates')

urlpatterns = [
    # Specific paths first
    path('public/', PublicSettingsView.as_view(), name='settings-public'),
    path('background-images/active/', ActiveBackgroundImagesView.as_view(), name='background-images-active'),
    
    # Root settings endpoint (must come before router to catch exact match)
    path('', SystemSettingsView.as_view(), name='settings'),
    
    # Router for ViewSets (catches background-images/*, themes/*, email-templates/* paths)
    path('', include(router.urls)),
]

# =============================================================================
# Form Builder - Forms URLs
# Created: 2025-12-07
# Description: URL patterns for forms, sections, questions, shares, versions
# =============================================================================
"""
URL patterns for form management endpoints.

Routes:
    /api/forms/                              - Form CRUD
    /api/forms/{id}/sections/                - Section management
    /api/forms/{id}/shares/                  - Form sharing
    /api/forms/{id}/versions/                - Version history
    /api/sections/{id}/                      - Section detail
    /api/sections/{id}/questions/            - Question management
    /api/questions/{id}/                     - Question detail
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers

from .views import (
    FormViewSet,
    FormSectionViewSet,
    QuestionViewSet,
    FormShareViewSet,
    FormVersionViewSet,
)

# Main router for forms
router = DefaultRouter()
router.register('forms', FormViewSet, basename='form')

# Nested router for sections under forms
forms_router = routers.NestedDefaultRouter(router, 'forms', lookup='form')
forms_router.register('sections', FormSectionViewSet, basename='form-sections')
forms_router.register('shares', FormShareViewSet, basename='form-shares')
forms_router.register('versions', FormVersionViewSet, basename='form-versions')

# Nested router for questions under sections
sections_router = routers.NestedDefaultRouter(forms_router, 'sections', lookup='section')
sections_router.register('questions', QuestionViewSet, basename='section-questions')

# Standalone routes for direct access
standalone_router = DefaultRouter()
standalone_router.register('sections', FormSectionViewSet, basename='section')
standalone_router.register('questions', QuestionViewSet, basename='question')

urlpatterns = [
    path('', include(router.urls)),
    path('', include(forms_router.urls)),
    path('', include(sections_router.urls)),
    path('', include(standalone_router.urls)),
]

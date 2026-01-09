# =============================================================================
# Form Builder - Response URLs
# Updated: 2025-12-29
# Changes: Added finalize endpoint for triggering notifications after file uploads
# =============================================================================
"""
URL patterns for response collection endpoints.

Routes:
    /api/forms/{form_id}/responses/          - List responses for a form
    /api/forms/{form_id}/submit/             - Submit response (public)
    /api/forms/{form_id}/finalize/{id}/      - Finalize submission (trigger notifications)
    /api/forms/{form_id}/draft/              - Save draft (public)
    /api/forms/{form_id}/resume/{token}/     - Resume draft (public)
    /api/forms/{form_id}/upload/             - Upload file (public)
    /api/responses/{id}/                     - Response detail/delete
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers

from apps.forms.urls import router as forms_router
from .views import (
    FormResponseViewSet,
    PublicFormSubmitView,
    PublicFormFinalizeView,
    PublicFormDraftView,
    PublicFormResumeView,
    FileUploadView,
)

# Nested router for responses under forms
responses_router = routers.NestedDefaultRouter(forms_router, 'forms', lookup='form')
responses_router.register('responses', FormResponseViewSet, basename='form-responses')

# Standalone router for direct response access
standalone_router = DefaultRouter()
standalone_router.register('responses', FormResponseViewSet, basename='response')

urlpatterns = [
    # Nested routes
    path('', include(responses_router.urls)),
    
    # Standalone routes
    path('', include(standalone_router.urls)),
    
    # Public submission endpoints (using slug for public access)
    path('forms/<slug:slug>/submit/', PublicFormSubmitView.as_view(), name='public-form-submit'),
    path('forms/<slug:slug>/finalize/<int:response_id>/', PublicFormFinalizeView.as_view(), name='public-form-finalize'),
    path('forms/<slug:slug>/draft/', PublicFormDraftView.as_view(), name='public-form-save-draft'),
    path('forms/<slug:slug>/resume/<str:token>/', PublicFormResumeView.as_view(), name='public-form-resume'),
    path('forms/<slug:slug>/upload/', FileUploadView.as_view(), name='public-form-upload'),
]

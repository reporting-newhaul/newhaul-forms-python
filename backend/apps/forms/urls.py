# =============================================================================
# Form Builder - Forms URLs
# Updated: 2026-01-07
# Description: URL patterns for forms, sections, questions, shares, versions, rules, webhooks, database actions, workflow, media uploads
# =============================================================================
"""
URL patterns for form management endpoints.

Routes:
    /api/forms/                              - Form CRUD
    /api/forms/{id}/sections/                - Section management
    /api/forms/{id}/shares/                  - Form sharing
    /api/forms/{id}/versions/                - Version history
    /api/forms/{id}/rules/                   - Logic rules
    /api/forms/{id}/webhooks/                - Webhooks
    /api/forms/{id}/database-actions/        - Database Actions
    /api/forms/{id}/workflow/                - Approval workflow
    /api/forms/{id}/workflow/steps/          - Workflow steps
    /api/sections/{id}/                      - Section detail
    /api/sections/{id}/questions/            - Question management
    /api/questions/{id}/                     - Question detail
    /api/upload/                             - Builder media uploads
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
    BuilderMediaUploadView,
)
from apps.logic.views import LogicRuleViewSet
from apps.webhooks.views import WebhookViewSet
from apps.database_actions.views import FormDatabaseActionViewSet
from apps.approvals.views import ApprovalWorkflowView, ApprovalStepViewSet

# Main router for forms
router = DefaultRouter()
router.register('forms', FormViewSet, basename='form')

# Nested router for sections under forms
forms_router = routers.NestedDefaultRouter(router, 'forms', lookup='form')
forms_router.register('sections', FormSectionViewSet, basename='form-sections')
forms_router.register('shares', FormShareViewSet, basename='form-shares')
forms_router.register('versions', FormVersionViewSet, basename='form-versions')
forms_router.register('rules', LogicRuleViewSet, basename='form-rules')
forms_router.register('webhooks', WebhookViewSet, basename='form-webhooks')
forms_router.register('database-actions', FormDatabaseActionViewSet, basename='form-database-actions')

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
    
    # Approval workflow routes
    path('forms/<int:form_pk>/workflow/', ApprovalWorkflowView.as_view(), name='form-workflow'),
    path('forms/<int:form_pk>/workflow/steps/', ApprovalStepViewSet.as_view({'get': 'list', 'post': 'create'}), name='workflow-steps'),
    path('forms/<int:form_pk>/workflow/steps/<int:pk>/', ApprovalStepViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}), name='workflow-step-detail'),
    path('forms/<int:form_pk>/workflow/steps/reorder/', ApprovalStepViewSet.as_view({'post': 'reorder'}), name='workflow-steps-reorder'),
    
    # Builder media uploads
    path('upload/', BuilderMediaUploadView.as_view(), name='builder-media-upload'),
]

# =============================================================================
# Form Builder - Approval URLs
# Updated: 2025-12-07
# Description: URL configuration for approval workflow API
# =============================================================================
"""
Approval URL patterns.

Routes:
    /api/forms/{form_id}/workflow/           - Workflow management
    /api/forms/{form_id}/workflow/steps/     - Step management
    /api/approvals/                          - Approval request list
    /api/approvals/pending/                  - Pending approvals for user
    /api/approvals/{id}/                     - Approval detail
    /api/approvals/{id}/approve/             - Approve step
    /api/approvals/{id}/reject/              - Reject step
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ApprovalWorkflowView, ApprovalStepViewSet, ApprovalRequestViewSet

# Router for approval requests
router = DefaultRouter()
router.register(r'approvals', ApprovalRequestViewSet, basename='approval')

# Workflow routes (to be added to forms URLs)
workflow_urlpatterns = [
    path('', ApprovalWorkflowView.as_view(), name='form-workflow'),
]

# Step routes (nested under workflow)
step_urlpatterns = [
    path('', ApprovalStepViewSet.as_view({'get': 'list', 'post': 'create'}), name='workflow-steps'),
    path('<int:pk>/', ApprovalStepViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}), name='workflow-step-detail'),
    path('reorder/', ApprovalStepViewSet.as_view({'post': 'reorder'}), name='workflow-steps-reorder'),
]

urlpatterns = [
    path('', include(router.urls)),
]

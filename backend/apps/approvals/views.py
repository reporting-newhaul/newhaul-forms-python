# =============================================================================
# Form Builder - Approval Views
# Updated: 2025-12-07
# Description: API views for approval workflow management
# =============================================================================
"""
Approval workflow API views.

Endpoints:
- GET/POST   /api/forms/{form_id}/workflow/          - Get/create workflow
- PUT/DELETE /api/forms/{form_id}/workflow/          - Update/delete workflow
- POST       /api/forms/{form_id}/workflow/steps/    - Add step
- GET        /api/approvals/pending/                 - List pending approvals
- GET        /api/approvals/{id}/                    - Get approval details
- POST       /api/approvals/{id}/approve/            - Approve current step
- POST       /api/approvals/{id}/reject/             - Reject current step
"""

from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db.models import Q

from apps.core.mixins import SuccessResponseMixin
from apps.core.permissions import IsDesigner
from apps.forms.models import Form
from .models import (
    ApprovalWorkflow, ApprovalStep, ApprovalRequest, StepAction,
    ApprovalStatus, create_approval_request
)
from .serializers import (
    ApprovalWorkflowSerializer,
    ApprovalWorkflowCreateSerializer,
    ApprovalStepSerializer,
    ApprovalStepCreateSerializer,
    ApprovalRequestSerializer,
    ApprovalRequestListSerializer,
    ApproveRejectSerializer
)


class ApprovalWorkflowView(SuccessResponseMixin, APIView):
    """
    View for managing a form's approval workflow.
    
    GET    - Get workflow details
    POST   - Create workflow
    PUT    - Update workflow
    DELETE - Delete workflow
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    
    def get_form(self, form_pk):
        """Get form and verify ownership."""
        form = get_object_or_404(Form, pk=form_pk)
        if form.owner != self.request.user and self.request.user.role != 'admin':
            return None
        return form
    
    def get(self, request, form_pk):
        """Get approval workflow for a form."""
        form = self.get_form(form_pk)
        if not form:
            return self.error_response(message='Not found', status_code=404)
        
        try:
            workflow = form.approval_workflow
            serializer = ApprovalWorkflowSerializer(workflow)
            return self.success_response(data=serializer.data)
        except ApprovalWorkflow.DoesNotExist:
            return self.success_response(data=None, message='No workflow configured')
    
    def post(self, request, form_pk):
        """Create approval workflow for a form."""
        form = self.get_form(form_pk)
        if not form:
            return self.error_response(message='Not found', status_code=404)
        
        # Check if workflow already exists
        if hasattr(form, 'approval_workflow'):
            return self.error_response(
                message='Workflow already exists. Use PUT to update.',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = ApprovalWorkflowCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        workflow = serializer.save(form=form)
        
        return self.created_response(
            data=ApprovalWorkflowSerializer(workflow).data,
            message='Approval workflow created successfully.'
        )
    
    def put(self, request, form_pk):
        """Update approval workflow."""
        form = self.get_form(form_pk)
        if not form:
            return self.error_response(message='Not found', status_code=404)
        
        try:
            workflow = form.approval_workflow
        except ApprovalWorkflow.DoesNotExist:
            return self.error_response(
                message='No workflow exists. Use POST to create.',
                status_code=status.HTTP_404_NOT_FOUND
            )
        
        serializer = ApprovalWorkflowCreateSerializer(workflow, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        workflow = serializer.save()
        
        return self.success_response(
            data=ApprovalWorkflowSerializer(workflow).data,
            message='Approval workflow updated successfully.'
        )
    
    def delete(self, request, form_pk):
        """Delete approval workflow."""
        form = self.get_form(form_pk)
        if not form:
            return self.error_response(message='Not found', status_code=404)
        
        try:
            workflow = form.approval_workflow
            workflow.delete()
            return self.no_content_response()
        except ApprovalWorkflow.DoesNotExist:
            return self.error_response(
                message='No workflow exists.',
                status_code=status.HTTP_404_NOT_FOUND
            )


class ApprovalStepViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for managing approval steps.
    
    Nested under workflow: /api/forms/{form_id}/workflow/steps/
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    
    def get_queryset(self):
        form_pk = self.kwargs.get('form_pk')
        return ApprovalStep.objects.filter(workflow__form_id=form_pk)
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ApprovalStepCreateSerializer
        return ApprovalStepSerializer
    
    def list(self, request, form_pk=None):
        """List all steps for a workflow."""
        queryset = self.get_queryset().order_by('order')
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request, form_pk=None):
        """Add a step to the workflow."""
        form = get_object_or_404(Form, pk=form_pk)
        
        try:
            workflow = form.approval_workflow
        except ApprovalWorkflow.DoesNotExist:
            return self.error_response(
                message='Create a workflow first',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Auto-assign order if not provided
        if 'order' not in serializer.validated_data:
            max_order = workflow.steps.count()
            serializer.validated_data['order'] = max_order + 1
        
        step = serializer.save(workflow=workflow)
        
        return self.created_response(
            data=ApprovalStepSerializer(step).data,
            message='Step added successfully.'
        )
    
    def update(self, request, pk=None, form_pk=None, partial=False):
        """Update a step."""
        step = self.get_object()
        serializer = self.get_serializer(step, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=ApprovalStepSerializer(step).data,
            message='Step updated successfully.'
        )
    
    def destroy(self, request, pk=None, form_pk=None):
        """Delete a step."""
        step = self.get_object()
        step.delete()
        return self.no_content_response()
    
    @action(detail=False, methods=['post'])
    def reorder(self, request, form_pk=None):
        """Reorder steps. Body: { "step_ids": [3, 1, 2] }"""
        step_ids = request.data.get('step_ids', [])
        
        for order, step_id in enumerate(step_ids, 1):
            ApprovalStep.objects.filter(
                id=step_id,
                workflow__form_id=form_pk
            ).update(order=order)
        
        return self.success_response(message='Steps reordered successfully.')


class ApprovalRequestViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for managing approval requests.
    
    Endpoints:
        GET    /api/approvals/                - List all (or pending) approvals
        GET    /api/approvals/{id}/           - Get approval details
        POST   /api/approvals/{id}/approve/   - Approve current step
        POST   /api/approvals/{id}/reject/    - Reject current step
        POST   /api/approvals/{id}/cancel/    - Cancel approval
    """
    
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Return approvals the user can see."""
        user = self.request.user
        
        if user.role == 'admin':
            return ApprovalRequest.objects.all()
        
        # Get approvals where user is an approver or form owner
        return ApprovalRequest.objects.filter(
            Q(workflow__form__owner=user) |
            Q(workflow__steps__approvers__contains=[user.id]) |
            Q(workflow__steps__approver_type='form_owner', workflow__form__owner=user)
        ).distinct()
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ApprovalRequestListSerializer
        return ApprovalRequestSerializer
    
    def list(self, request):
        """List approval requests."""
        queryset = self.filter_queryset(self.get_queryset())
        
        # Filter by status
        status_filter = request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def retrieve(self, request, pk=None):
        """Get approval details."""
        approval = self.get_object()
        serializer = ApprovalRequestSerializer(approval)
        return self.success_response(data=serializer.data)
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get approvals pending the current user's action."""
        user = request.user
        
        # Find pending approvals where user can approve current step
        pending = []
        for approval in self.get_queryset().filter(status=ApprovalStatus.PENDING):
            current_step = approval.current_step_obj
            if current_step:
                approvers = current_step.get_approvers(approval.response)
                if user in approvers:
                    pending.append(approval)
        
        serializer = ApprovalRequestListSerializer(pending, many=True)
        return self.success_response(data=serializer.data)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve the current step."""
        approval = self.get_object()
        
        if not approval.is_pending:
            return self.error_response(
                message='This approval is no longer pending',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        # Verify user can approve this step
        current_step = approval.current_step_obj
        if not current_step:
            return self.error_response(
                message='No current step found',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        approvers = current_step.get_approvers(approval.response)
        if request.user not in approvers:
            return self.error_response(
                message='You are not authorized to approve this step',
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        # Check self-approval
        if not approval.workflow.allow_self_approval:
            if approval.response.respondent == request.user:
                return self.error_response(
                    message='You cannot approve your own submission',
                    status_code=status.HTTP_403_FORBIDDEN
                )
        
        # Get or create step action
        step_action, _ = StepAction.objects.get_or_create(
            approval_request=approval,
            step=current_step,
            defaults={'status': ApprovalStatus.PENDING}
        )
        
        # Validate comment
        serializer = ApproveRejectSerializer(
            data=request.data,
            context={'step_action': step_action}
        )
        serializer.is_valid(raise_exception=True)
        
        # Perform approval
        step_action.approve(request.user, serializer.validated_data.get('comment', ''))
        
        # Refresh approval
        approval.refresh_from_db()
        
        return self.success_response(
            data=ApprovalRequestSerializer(approval).data,
            message='Step approved successfully.'
        )
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject the current step."""
        approval = self.get_object()
        
        if not approval.is_pending:
            return self.error_response(
                message='This approval is no longer pending',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        # Verify user can reject this step
        current_step = approval.current_step_obj
        if not current_step:
            return self.error_response(
                message='No current step found',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        if not current_step.can_reject:
            return self.error_response(
                message='This step does not allow rejection',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        approvers = current_step.get_approvers(approval.response)
        if request.user not in approvers:
            return self.error_response(
                message='You are not authorized to reject this step',
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        # Get or create step action
        step_action, _ = StepAction.objects.get_or_create(
            approval_request=approval,
            step=current_step,
            defaults={'status': ApprovalStatus.PENDING}
        )
        
        # Validate comment
        serializer = ApproveRejectSerializer(
            data=request.data,
            context={'step_action': step_action}
        )
        serializer.is_valid(raise_exception=True)
        
        # Perform rejection
        step_action.reject(request.user, serializer.validated_data.get('comment', ''))
        
        # Refresh approval
        approval.refresh_from_db()
        
        return self.success_response(
            data=ApprovalRequestSerializer(approval).data,
            message='Step rejected.'
        )
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel an approval request."""
        approval = self.get_object()
        
        if approval.is_complete:
            return self.error_response(
                message='This approval is already complete',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        # Only form owner or admin can cancel
        if approval.workflow.form.owner != request.user and request.user.role != 'admin':
            return self.error_response(
                message='Only the form owner can cancel approvals',
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        comment = request.data.get('comment', '')
        approval.cancel(request.user, comment)
        
        return self.success_response(
            data=ApprovalRequestSerializer(approval).data,
            message='Approval cancelled.'
        )

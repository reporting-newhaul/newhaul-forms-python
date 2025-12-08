# =============================================================================
# Form Builder - Approval Tests
# Created: 2025-12-07
# Description: Test suite for approval workflows
# =============================================================================
"""
Tests for the approvals app.

Coverage:
- ApprovalWorkflow model
- ApprovalStep model
- ApprovalRequest model
- Approval workflow execution
- Multi-step approval process
"""

import pytest
from django.urls import reverse
from rest_framework import status
from django.utils import timezone

from apps.approvals.models import (
    ApprovalWorkflow, ApprovalStep, ApprovalRequest, StepAction,
    ApprovalStatus, ApproverType, create_approval_request
)
from tests.factories import (
    UserFactory, AdminUserFactory, DesignerUserFactory, FormFactory,
    FormResponseFactory, SubmittedResponseFactory, ApprovalWorkflowFactory,
    ApprovalStepFactory, ApprovalRequestFactory
)


# =============================================================================
# ApprovalWorkflow Model Tests
# =============================================================================

@pytest.mark.django_db
class TestApprovalWorkflowModel:
    """Tests for ApprovalWorkflow model."""
    
    def test_create_workflow(self):
        """Test creating an approval workflow."""
        form = FormFactory()
        workflow = ApprovalWorkflow.objects.create(
            form=form,
            name='Standard Approval',
            is_active=True
        )
        
        assert workflow.id is not None
        assert workflow.form == form
        assert workflow.is_active
    
    def test_workflow_str(self):
        """Test workflow string representation."""
        form = FormFactory(title='Employee Survey')
        workflow = ApprovalWorkflowFactory(form=form, name='HR Review')
        assert 'Employee Survey' in str(workflow)
    
    def test_step_count(self):
        """Test step_count property."""
        workflow = ApprovalWorkflowFactory()
        ApprovalStepFactory.create_batch(3, workflow=workflow)
        
        assert workflow.step_count == 3
    
    def test_one_workflow_per_form(self):
        """Test that a form can only have one workflow."""
        form = FormFactory()
        ApprovalWorkflowFactory(form=form)
        
        # Second workflow should fail
        with pytest.raises(Exception):  # IntegrityError
            ApprovalWorkflowFactory(form=form)


# =============================================================================
# ApprovalStep Model Tests
# =============================================================================

@pytest.mark.django_db
class TestApprovalStepModel:
    """Tests for ApprovalStep model."""
    
    def test_create_step(self):
        """Test creating an approval step."""
        workflow = ApprovalWorkflowFactory()
        step = ApprovalStep.objects.create(
            workflow=workflow,
            order=1,
            name='Manager Review',
            approver_type=ApproverType.USER
        )
        
        assert step.id is not None
        assert step.workflow == workflow
    
    def test_step_ordering(self):
        """Test steps are ordered by order field."""
        workflow = ApprovalWorkflowFactory()
        s2 = ApprovalStepFactory(workflow=workflow, order=2)
        s1 = ApprovalStepFactory(workflow=workflow, order=1)
        s3 = ApprovalStepFactory(workflow=workflow, order=3)
        
        steps = list(workflow.steps.all())
        assert steps[0].order == 1
        assert steps[1].order == 2
        assert steps[2].order == 3
    
    def test_get_approvers_user_type(self):
        """Test get_approvers for user-based approval."""
        admin = AdminUserFactory()
        workflow = ApprovalWorkflowFactory()
        step = ApprovalStepFactory(
            workflow=workflow,
            approver_type=ApproverType.USER,
            approvers=[admin.id]
        )
        
        approvers = step.get_approvers()
        assert admin in approvers
    
    def test_get_approvers_role_type(self):
        """Test get_approvers for role-based approval."""
        AdminUserFactory()
        AdminUserFactory()
        
        workflow = ApprovalWorkflowFactory()
        step = ApprovalStepFactory(
            workflow=workflow,
            approver_type=ApproverType.ROLE,
            role='admin'
        )
        
        approvers = step.get_approvers()
        assert approvers.count() >= 2
    
    def test_get_approvers_form_owner(self):
        """Test get_approvers for form owner approval."""
        owner = DesignerUserFactory()
        form = FormFactory(owner=owner)
        workflow = ApprovalWorkflowFactory(form=form)
        step = ApprovalStepFactory(
            workflow=workflow,
            approver_type=ApproverType.FORM_OWNER
        )
        
        approvers = step.get_approvers()
        assert owner in approvers


# =============================================================================
# ApprovalRequest Model Tests
# =============================================================================

@pytest.mark.django_db
class TestApprovalRequestModel:
    """Tests for ApprovalRequest model."""
    
    def test_create_request(self):
        """Test creating an approval request."""
        response = SubmittedResponseFactory()
        workflow = ApprovalWorkflowFactory(form=response.form)
        
        request = ApprovalRequest.objects.create(
            response=response,
            workflow=workflow,
            current_step=1,
            status=ApprovalStatus.PENDING
        )
        
        assert request.id is not None
        assert request.is_pending
    
    def test_current_step_obj(self):
        """Test current_step_obj property."""
        workflow = ApprovalWorkflowFactory()
        step1 = ApprovalStepFactory(workflow=workflow, order=1, name='Step 1')
        ApprovalStepFactory(workflow=workflow, order=2, name='Step 2')
        
        response = SubmittedResponseFactory(form=workflow.form)
        request = ApprovalRequestFactory(response=response, workflow=workflow, current_step=1)
        
        assert request.current_step_obj == step1
    
    def test_is_pending(self):
        """Test is_pending property."""
        request = ApprovalRequestFactory(status='pending')
        assert request.is_pending
        
        request.status = 'approved'
        assert not request.is_pending
    
    def test_is_complete(self):
        """Test is_complete property."""
        request = ApprovalRequestFactory(status='pending')
        assert not request.is_complete
        
        request.status = 'approved'
        assert request.is_complete
        
        request.status = 'rejected'
        assert request.is_complete


# =============================================================================
# Approval Process Tests
# =============================================================================

@pytest.mark.django_db
class TestApprovalProcess:
    """Tests for the approval process flow."""
    
    def test_advance_to_next_step(self, mocker):
        """Test advancing to next step."""
        # Mock email sending
        mocker.patch('apps.approvals.models.send_template_email')
        
        workflow = ApprovalWorkflowFactory()
        ApprovalStepFactory(workflow=workflow, order=1)
        ApprovalStepFactory(workflow=workflow, order=2)
        
        response = SubmittedResponseFactory(form=workflow.form)
        request = ApprovalRequestFactory(
            response=response,
            workflow=workflow,
            current_step=1
        )
        
        # Advance to next step
        has_more = request.advance_to_next_step()
        
        assert has_more
        assert request.current_step == 2
        assert request.status == ApprovalStatus.PENDING
    
    def test_advance_completes_workflow(self, mocker):
        """Test advancing when no more steps."""
        mocker.patch('apps.approvals.models.send_template_email')
        
        workflow = ApprovalWorkflowFactory()
        ApprovalStepFactory(workflow=workflow, order=1)
        
        response = SubmittedResponseFactory(form=workflow.form)
        request = ApprovalRequestFactory(
            response=response,
            workflow=workflow,
            current_step=1
        )
        
        # Advance (should complete)
        has_more = request.advance_to_next_step()
        
        assert not has_more
        assert request.status == ApprovalStatus.APPROVED
        assert request.completed_at is not None
    
    def test_reject_cancels_workflow(self, mocker):
        """Test rejection cancels workflow."""
        mocker.patch('apps.approvals.models.send_template_email')
        
        workflow = ApprovalWorkflowFactory()
        ApprovalStepFactory(workflow=workflow, order=1, rejection_returns_to=None)
        
        response = SubmittedResponseFactory(form=workflow.form)
        request = ApprovalRequestFactory(
            response=response,
            workflow=workflow,
            current_step=1
        )
        
        user = AdminUserFactory()
        request.reject(user, 'Not acceptable')
        
        assert request.status == ApprovalStatus.REJECTED
        assert request.final_comment == 'Not acceptable'
    
    def test_reject_returns_to_step(self, mocker):
        """Test rejection returns to earlier step."""
        mocker.patch('apps.approvals.models.send_template_email')
        
        workflow = ApprovalWorkflowFactory()
        ApprovalStepFactory(workflow=workflow, order=1)
        ApprovalStepFactory(workflow=workflow, order=2, rejection_returns_to=1)
        
        response = SubmittedResponseFactory(form=workflow.form)
        request = ApprovalRequestFactory(
            response=response,
            workflow=workflow,
            current_step=2
        )
        
        user = AdminUserFactory()
        request.reject(user, 'Needs revision')
        
        assert request.current_step == 1
        assert request.status == ApprovalStatus.PENDING
    
    def test_cancel_workflow(self):
        """Test cancelling a workflow."""
        request = ApprovalRequestFactory(status='pending')
        user = AdminUserFactory()
        
        request.cancel(user, 'No longer needed')
        
        assert request.status == ApprovalStatus.CANCELLED
        assert request.completed_at is not None


# =============================================================================
# Create Approval Request Function Tests
# =============================================================================

@pytest.mark.django_db
class TestCreateApprovalRequest:
    """Tests for create_approval_request function."""
    
    def test_create_request_for_form_with_workflow(self, mocker):
        """Test creating approval request when workflow exists."""
        mocker.patch('apps.approvals.models.send_template_email')
        
        form = FormFactory()
        workflow = ApprovalWorkflowFactory(form=form)
        ApprovalStepFactory(workflow=workflow, order=1)
        
        response = SubmittedResponseFactory(form=form)
        
        request = create_approval_request(response)
        
        assert request is not None
        assert request.response == response
        assert request.workflow == workflow
        assert request.current_step == 1
    
    def test_no_request_without_workflow(self):
        """Test no request created when no workflow."""
        response = SubmittedResponseFactory()
        
        request = create_approval_request(response)
        
        assert request is None
    
    def test_no_request_for_inactive_workflow(self):
        """Test no request for inactive workflow."""
        form = FormFactory()
        ApprovalWorkflowFactory(form=form, is_active=False)
        
        response = SubmittedResponseFactory(form=form)
        
        request = create_approval_request(response)
        
        assert request is None


# =============================================================================
# Approval API Tests
# =============================================================================

@pytest.mark.django_db
class TestApprovalAPI:
    """Tests for Approval API endpoints."""
    
    def test_get_workflow(self, designer_client, designer_user):
        """Test getting workflow for a form."""
        form = FormFactory(owner=designer_user)
        ApprovalWorkflowFactory(form=form, name='Test Workflow')
        
        url = reverse('form-workflow', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['name'] == 'Test Workflow'
    
    def test_create_workflow(self, designer_client, designer_user):
        """Test creating a workflow."""
        form = FormFactory(owner=designer_user)
        
        url = reverse('form-workflow', args=[form.id])
        data = {
            'name': 'New Workflow',
            'is_active': True,
            'steps': [
                {'name': 'Manager Review', 'approver_type': 'form_owner'}
            ]
        }
        response = designer_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert ApprovalWorkflow.objects.filter(form=form).exists()
    
    def test_list_pending_approvals(self, admin_client, admin_user):
        """Test listing pending approvals for user."""
        workflow = ApprovalWorkflowFactory()
        ApprovalStepFactory(
            workflow=workflow,
            approver_type=ApproverType.USER,
            approvers=[admin_user.id]
        )
        
        response = SubmittedResponseFactory(form=workflow.form)
        ApprovalRequestFactory(
            response=response,
            workflow=workflow,
            status='pending'
        )
        
        url = reverse('approval-pending')
        api_response = admin_client.get(url)
        
        assert api_response.status_code == status.HTTP_200_OK
    
    def test_approve_step(self, admin_client, admin_user, mocker):
        """Test approving a step."""
        mocker.patch('apps.approvals.models.send_template_email')
        
        workflow = ApprovalWorkflowFactory()
        step = ApprovalStepFactory(
            workflow=workflow,
            order=1,
            approver_type=ApproverType.USER,
            approvers=[admin_user.id]
        )
        
        response = SubmittedResponseFactory(form=workflow.form)
        request = ApprovalRequestFactory(
            response=response,
            workflow=workflow,
            current_step=1
        )
        StepAction.objects.create(
            approval_request=request,
            step=step,
            status=ApprovalStatus.PENDING
        )
        
        url = reverse('approval-approve', args=[request.id])
        api_response = admin_client.post(url, {'comment': 'Looks good!'})
        
        assert api_response.status_code == status.HTTP_200_OK
    
    def test_reject_step(self, admin_client, admin_user, mocker):
        """Test rejecting a step."""
        mocker.patch('apps.approvals.models.send_template_email')
        
        workflow = ApprovalWorkflowFactory()
        step = ApprovalStepFactory(
            workflow=workflow,
            order=1,
            approver_type=ApproverType.USER,
            approvers=[admin_user.id],
            can_reject=True
        )
        
        response = SubmittedResponseFactory(form=workflow.form)
        request = ApprovalRequestFactory(
            response=response,
            workflow=workflow,
            current_step=1
        )
        StepAction.objects.create(
            approval_request=request,
            step=step,
            status=ApprovalStatus.PENDING
        )
        
        url = reverse('approval-reject', args=[request.id])
        api_response = admin_client.post(url, {'comment': 'Needs changes'})
        
        assert api_response.status_code == status.HTTP_200_OK


# =============================================================================
# Approval Factory Tests
# =============================================================================

@pytest.mark.django_db
class TestApprovalFactories:
    """Tests for approval factories."""
    
    def test_workflow_factory(self):
        """Test ApprovalWorkflowFactory."""
        workflow = ApprovalWorkflowFactory()
        assert workflow.id is not None
        assert workflow.form is not None
        assert workflow.is_active
    
    def test_step_factory(self):
        """Test ApprovalStepFactory."""
        step = ApprovalStepFactory()
        assert step.id is not None
        assert step.workflow is not None
    
    def test_request_factory(self):
        """Test ApprovalRequestFactory."""
        request = ApprovalRequestFactory()
        assert request.id is not None
        assert request.status == 'pending'

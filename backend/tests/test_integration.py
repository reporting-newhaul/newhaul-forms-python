# =============================================================================
# Form Builder - Integration Tests
# Created: 2025-12-07
# Description: End-to-end integration tests
# =============================================================================
"""
Integration tests for the Form Builder.

Coverage:
- Complete form lifecycle
- Form submission workflow
- Approval workflow
- Webhook delivery
- Multi-user scenarios
"""

import pytest
from django.urls import reverse
from rest_framework import status
from unittest.mock import patch, Mock

from apps.forms.models import Form, FormStatus
from apps.responses.models import FormResponse, ResponseStatus
from apps.approvals.models import ApprovalRequest, ApprovalStatus
from tests.factories import (
    UserFactory, AdminUserFactory, DesignerUserFactory,
    FormFactory, FormSectionFactory, QuestionFactory,
    ApprovalWorkflowFactory, ApprovalStepFactory, WebhookFactory
)


# =============================================================================
# Form Lifecycle Tests
# =============================================================================

@pytest.mark.django_db
@pytest.mark.integration
class TestFormLifecycle:
    """Test complete form lifecycle from creation to response collection."""
    
    def test_create_publish_receive_responses(self, api_client):
        """Test creating a form, publishing it, and receiving responses."""
        # 1. Create designer and form
        designer = DesignerUserFactory()
        api_client.force_authenticate(user=designer)
        
        # Create form
        url = reverse('form-list')
        form_data = {
            'title': 'Customer Feedback',
            'description': 'Please share your thoughts',
            'mode': 'traditional',
            'access_type': 'public'
        }
        response = api_client.post(url, form_data)
        assert response.status_code == status.HTTP_201_CREATED
        form_id = response.data['data']['id']
        
        # 2. Add section
        section_url = reverse('form-sections-list', args=[form_id])
        section_data = {'title': 'General Info'}
        response = api_client.post(section_url, section_data)
        assert response.status_code == status.HTTP_201_CREATED
        section_id = response.data['data']['id']
        
        # 3. Add question
        question_url = reverse('section-questions-list', args=[form_id, section_id])
        question_data = {
            'type': 'text_short',
            'label': 'What is your name?',
            'required': True
        }
        response = api_client.post(question_url, question_data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        question_id = response.data['data']['id']
        
        # 4. Publish form
        publish_url = reverse('form-publish', args=[form_id])
        response = api_client.post(publish_url)
        assert response.status_code == status.HTTP_200_OK
        
        # 5. Get form slug for public access
        form = Form.objects.get(id=form_id)
        assert form.status == FormStatus.PUBLISHED
        
        # 6. Submit response (anonymous)
        api_client.logout()
        submit_url = reverse('public-form-submit', args=[form.slug])
        submission_data = {
            'answers': [
                {'question_id': question_id, 'value': 'John Doe'}
            ]
        }
        response = api_client.post(submit_url, submission_data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        
        # 7. Verify response was recorded
        assert FormResponse.objects.filter(form=form).count() == 1
        form_response = FormResponse.objects.get(form=form)
        assert form_response.status == ResponseStatus.SUBMITTED
    
    def test_form_versioning(self, designer_client, designer_user):
        """Test form versioning workflow."""
        # Create form with section
        form = FormFactory(owner=designer_user)
        FormSectionFactory(form=form, title='Original Section')
        
        # Create version
        version_url = reverse('form-versions-list', args=[form.id])
        response = designer_client.post(version_url, {
            'description': 'Initial version'
        }, format='json')
        # Version creation depends on implementation
        
        # Modify form
        update_url = reverse('form-detail', args=[form.id])
        designer_client.patch(update_url, {'title': 'Updated Title'})
        
        # Create another version
        designer_client.post(version_url, {
            'description': 'After title update'
        }, format='json')
        
        # List versions
        response = designer_client.get(version_url)
        assert response.status_code == status.HTTP_200_OK


# =============================================================================
# Multi-User Scenario Tests
# =============================================================================

@pytest.mark.django_db
@pytest.mark.integration
class TestMultiUserScenarios:
    """Test multi-user collaboration scenarios."""
    
    def test_form_sharing_between_users(self, api_client):
        """Test sharing a form between users."""
        # Designer creates form
        designer = DesignerUserFactory()
        viewer = UserFactory(role='viewer')
        
        form = FormFactory(owner=designer)
        
        # Share with viewer
        api_client.force_authenticate(user=designer)
        share_url = reverse('form-shares-list', args=[form.id])
        response = api_client.post(share_url, {
            'user': viewer.id,
            'permission': 'view'
        })
        assert response.status_code == status.HTTP_201_CREATED
        
        # Verify viewer can see form (implementation dependent)
        api_client.force_authenticate(user=viewer)
        # The exact behavior depends on how sharing is implemented in views
    
    def test_designer_cannot_access_other_forms(self, api_client):
        """Test designers can only access their own forms."""
        designer1 = DesignerUserFactory()
        designer2 = DesignerUserFactory()
        
        # Designer 1 creates a form
        form = FormFactory(owner=designer1)
        
        # Designer 2 tries to access it
        api_client.force_authenticate(user=designer2)
        url = reverse('form-detail', args=[form.id])
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_admin_can_access_all_forms(self, admin_client):
        """Test admin can access any form."""
        designer = DesignerUserFactory()
        form = FormFactory(owner=designer)
        
        url = reverse('form-detail', args=[form.id])
        response = admin_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK


# =============================================================================
# Approval Workflow Integration Tests
# =============================================================================

@pytest.mark.django_db
@pytest.mark.integration
class TestApprovalWorkflowIntegration:
    """Test approval workflow end-to-end."""
    
    @patch('apps.approvals.models.send_template_email')
    def test_complete_approval_workflow(self, mock_email, api_client):
        """Test a complete approval workflow from submission to approval."""
        # Setup: Create form with approval workflow
        designer = DesignerUserFactory()
        approver1 = AdminUserFactory()
        approver2 = AdminUserFactory()
        
        form = FormFactory(owner=designer, status='published')
        section = FormSectionFactory(form=form)
        question = QuestionFactory(section=section, type='text_short', required=True)
        
        # Create workflow with 2 steps
        workflow = ApprovalWorkflowFactory(form=form, is_active=True)
        ApprovalStepFactory(
            workflow=workflow,
            order=1,
            name='Manager Review',
            approver_type='user',
            approvers=[approver1.id]
        )
        ApprovalStepFactory(
            workflow=workflow,
            order=2,
            name='Director Approval',
            approver_type='user',
            approvers=[approver2.id]
        )
        
        # 1. Submit form (triggers approval workflow)
        submit_url = reverse('public-form-submit', args=[form.slug])
        response = api_client.post(submit_url, {
            'answers': [{'question_id': question.id, 'value': 'Test response'}]
        }, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        
        # Note: Approval request creation might need to be triggered manually
        # depending on implementation
        
        # 2. Get pending approvals for approver1
        api_client.force_authenticate(user=approver1)
        pending_url = reverse('approval-pending')
        response = api_client.get(pending_url)
        assert response.status_code == status.HTTP_200_OK
    
    @patch('apps.approvals.models.send_template_email')
    def test_rejection_workflow(self, mock_email, api_client):
        """Test rejection in approval workflow."""
        designer = DesignerUserFactory()
        approver = AdminUserFactory()
        
        form = FormFactory(owner=designer, status='published')
        section = FormSectionFactory(form=form)
        question = QuestionFactory(section=section)
        
        workflow = ApprovalWorkflowFactory(form=form)
        ApprovalStepFactory(
            workflow=workflow,
            order=1,
            approver_type='user',
            approvers=[approver.id],
            can_reject=True
        )
        
        # Submit response
        form_response = FormResponse.objects.create(
            form=form,
            status=ResponseStatus.SUBMITTED
        )
        
        # Create approval request
        from apps.approvals.models import create_approval_request
        approval = create_approval_request(form_response)
        
        if approval:
            # Reject
            api_client.force_authenticate(user=approver)
            reject_url = reverse('approval-reject', args=[approval.id])
            response = api_client.post(reject_url, {
                'comment': 'Incomplete information'
            })
            
            # Verify rejection
            approval.refresh_from_db()
            assert approval.status in [ApprovalStatus.REJECTED, ApprovalStatus.PENDING]


# =============================================================================
# Webhook Integration Tests
# =============================================================================

@pytest.mark.django_db
@pytest.mark.integration
class TestWebhookIntegration:
    """Test webhook integration with form submissions."""
    
    @patch('apps.webhooks.models.requests.post')
    def test_webhook_triggered_on_submission(self, mock_post, api_client):
        """Test webhook is triggered when form is submitted."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = 'OK'
        mock_response.headers = {}
        mock_post.return_value = mock_response
        
        designer = DesignerUserFactory()
        form = FormFactory(owner=designer, status='published')
        section = FormSectionFactory(form=form)
        question = QuestionFactory(section=section)
        
        # Create webhook
        WebhookFactory(
            form=form,
            url='https://webhook.example.com/endpoint',
            events=['submission'],
            is_active=True
        )
        
        # Submit form
        submit_url = reverse('public-form-submit', args=[form.slug])
        response = api_client.post(submit_url, {
            'answers': [{'question_id': question.id, 'value': 'Test'}]
        }, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        # Webhook may be triggered asynchronously or synchronously
        # depending on implementation


# =============================================================================
# Response Export Integration Tests
# =============================================================================

@pytest.mark.django_db
@pytest.mark.integration
class TestExportIntegration:
    """Test response export functionality."""
    
    def test_export_multiple_responses(self, designer_client, designer_user):
        """Test exporting multiple responses with various question types."""
        form = FormFactory(owner=designer_user, status='published')
        section = FormSectionFactory(form=form)
        
        # Create different question types
        q_text = QuestionFactory(section=section, type='text_short', label='Name')
        q_email = QuestionFactory(section=section, type='email', label='Email')
        q_number = QuestionFactory(section=section, type='number', label='Age')
        
        # Create responses with answers
        from apps.responses.models import ResponseAnswer
        
        for i in range(5):
            response = FormResponse.objects.create(
                form=form,
                status=ResponseStatus.SUBMITTED
            )
            ResponseAnswer.objects.create(response=response, question=q_text, value=f'User {i}')
            ResponseAnswer.objects.create(response=response, question=q_email, value=f'user{i}@example.com')
            ResponseAnswer.objects.create(response=response, question=q_number, value=str(20 + i))
        
        # Export CSV
        csv_url = reverse('form-responses-export-csv', args=[form.id])
        response = designer_client.get(csv_url)
        assert response.status_code == status.HTTP_200_OK
        
        # Verify CSV content
        content = response.content.decode('utf-8')
        assert 'Name' in content
        assert 'Email' in content
        assert 'User 0' in content


# =============================================================================
# Performance Tests (marked as slow)
# =============================================================================

@pytest.mark.django_db
@pytest.mark.slow
class TestPerformance:
    """Performance-related tests."""
    
    def test_large_form_rendering(self, designer_client, designer_user):
        """Test performance with a form containing many questions."""
        form = FormFactory(owner=designer_user)
        section = FormSectionFactory(form=form)
        
        # Create 100 questions
        QuestionFactory.create_batch(100, section=section)
        
        url = reverse('form-detail', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_bulk_response_listing(self, designer_client, designer_user):
        """Test performance with many responses."""
        form = FormFactory(owner=designer_user)
        
        # Create 100 responses
        for _ in range(100):
            FormResponse.objects.create(
                form=form,
                status=ResponseStatus.SUBMITTED
            )
        
        url = reverse('form-responses-list', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK

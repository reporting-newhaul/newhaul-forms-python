# =============================================================================
# Form Builder - Response Tests
# Created: 2025-12-07
# Description: Test suite for form responses and answers
# =============================================================================
"""
Tests for the responses app.

Coverage:
- FormResponse model
- ResponseAnswer model
- Response submission
- Response export (CSV, XLSX, JSON)
- Analytics endpoints
"""

import pytest
from django.urls import reverse
from rest_framework import status
from django.utils import timezone

from apps.responses.models import FormResponse, ResponseAnswer, ResponseStatus
from tests.factories import (
    UserFactory, DesignerUserFactory, FormFactory, PublishedFormFactory,
    FormSectionFactory, QuestionFactory, FormResponseFactory,
    SubmittedResponseFactory, ResponseAnswerFactory
)


# =============================================================================
# FormResponse Model Tests
# =============================================================================

@pytest.mark.django_db
class TestFormResponseModel:
    """Tests for FormResponse model."""
    
    def test_create_response(self):
        """Test creating a form response."""
        form = PublishedFormFactory()
        user = UserFactory()
        
        response = FormResponse.objects.create(
            form=form,
            respondent=user,
            status=ResponseStatus.DRAFT
        )
        
        assert response.id is not None
        assert response.resume_token  # Auto-generated
        assert response.status == ResponseStatus.DRAFT
    
    def test_response_str(self):
        """Test response string representation."""
        response = FormResponseFactory()
        string = str(response)
        # Should contain some identifying info
        assert str(response.id) in string or response.form.title in string
    
    def test_anonymous_response(self):
        """Test creating anonymous response."""
        form = PublishedFormFactory()
        response = FormResponse.objects.create(
            form=form,
            respondent=None,
            status=ResponseStatus.DRAFT
        )
        assert response.respondent is None
    
    def test_resume_token_unique(self):
        """Test resume tokens are unique."""
        form = PublishedFormFactory()
        r1 = FormResponse.objects.create(form=form)
        r2 = FormResponse.objects.create(form=form)
        
        assert r1.resume_token != r2.resume_token
    
    def test_completion_time(self):
        """Test completion time calculation."""
        response = SubmittedResponseFactory()
        # completion_time is calculated from created_at to submitted_at
        assert response.submitted_at is not None


# =============================================================================
# ResponseAnswer Model Tests
# =============================================================================

@pytest.mark.django_db
class TestResponseAnswerModel:
    """Tests for ResponseAnswer model."""
    
    def test_create_answer(self):
        """Test creating a response answer."""
        form = PublishedFormFactory()
        section = FormSectionFactory(form=form)
        question = QuestionFactory(section=section, type='text_short')
        response = FormResponseFactory(form=form)
        
        answer = ResponseAnswer.objects.create(
            response=response,
            question=question,
            value='Test answer'
        )
        
        assert answer.id is not None
        assert answer.value == 'Test answer'
    
    def test_answer_multiple_values(self):
        """Test answer with multiple values (checkbox)."""
        form = PublishedFormFactory()
        section = FormSectionFactory(form=form)
        question = QuestionFactory(section=section, type='checkbox')
        response = FormResponseFactory(form=form)
        
        answer = ResponseAnswer.objects.create(
            response=response,
            question=question,
            values=['option1', 'option2', 'option3']
        )
        
        assert len(answer.values) == 3
    
    def test_display_value(self):
        """Test display_value property."""
        answer = ResponseAnswerFactory(value='Test Value')
        assert answer.display_value == 'Test Value'
    
    def test_display_value_multiple(self):
        """Test display_value for multiple values."""
        answer = ResponseAnswerFactory(value='', values=['a', 'b', 'c'])
        display = answer.display_value
        assert 'a' in display and 'b' in display and 'c' in display


# =============================================================================
# Response API Tests
# =============================================================================

@pytest.mark.django_db
class TestResponseAPI:
    """Tests for Response API endpoints."""
    
    def test_list_responses(self, designer_client, designer_user):
        """Test listing responses for a form."""
        form = FormFactory(owner=designer_user)
        FormResponseFactory.create_batch(3, form=form)
        
        url = reverse('form-responses-list', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['count'] == 3
    
    def test_response_detail(self, designer_client, designer_user):
        """Test retrieving response details."""
        form = FormFactory(owner=designer_user)
        form_response = FormResponseFactory(form=form)
        
        url = reverse('form-responses-detail', args=[form.id, form_response.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['id'] == form_response.id
    
    def test_delete_response(self, designer_client, designer_user):
        """Test deleting a response."""
        form = FormFactory(owner=designer_user)
        form_response = FormResponseFactory(form=form)
        
        url = reverse('form-responses-detail', args=[form.id, form_response.id])
        response = designer_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not FormResponse.objects.filter(id=form_response.id).exists()
    
    def test_filter_by_status(self, designer_client, designer_user):
        """Test filtering responses by status."""
        form = FormFactory(owner=designer_user)
        SubmittedResponseFactory.create_batch(2, form=form)
        FormResponseFactory.create_batch(3, form=form, status='draft')
        
        url = reverse('form-responses-list', args=[form.id]) + '?status=submitted'
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['count'] == 2


# =============================================================================
# Public Submission Tests
# =============================================================================

@pytest.mark.django_db
class TestPublicSubmission:
    """Tests for public form submission."""
    
    def test_submit_to_public_form(self, api_client):
        """Test submitting to a public form."""
        form = PublishedFormFactory(access_type='public')
        section = FormSectionFactory(form=form)
        question = QuestionFactory(section=section, type='text_short', required=True)
        
        url = reverse('public-form-submit', args=[form.slug])
        data = {
            'answers': [
                {'question_id': question.id, 'value': 'Test answer'}
            ]
        }
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert FormResponse.objects.filter(form=form).exists()
    
    def test_submit_missing_required(self, api_client):
        """Test validation for required questions."""
        form = PublishedFormFactory(access_type='public')
        section = FormSectionFactory(form=form)
        QuestionFactory(section=section, type='text_short', required=True)
        
        url = reverse('public-form-submit', args=[form.slug])
        data = {'answers': []}  # Missing required answer
        response = api_client.post(url, data, format='json')
        
        # DRF returns 422 for validation errors when raise_exception=True
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_save_draft(self, api_client):
        """Test saving draft response."""
        form = PublishedFormFactory(access_type='public')
        section = FormSectionFactory(form=form)
        question = QuestionFactory(section=section, type='text_short')
        
        url = reverse('public-form-save-draft', args=[form.slug])
        data = {
            'answers': [
                {'question_id': question.id, 'value': 'Partial'}
            ]
        }
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'resume_token' in response.data['data']
    
    def test_resume_draft(self, api_client):
        """Test resuming a draft response."""
        form = PublishedFormFactory(access_type='public')
        draft = FormResponseFactory(form=form, status='draft')
        
        url = reverse('public-form-resume', args=[form.slug, draft.resume_token])
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK


# =============================================================================
# Export Tests
# =============================================================================

@pytest.mark.django_db
class TestResponseExport:
    """Tests for response export functionality."""
    
    def test_export_csv(self, designer_client, designer_user):
        """Test exporting responses as CSV."""
        form = FormFactory(owner=designer_user)
        section = FormSectionFactory(form=form)
        QuestionFactory(section=section)
        SubmittedResponseFactory.create_batch(3, form=form)
        
        url = reverse('form-responses-export-csv', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'text/csv' in response['Content-Type']
        assert 'attachment' in response['Content-Disposition']
    
    def test_export_xlsx(self, designer_client, designer_user):
        """Test exporting responses as Excel."""
        form = FormFactory(owner=designer_user)
        section = FormSectionFactory(form=form)
        QuestionFactory(section=section)
        SubmittedResponseFactory.create_batch(3, form=form)
        
        url = reverse('form-responses-export-xlsx', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'spreadsheet' in response['Content-Type'] or 'excel' in response['Content-Type'].lower()
    
    def test_export_json(self, designer_client, designer_user):
        """Test exporting responses as JSON."""
        form = FormFactory(owner=designer_user)
        SubmittedResponseFactory.create_batch(2, form=form)
        
        url = reverse('form-responses-export-json', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'application/json' in response['Content-Type']


# =============================================================================
# Analytics Tests
# =============================================================================

@pytest.mark.django_db
class TestResponseAnalytics:
    """Tests for response analytics."""
    
    def test_analytics_endpoint(self, designer_client, designer_user):
        """Test analytics endpoint."""
        form = FormFactory(owner=designer_user)
        SubmittedResponseFactory.create_batch(5, form=form)
        FormResponseFactory.create_batch(2, form=form, status='draft')
        
        url = reverse('form-responses-analytics', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.data['data']
        assert 'total_responses' in data
        assert 'submitted_count' in data
        assert data['submitted_count'] == 5
    
    def test_dropoff_analysis(self, designer_client, designer_user):
        """Test drop-off analysis endpoint."""
        form = FormFactory(owner=designer_user)
        section = FormSectionFactory(form=form)
        QuestionFactory.create_batch(3, section=section)
        SubmittedResponseFactory.create_batch(3, form=form)
        
        url = reverse('form-responses-dropoff', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'dropoff' in response.data['data']
    
    def test_charts_endpoint(self, designer_client, designer_user):
        """Test charts endpoint for choice questions."""
        form = FormFactory(owner=designer_user)
        section = FormSectionFactory(form=form)
        QuestionFactory(section=section, type='radio')
        SubmittedResponseFactory.create_batch(3, form=form)
        
        url = reverse('form-responses-charts', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK


# =============================================================================
# Response Factory Tests
# =============================================================================

@pytest.mark.django_db
class TestResponseFactory:
    """Tests for response factories."""
    
    def test_response_factory(self):
        """Test FormResponseFactory creates valid response."""
        response = FormResponseFactory()
        assert response.id is not None
        assert response.form is not None
        assert response.status == 'draft'
    
    def test_submitted_response_factory(self):
        """Test SubmittedResponseFactory creates submitted response."""
        response = SubmittedResponseFactory()
        assert response.status == 'submitted'
        assert response.submitted_at is not None
    
    def test_answer_factory(self):
        """Test ResponseAnswerFactory creates valid answer."""
        answer = ResponseAnswerFactory()
        assert answer.id is not None
        assert answer.response is not None
        assert answer.question is not None

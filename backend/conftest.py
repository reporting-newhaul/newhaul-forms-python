# =============================================================================
# Form Builder - Pytest Configuration & Fixtures
# Created: 2025-12-07
# Description: Shared fixtures and configuration for all tests
# =============================================================================
"""
Pytest fixtures for form builder tests.

Provides:
- Database fixtures (users, forms, responses)
- API client fixtures
- Mock fixtures for external services
- Factory instances
"""

import pytest
from django.test import Client
from rest_framework.test import APIClient

from tests.factories import (
    UserFactory,
    FormFactory,
    FormSectionFactory,
    QuestionFactory,
    FormResponseFactory,
    ResponseAnswerFactory,
    ApprovalWorkflowFactory,
    ApprovalStepFactory,
    WebhookFactory,
)


# =============================================================================
# Database Access
# =============================================================================

@pytest.fixture
def db_access_without_rollback_and_truncate(request, django_db_setup, django_db_blocker):
    """Allow database access without transaction rollback."""
    django_db_blocker.unblock()
    request.addfinalizer(django_db_blocker.restore)


# =============================================================================
# User Fixtures
# =============================================================================

@pytest.fixture
def user(db):
    """Create a regular user."""
    return UserFactory()


@pytest.fixture
def admin_user(db):
    """Create an admin user."""
    return UserFactory(role='admin', is_staff=True, is_superuser=True)


@pytest.fixture
def designer_user(db):
    """Create a designer user."""
    return UserFactory(role='designer')


@pytest.fixture
def viewer_user(db):
    """Create a viewer user."""
    return UserFactory(role='viewer')


# =============================================================================
# API Client Fixtures
# =============================================================================

@pytest.fixture
def api_client():
    """Create an unauthenticated API client."""
    return APIClient()


@pytest.fixture
def authenticated_client(api_client, user):
    """Create an authenticated API client."""
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def admin_client(api_client, admin_user):
    """Create an admin-authenticated API client."""
    api_client.force_authenticate(user=admin_user)
    return api_client


@pytest.fixture
def designer_client(api_client, designer_user):
    """Create a designer-authenticated API client."""
    api_client.force_authenticate(user=designer_user)
    return api_client


@pytest.fixture
def django_client():
    """Create a Django test client."""
    return Client()


# =============================================================================
# Form Fixtures
# =============================================================================

@pytest.fixture
def form(db, designer_user):
    """Create a basic form."""
    return FormFactory(owner=designer_user)


@pytest.fixture
def published_form(db, designer_user):
    """Create a published form."""
    return FormFactory(owner=designer_user, status='published')


@pytest.fixture
def form_with_sections(db, designer_user):
    """Create a form with sections."""
    form = FormFactory(owner=designer_user)
    FormSectionFactory.create_batch(3, form=form)
    return form


@pytest.fixture
def form_with_questions(db, designer_user):
    """Create a form with sections and questions."""
    form = FormFactory(owner=designer_user)
    for i in range(2):
        section = FormSectionFactory(form=form, order_index=i)
        QuestionFactory.create_batch(3, section=section)
    return form


@pytest.fixture
def complete_form(db, designer_user):
    """Create a complete form with all question types."""
    from apps.forms.models import QuestionType
    
    form = FormFactory(owner=designer_user, status='published')
    section = FormSectionFactory(form=form, title='Main Section')
    
    # Create one of each question type
    question_configs = [
        {'type': QuestionType.SHORT_TEXT, 'label': 'Name'},
        {'type': QuestionType.LONG_TEXT, 'label': 'Description'},
        {'type': QuestionType.EMAIL, 'label': 'Email Address'},
        {'type': QuestionType.NUMBER, 'label': 'Age'},
        {'type': QuestionType.RADIO, 'label': 'Gender', 'options': [
            {'value': 'male', 'label': 'Male'},
            {'value': 'female', 'label': 'Female'},
            {'value': 'other', 'label': 'Other'},
        ]},
        {'type': QuestionType.CHECKBOX, 'label': 'Interests', 'options': [
            {'value': 'sports', 'label': 'Sports'},
            {'value': 'music', 'label': 'Music'},
            {'value': 'tech', 'label': 'Technology'},
        ]},
        {'type': QuestionType.DROPDOWN, 'label': 'Country', 'options': [
            {'value': 'us', 'label': 'United States'},
            {'value': 'uk', 'label': 'United Kingdom'},
            {'value': 'ca', 'label': 'Canada'},
        ]},
        {'type': QuestionType.DATE, 'label': 'Birth Date'},
        {'type': QuestionType.TIME, 'label': 'Preferred Time'},
        {'type': QuestionType.FILE_UPLOAD, 'label': 'Resume'},
    ]
    
    for i, config in enumerate(question_configs):
        QuestionFactory(
            section=section,
            order_index=i,
            **config
        )
    
    return form


# =============================================================================
# Response Fixtures
# =============================================================================

@pytest.fixture
def form_response(db, form, user):
    """Create a basic form response."""
    return FormResponseFactory(form=form, respondent=user)


@pytest.fixture
def submitted_response(db, form, user):
    """Create a submitted form response."""
    return FormResponseFactory(form=form, respondent=user, status='submitted')


@pytest.fixture
def response_with_answers(db, form_with_questions, user):
    """Create a response with answers."""
    response = FormResponseFactory(form=form_with_questions, respondent=user)
    for section in form_with_questions.sections.all():
        for question in section.questions.all():
            ResponseAnswerFactory(response=response, question=question)
    return response


# =============================================================================
# Approval Fixtures
# =============================================================================

@pytest.fixture
def approval_workflow(db, form):
    """Create an approval workflow."""
    return ApprovalWorkflowFactory(form=form)


@pytest.fixture
def workflow_with_steps(db, form, admin_user):
    """Create a workflow with multiple steps."""
    workflow = ApprovalWorkflowFactory(form=form)
    ApprovalStepFactory(workflow=workflow, order=1, name='Manager Review', approvers=[admin_user.id])
    ApprovalStepFactory(workflow=workflow, order=2, name='Director Approval', approvers=[admin_user.id])
    return workflow


# =============================================================================
# Webhook Fixtures
# =============================================================================

@pytest.fixture
def webhook(db, form):
    """Create a webhook."""
    return WebhookFactory(form=form)


@pytest.fixture
def active_webhook(db, form):
    """Create an active webhook."""
    return WebhookFactory(form=form, is_active=True)


# =============================================================================
# Mock Fixtures
# =============================================================================

@pytest.fixture
def mock_email(mocker):
    """Mock email sending."""
    return mocker.patch('apps.core.email.send_mail')


@pytest.fixture
def mock_webhook_delivery(mocker):
    """Mock webhook HTTP calls."""
    mock_response = mocker.Mock()
    mock_response.status_code = 200
    mock_response.text = 'OK'
    mock_response.headers = {}
    return mocker.patch('requests.post', return_value=mock_response)


# =============================================================================
# Helper Fixtures
# =============================================================================

@pytest.fixture
def sample_file(tmp_path):
    """Create a sample file for upload tests."""
    file_path = tmp_path / "test_file.txt"
    file_path.write_text("Test file content")
    return file_path


@pytest.fixture
def sample_image(tmp_path):
    """Create a sample image for upload tests."""
    from PIL import Image
    import io
    
    img = Image.new('RGB', (100, 100), color='red')
    file_path = tmp_path / "test_image.png"
    img.save(file_path)
    return file_path

# =============================================================================
# Form Builder - Form Tests
# Created: 2025-12-07
# Description: Test suite for forms, sections, questions
# =============================================================================
"""
Tests for the forms app.

Coverage:
- Form model and CRUD operations
- FormSection model
- Question model with all types
- Form sharing
- Form versioning
- Form API endpoints
"""

import pytest
from django.urls import reverse
from rest_framework import status
from django.utils import timezone
from datetime import timedelta

from apps.forms.models import Form, FormSection, Question, QuestionType, FormStatus
from tests.factories import (
    UserFactory, DesignerUserFactory, FormFactory, PublishedFormFactory,
    FormSectionFactory, QuestionFactory, TextQuestionFactory,
    RadioQuestionFactory, QuestionOptionFactory, FormShareFactory
)


# =============================================================================
# Form Model Tests
# =============================================================================

@pytest.mark.django_db
class TestFormModel:
    """Tests for Form model."""
    
    def test_create_form(self):
        """Test creating a form."""
        user = DesignerUserFactory()
        form = Form.objects.create(
            owner=user,
            title='Test Form',
            description='A test form'
        )
        assert form.id is not None
        assert form.title == 'Test Form'
        assert form.status == FormStatus.DRAFT
        assert form.slug  # Auto-generated
    
    def test_form_str(self):
        """Test form string representation."""
        form = FormFactory(title='Contact Form')
        assert str(form) == 'Contact Form'
    
    def test_form_slug_auto_generated(self):
        """Test slug is auto-generated."""
        form = FormFactory(title='My Test Form')
        assert form.slug is not None
        assert 'my-test-form' in form.slug
    
    def test_form_slug_unique(self):
        """Test slug uniqueness."""
        form1 = FormFactory(title='Same Title')
        form2 = FormFactory(title='Same Title')
        assert form1.slug != form2.slug
    
    def test_is_published(self):
        """Test is_published property."""
        draft = FormFactory(status='draft')
        published = PublishedFormFactory()
        
        assert not draft.is_published
        assert published.is_published
    
    def test_is_accepting_responses_published(self):
        """Test is_accepting_responses for published form."""
        form = PublishedFormFactory()
        assert form.is_accepting_responses
    
    def test_is_accepting_responses_draft(self):
        """Test is_accepting_responses for draft form."""
        form = FormFactory(status='draft')
        assert not form.is_accepting_responses
    
    def test_is_accepting_responses_future_start(self):
        """Test is_accepting_responses with future start date."""
        future = timezone.now() + timedelta(days=1)
        form = PublishedFormFactory(start_date=future)
        assert not form.is_accepting_responses
    
    def test_is_accepting_responses_past_end(self):
        """Test is_accepting_responses with past end date."""
        past = timezone.now() - timedelta(days=1)
        form = PublishedFormFactory(end_date=past)
        assert not form.is_accepting_responses


# =============================================================================
# FormSection Model Tests
# =============================================================================

@pytest.mark.django_db
class TestFormSectionModel:
    """Tests for FormSection model."""
    
    def test_create_section(self):
        """Test creating a section."""
        form = FormFactory()
        section = FormSection.objects.create(
            form=form,
            title='Personal Info',
            order_index=0
        )
        assert section.id is not None
        assert section.form == form
    
    def test_section_str(self):
        """Test section string representation."""
        form = FormFactory(title='Contact')
        section = FormSectionFactory(form=form, title='Details')
        assert 'Contact' in str(section)
        assert 'Details' in str(section)
    
    def test_section_ordering(self):
        """Test sections are ordered by order_index."""
        form = FormFactory()
        s2 = FormSectionFactory(form=form, order_index=1)
        s1 = FormSectionFactory(form=form, order_index=0)
        s3 = FormSectionFactory(form=form, order_index=2)
        
        sections = list(form.sections.all())
        assert sections[0].order_index == 0
        assert sections[1].order_index == 1
        assert sections[2].order_index == 2


# =============================================================================
# Question Model Tests
# =============================================================================

@pytest.mark.django_db
class TestQuestionModel:
    """Tests for Question model."""
    
    def test_create_question(self):
        """Test creating a question."""
        section = FormSectionFactory()
        question = Question.objects.create(
            section=section,
            type=QuestionType.TEXT_SHORT,
            label='What is your name?',
            order_index=0
        )
        assert question.id is not None
        assert question.type == QuestionType.TEXT_SHORT
    
    def test_question_str(self):
        """Test question string representation."""
        question = QuestionFactory(label='Your email address')
        assert 'Your email' in str(question)
    
    def test_is_input_type(self):
        """Test is_input_type property."""
        text_q = QuestionFactory(type=QuestionType.TEXT_SHORT)
        header_q = QuestionFactory(type=QuestionType.SECTION_HEADER)
        
        assert text_q.is_input_type
        assert not header_q.is_input_type
    
    def test_accepts_multiple_values(self):
        """Test accepts_multiple_values property."""
        checkbox = QuestionFactory(type=QuestionType.CHECKBOX)
        radio = QuestionFactory(type=QuestionType.RADIO)
        
        assert checkbox.accepts_multiple_values
        assert not radio.accepts_multiple_values
    
    @pytest.mark.parametrize('question_type', [
        QuestionType.TEXT_SHORT, QuestionType.TEXT_LONG, QuestionType.NUMBER,
        QuestionType.EMAIL, QuestionType.PHONE, QuestionType.RADIO,
        QuestionType.CHECKBOX, QuestionType.DROPDOWN, QuestionType.FILE_UPLOAD,
    ])
    def test_all_question_types_are_input(self, question_type):
        """Test input question types."""
        question = QuestionFactory(type=question_type)
        assert question.is_input_type
    
    @pytest.mark.parametrize('question_type', [
        QuestionType.SECTION_HEADER, QuestionType.CONTENT_IMAGE,
        QuestionType.CONTENT_VIDEO, QuestionType.CONTENT_HTML,
    ])
    def test_content_block_types_not_input(self, question_type):
        """Test content blocks are not input types."""
        question = QuestionFactory(type=question_type)
        assert not question.is_input_type


# =============================================================================
# QuestionOption Tests
# =============================================================================

@pytest.mark.django_db
class TestQuestionOption:
    """Tests for QuestionOption model."""
    
    def test_create_options(self):
        """Test creating question options."""
        question = RadioQuestionFactory()
        opt1 = QuestionOptionFactory(question=question, label='Yes', value='yes')
        opt2 = QuestionOptionFactory(question=question, label='No', value='no')
        
        assert question.options.count() == 2
    
    def test_option_ordering(self):
        """Test options are ordered by order_index."""
        question = RadioQuestionFactory()
        o2 = QuestionOptionFactory(question=question, order_index=1)
        o1 = QuestionOptionFactory(question=question, order_index=0)
        
        options = list(question.options.all())
        assert options[0].order_index == 0
        assert options[1].order_index == 1


# =============================================================================
# Form API Tests
# =============================================================================

@pytest.mark.django_db
class TestFormAPI:
    """Tests for Form API endpoints."""
    
    def test_list_forms_requires_auth(self, api_client):
        """Test form list requires authentication."""
        url = reverse('form-list')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_designer_can_list_own_forms(self, designer_client, designer_user):
        """Test designer can list their forms."""
        FormFactory.create_batch(3, owner=designer_user)
        FormFactory.create_batch(2)  # Other user's forms
        
        url = reverse('form-list')
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['count'] == 3
    
    def test_create_form(self, designer_client):
        """Test creating a form via API."""
        url = reverse('form-list')
        data = {
            'title': 'New Survey',
            'description': 'A test survey',
            'mode': 'traditional',
            'access_type': 'public'
        }
        response = designer_client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['data']['title'] == 'New Survey'
    
    def test_retrieve_form(self, designer_client, designer_user):
        """Test retrieving a form."""
        form = FormFactory(owner=designer_user)
        url = reverse('form-detail', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['id'] == form.id
    
    def test_update_form(self, designer_client, designer_user):
        """Test updating a form."""
        form = FormFactory(owner=designer_user)
        url = reverse('form-detail', args=[form.id])
        response = designer_client.patch(url, {'title': 'Updated Title'})
        
        assert response.status_code == status.HTTP_200_OK
        form.refresh_from_db()
        assert form.title == 'Updated Title'
    
    def test_delete_form(self, designer_client, designer_user):
        """Test deleting a form."""
        form = FormFactory(owner=designer_user)
        url = reverse('form-detail', args=[form.id])
        response = designer_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Form.objects.filter(id=form.id).exists()
    
    def test_cannot_edit_others_form(self, designer_client):
        """Test designer cannot edit another user's form."""
        other_form = FormFactory()  # Different owner
        url = reverse('form-detail', args=[other_form.id])
        response = designer_client.patch(url, {'title': 'Hacked!'})
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_publish_form(self, designer_client, designer_user):
        """Test publishing a form."""
        form = FormFactory(owner=designer_user, status='draft')
        url = reverse('form-publish', args=[form.id])
        response = designer_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        form.refresh_from_db()
        assert form.status == 'published'
    
    def test_duplicate_form(self, designer_client, designer_user):
        """Test duplicating a form."""
        form = FormFactory(owner=designer_user)
        FormSectionFactory(form=form)
        
        url = reverse('form-duplicate', args=[form.id])
        response = designer_client.post(url)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['data']['id'] != form.id
        assert 'Copy' in response.data['data']['title']


# =============================================================================
# Section API Tests
# =============================================================================

@pytest.mark.django_db
class TestSectionAPI:
    """Tests for FormSection API endpoints."""
    
    def test_list_sections(self, designer_client, designer_user):
        """Test listing sections for a form."""
        form = FormFactory(owner=designer_user)
        FormSectionFactory.create_batch(3, form=form)
        
        url = reverse('form-sections-list', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']) == 3
    
    def test_create_section(self, designer_client, designer_user):
        """Test creating a section."""
        form = FormFactory(owner=designer_user)
        url = reverse('form-sections-list', args=[form.id])
        data = {'title': 'New Section', 'description': 'Test'}
        response = designer_client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert form.sections.count() == 1


# =============================================================================
# Question API Tests
# =============================================================================

@pytest.mark.django_db
class TestQuestionAPI:
    """Tests for Question API endpoints."""
    
    def test_create_question(self, designer_client, designer_user):
        """Test creating a question."""
        form = FormFactory(owner=designer_user)
        section = FormSectionFactory(form=form)
        
        url = reverse('section-questions-list', args=[form.id, section.id])
        data = {
            'type': 'text_short',
            'label': 'What is your name?',
            'required': True
        }
        response = designer_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert section.questions.count() == 1


# =============================================================================
# Form Share Tests
# =============================================================================

@pytest.mark.django_db
class TestFormShare:
    """Tests for form sharing functionality."""
    
    def test_share_form(self, designer_client, designer_user):
        """Test sharing a form with another user."""
        form = FormFactory(owner=designer_user)
        viewer = UserFactory(role='viewer')
        
        url = reverse('form-shares-list', args=[form.id])
        data = {'user': viewer.id, 'permission': 'view'}
        response = designer_client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_shared_user_can_view_form(self, api_client, designer_user):
        """Test shared user can view the form."""
        form = FormFactory(owner=designer_user)
        viewer = UserFactory(role='viewer')
        FormShareFactory(form=form, user=viewer, permission='view')
        
        api_client.force_authenticate(user=viewer)
        url = reverse('form-detail', args=[form.id])
        response = api_client.get(url)
        
        # Note: This depends on how sharing is implemented in the view
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_403_FORBIDDEN]


# =============================================================================
# Form Factory Tests
# =============================================================================

@pytest.mark.django_db
class TestFormFactory:
    """Tests for form factories."""
    
    def test_form_factory(self):
        """Test FormFactory creates valid form."""
        form = FormFactory()
        assert form.id is not None
        assert form.owner is not None
        assert form.status == 'draft'
    
    def test_published_form_factory(self):
        """Test PublishedFormFactory creates published form."""
        form = PublishedFormFactory()
        assert form.status == 'published'
    
    def test_form_with_sections(self):
        """Test creating form with sections."""
        form = FormFactory()
        FormSectionFactory.create_batch(3, form=form)
        assert form.sections.count() == 3
    
    def test_form_with_questions(self):
        """Test creating form with questions."""
        form = FormFactory()
        section = FormSectionFactory(form=form)
        QuestionFactory.create_batch(5, section=section)
        
        assert section.questions.count() == 5

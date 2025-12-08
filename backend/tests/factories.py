# =============================================================================
# Form Builder - Test Factories
# Created: 2025-12-07
# Description: Factory classes for creating test data
# =============================================================================
"""
Factory Boy factories for generating test data.

Usage:
    from tests.factories import UserFactory, FormFactory
    
    user = UserFactory()
    form = FormFactory(owner=user)
"""

import factory
from factory import fuzzy
from factory.django import DjangoModelFactory
from django.utils import timezone
import uuid


# =============================================================================
# User Factories
# =============================================================================

class UserFactory(DjangoModelFactory):
    """Factory for creating User instances."""
    
    class Meta:
        model = 'users.User'
        django_get_or_create = ('username',)
    
    username = factory.LazyFunction(lambda: f"user_{uuid.uuid4().hex[:8]}")
    email = factory.LazyAttribute(lambda obj: f"{obj.username}@example.com")
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    role = 'responder'
    is_active = True
    is_staff = False
    password = factory.PostGenerationMethodCall('set_password', 'testpass123')
    
    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        """Override create to ensure password is properly set."""
        manager = cls._get_manager(model_class)
        return manager.create_user(*args, **kwargs)


class AdminUserFactory(UserFactory):
    """Factory for creating admin users."""
    
    role = 'admin'
    is_staff = True
    is_superuser = True


class DesignerUserFactory(UserFactory):
    """Factory for creating designer users."""
    
    role = 'designer'


# =============================================================================
# Form Factories
# =============================================================================

class FormFactory(DjangoModelFactory):
    """Factory for creating Form instances."""
    
    class Meta:
        model = 'forms.Form'
    
    owner = factory.SubFactory(UserFactory, role='designer')
    title = factory.Faker('sentence', nb_words=4)
    description = factory.Faker('paragraph')
    mode = 'traditional'
    status = 'draft'
    access_type = 'public'
    theme_config = factory.LazyFunction(lambda: {
        'primaryColor': '#3B82F6',
        'backgroundColor': '#FFFFFF',
        'fontFamily': 'Inter'
    })


class PublishedFormFactory(FormFactory):
    """Factory for creating published forms."""
    
    status = 'published'


class FormSectionFactory(DjangoModelFactory):
    """Factory for creating FormSection instances."""
    
    class Meta:
        model = 'forms.FormSection'
    
    form = factory.SubFactory(FormFactory)
    title = factory.Faker('sentence', nb_words=3)
    description = factory.Faker('sentence')
    order_index = factory.Sequence(lambda n: n)
    mode = 'traditional'
    is_visible = True


class QuestionFactory(DjangoModelFactory):
    """Factory for creating Question instances."""
    
    class Meta:
        model = 'forms.Question'
    
    section = factory.SubFactory(FormSectionFactory)
    type = 'text_short'
    label = factory.Faker('sentence', nb_words=5, variable_nb_words=True)
    description = factory.Faker('sentence')
    order_index = factory.Sequence(lambda n: n)
    required = False
    config = factory.LazyFunction(lambda: {
        'placeholder': 'Enter your answer...',
        'maxLength': 255
    })
    is_visible = True


class TextQuestionFactory(QuestionFactory):
    """Factory for short text questions."""
    type = 'text_short'


class LongTextQuestionFactory(QuestionFactory):
    """Factory for long text questions."""
    type = 'text_long'
    config = factory.LazyFunction(lambda: {
        'placeholder': 'Enter detailed response...',
        'rows': 5
    })


class EmailQuestionFactory(QuestionFactory):
    """Factory for email questions."""
    type = 'email'
    label = 'Email Address'
    required = True


class NumberQuestionFactory(QuestionFactory):
    """Factory for number questions."""
    type = 'number'
    config = factory.LazyFunction(lambda: {
        'min': 0,
        'max': 100,
        'step': 1
    })


class RadioQuestionFactory(QuestionFactory):
    """Factory for radio (single choice) questions."""
    type = 'radio'
    label = factory.Faker('sentence', nb_words=4)


class CheckboxQuestionFactory(QuestionFactory):
    """Factory for checkbox (multiple choice) questions."""
    type = 'checkbox'
    label = factory.Faker('sentence', nb_words=4)


class DropdownQuestionFactory(QuestionFactory):
    """Factory for dropdown questions."""
    type = 'dropdown'


class FileUploadQuestionFactory(QuestionFactory):
    """Factory for file upload questions."""
    type = 'file_upload'
    config = factory.LazyFunction(lambda: {
        'acceptedTypes': ['application/pdf', 'image/*'],
        'maxSize': 10485760  # 10MB
    })


class QuestionOptionFactory(DjangoModelFactory):
    """Factory for creating QuestionOption instances."""
    
    class Meta:
        model = 'forms.QuestionOption'
    
    question = factory.SubFactory(RadioQuestionFactory)
    label = factory.Faker('word')
    value = factory.LazyAttribute(lambda obj: obj.label.lower())
    order_index = factory.Sequence(lambda n: n)


# =============================================================================
# Response Factories
# =============================================================================

class FormResponseFactory(DjangoModelFactory):
    """Factory for creating FormResponse instances."""
    
    class Meta:
        model = 'responses.FormResponse'
    
    form = factory.SubFactory(FormFactory)
    respondent = factory.SubFactory(UserFactory)
    status = 'draft'
    ip_address = factory.Faker('ipv4')
    user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0'
    metadata = factory.LazyFunction(lambda: {
        'device': 'desktop',
        'referrer': 'https://example.com'
    })


class SubmittedResponseFactory(FormResponseFactory):
    """Factory for submitted form responses."""
    
    status = 'submitted'
    submitted_at = factory.LazyFunction(timezone.now)


class ResponseAnswerFactory(DjangoModelFactory):
    """Factory for creating ResponseAnswer instances."""
    
    class Meta:
        model = 'responses.ResponseAnswer'
    
    response = factory.SubFactory(FormResponseFactory)
    question = factory.SubFactory(QuestionFactory)
    value = factory.Faker('sentence')
    values = factory.LazyFunction(list)


# =============================================================================
# Form Share Factory
# =============================================================================

class FormShareFactory(DjangoModelFactory):
    """Factory for creating FormShare instances."""
    
    class Meta:
        model = 'forms.FormShare'
    
    form = factory.SubFactory(FormFactory)
    user = factory.SubFactory(UserFactory)
    permission = 'view'


# =============================================================================
# Form Version Factory
# =============================================================================

class FormVersionFactory(DjangoModelFactory):
    """Factory for creating FormVersion instances."""
    
    class Meta:
        model = 'forms.FormVersion'
    
    form = factory.SubFactory(FormFactory)
    version_number = factory.Sequence(lambda n: n + 1)
    snapshot = factory.LazyFunction(lambda: {'title': 'Test', 'sections': []})
    created_by = factory.LazyAttribute(lambda obj: obj.form.owner)
    description = factory.Faker('sentence')


# =============================================================================
# Approval Factories
# =============================================================================

class ApprovalWorkflowFactory(DjangoModelFactory):
    """Factory for creating ApprovalWorkflow instances."""
    
    class Meta:
        model = 'approvals.ApprovalWorkflow'
    
    form = factory.SubFactory(FormFactory)
    name = factory.Faker('sentence', nb_words=3)
    is_active = True
    require_all_steps = True
    allow_self_approval = False
    notify_on_submit = True
    notify_on_complete = True


class ApprovalStepFactory(DjangoModelFactory):
    """Factory for creating ApprovalStep instances."""
    
    class Meta:
        model = 'approvals.ApprovalStep'
    
    workflow = factory.SubFactory(ApprovalWorkflowFactory)
    order = factory.Sequence(lambda n: n + 1)
    name = factory.Faker('sentence', nb_words=2)
    description = factory.Faker('sentence')
    approver_type = 'user'
    approvers = factory.LazyFunction(list)
    timeout_hours = 0
    can_reject = True
    require_comment = False


class ApprovalRequestFactory(DjangoModelFactory):
    """Factory for creating ApprovalRequest instances."""
    
    class Meta:
        model = 'approvals.ApprovalRequest'
    
    response = factory.SubFactory(SubmittedResponseFactory)
    workflow = factory.SubFactory(ApprovalWorkflowFactory)
    current_step = 1
    status = 'pending'


class StepActionFactory(DjangoModelFactory):
    """Factory for creating StepAction instances."""
    
    class Meta:
        model = 'approvals.StepAction'
    
    approval_request = factory.SubFactory(ApprovalRequestFactory)
    step = factory.SubFactory(ApprovalStepFactory)
    status = 'pending'


# =============================================================================
# Webhook Factories
# =============================================================================

class WebhookFactory(DjangoModelFactory):
    """Factory for creating Webhook instances."""
    
    class Meta:
        model = 'webhooks.Webhook'
    
    form = factory.SubFactory(FormFactory)
    name = factory.Faker('sentence', nb_words=2)
    url = factory.Faker('url')
    secret = factory.LazyFunction(lambda: uuid.uuid4().hex)
    events = factory.LazyFunction(lambda: ['submission'])
    is_active = True
    max_retries = 5


class WebhookDeliveryFactory(DjangoModelFactory):
    """Factory for creating WebhookDelivery instances."""
    
    class Meta:
        model = 'webhooks.WebhookDelivery'
    
    webhook = factory.SubFactory(WebhookFactory)
    event = 'submission'
    status = 'pending'
    payload = factory.LazyFunction(lambda: {'test': 'data'})
    attempt_count = 0


# =============================================================================
# DataSource Factories
# =============================================================================

class DataSourceFactory(DjangoModelFactory):
    """Factory for creating DataSource instances."""
    
    class Meta:
        model = 'datasources.DataSource'
    
    name = factory.Faker('sentence', nb_words=2)
    source_type = 'static'
    config = factory.LazyFunction(lambda: {
        'options': [
            {'value': 'opt1', 'label': 'Option 1'},
            {'value': 'opt2', 'label': 'Option 2'},
        ]
    })
    is_active = True
    created_by = factory.SubFactory(UserFactory, role='admin')


# =============================================================================
# Logic Rule Factories
# =============================================================================

class LogicRuleFactory(DjangoModelFactory):
    """Factory for creating LogicRule instances."""
    
    class Meta:
        model = 'logic.LogicRule'
    
    form = factory.SubFactory(FormFactory)
    name = factory.Faker('sentence', nb_words=3)
    rule_type = 'show'
    is_active = True
    conditions = factory.LazyFunction(lambda: {
        'all': [
            {'question_id': 1, 'operator': 'equals', 'value': 'yes'}
        ]
    })
    actions = factory.LazyFunction(lambda: [
        {'type': 'show', 'target_type': 'question', 'target_id': 2}
    ])

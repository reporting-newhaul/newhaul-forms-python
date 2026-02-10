# =============================================================================
# Form Builder - Form Models
# Created: 2025-12-07
# Updated: 2026-02-10
# Description: Models for forms, sections, questions, options, shares, versions
# Changes: 
# - Added response_view_config JSONField for customisable response list columns per form (2026-02-10)
# - CRITICAL: Changed Form.owner on_delete from CASCADE to SET_NULL to preserve forms when user is deleted (2026-01-12)
# - Added confirmation_config JSONField for submission confirmations (2025-12-29)
# - Added settings JSONField for form-level settings like default email config (2025-12-29)
# - Added notification_config JSONField for email notification settings (2025-12-29)
#   * Supports multiple notifications per form with conditional logic
#   * Configurable send-to options: static email, form field, routing rules
# - Made QuestionOption.label field optional (blank=True) for image_choice
# - Changed QuestionOption.image_url from URLField to CharField to accept relative paths
# - Made QuestionOption.image_url nullable (null=True) for non-image_choice questions
# - Added INPUT_TABLE question type for Excel-like table input fields
# - Added DATE and TIME question types with native HTML5 picker support
# =============================================================================
"""
Form models for the Form Builder application.

Models:
- Form: Main form entity with mode, status, access control
- FormSection: Sections within a form (supports hybrid mode)
- Question: Individual questions with type and configuration
- QuestionOption: Static options for choice-type questions
- FormShare: Form sharing permissions between users
- FormVersion: Version history for undo/redo functionality
"""

import uuid
from django.db import models
from django.conf import settings

from apps.core.models import TimeStampedModel, OrderedModel


class FormMode(models.TextChoices):
    """Form presentation mode choices."""
    TRADITIONAL = 'traditional', 'Traditional'
    CONVERSATIONAL = 'conversational', 'Conversational'
    HYBRID = 'hybrid', 'Hybrid'


class FormStatus(models.TextChoices):
    """Form publication status choices."""
    DRAFT = 'draft', 'Draft'
    PUBLISHED = 'published', 'Published'
    ARCHIVED = 'archived', 'Archived'


class FormAccessType(models.TextChoices):
    """Form access control choices."""
    PUBLIC = 'public', 'Public'
    INTERNAL = 'internal', 'Internal (Authenticated)'
    RESTRICTED = 'restricted', 'Restricted (Specific Users)'


class QuestionType(models.TextChoices):
    """Supported question types as defined in PRD."""
    # Input Types
    TEXT_SHORT = 'text_short', 'Short Text'
    TEXT_LONG = 'text_long', 'Long Text'
    NUMBER = 'number', 'Number'
    EMAIL = 'email', 'Email'
    PHONE = 'phone', 'Phone'
    DATE = 'date', 'Date'
    TIME = 'time', 'Time'
    
    # Selection Types
    RADIO = 'radio', 'Radio (Single Choice)'
    CHECKBOX = 'checkbox', 'Checkbox (Multiple Choice)'
    DROPDOWN = 'dropdown', 'Dropdown'
    DROPDOWN_DYNAMIC = 'dropdown_dynamic', 'Dynamic Dropdown'
    DROPDOWN_CASCADE = 'dropdown_cascade', 'Cascading Dropdown'
    IMAGE_CHOICE = 'image_choice', 'Image Choice'
    
    # Special Types
    SLIDER = 'slider', 'Slider'
    SIGNATURE = 'signature', 'Signature'
    GEOLOCATION = 'geolocation', 'Geolocation'
    FILE_UPLOAD = 'file_upload', 'File Upload'
    MATRIX = 'matrix', 'Matrix/Rating Grid'
    INPUT_TABLE = 'input_table', 'Input Table'
    
    # Content Blocks (non-input)
    SECTION_HEADER = 'section_header', 'Section Header'
    CONTENT_IMAGE = 'content_image', 'Image Block'
    CONTENT_VIDEO = 'content_video', 'Video Block'
    CONTENT_HTML = 'content_html', 'HTML Block'


class Form(TimeStampedModel):
    """
    Main form entity.
    
    Stores form metadata, mode, status, access control, and theme configuration.
    Supports traditional, conversational, and hybrid presentation modes.
    
    Attributes:
        owner: User who created the form
        title: Form title
        description: Optional form description
        mode: Presentation mode (traditional/conversational/hybrid)
        status: Publication status (draft/published/archived)
        access_type: Access control (public/internal/restricted)
        start_date: When form becomes available
        end_date: When form closes
        submission_limit: Max total submissions allowed
        theme_config: JSON theme configuration
        slug: URL-friendly identifier
    """
    
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='forms',
        help_text='User who owns this form (null if user deleted)'
    )
    title = models.CharField(
        max_length=255,
        help_text='Form title'
    )
    description = models.TextField(
        blank=True,
        help_text='Form description or instructions'
    )
    slug = models.SlugField(
        max_length=100,
        unique=True,
        blank=True,
        help_text='URL-friendly identifier'
    )
    mode = models.CharField(
        max_length=20,
        choices=FormMode.choices,
        default=FormMode.TRADITIONAL,
        help_text='Form presentation mode'
    )
    status = models.CharField(
        max_length=20,
        choices=FormStatus.choices,
        default=FormStatus.DRAFT,
        db_index=True,
        help_text='Publication status'
    )
    access_type = models.CharField(
        max_length=20,
        choices=FormAccessType.choices,
        default=FormAccessType.PUBLIC,
        help_text='Access control type'
    )
    start_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When form becomes available'
    )
    end_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When form closes'
    )
    submission_limit = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='Maximum total submissions allowed'
    )
    theme_config = models.JSONField(
        default=dict,
        blank=True,
        help_text='Theme configuration (colors, fonts, backgrounds)'
    )
    welcome_screen = models.JSONField(
        default=dict,
        blank=True,
        help_text='Welcome screen configuration for conversational mode'
    )
    thank_you_screen = models.JSONField(
        default=dict,
        blank=True,
        help_text='Thank you screen configuration'
    )
    track_question_timing = models.BooleanField(
        default=False,
        help_text='Track time spent on each question (only works in conversational/hybrid mode)'
    )
    notification_config = models.JSONField(
        default=list,
        blank=True,
        help_text='Email notification configurations (multiple notifications with conditional logic)'
    )
    confirmation_config = models.JSONField(
        default=list,
        blank=True,
        help_text='Form submission confirmation configurations (message, page redirect, or URL redirect)'
    )
    settings = models.JSONField(
        default=dict,
        blank=True,
        help_text='Form settings including default email configuration'
    )
    response_view_config = models.JSONField(
        default=dict,
        blank=True,
        help_text='Column configuration for the response list view (form-specific, shared across users)'
    )
    
    class Meta:
        db_table = 'forms'
        verbose_name = 'Form'
        verbose_name_plural = 'Forms'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['owner', 'status']),
            models.Index(fields=['status', 'access_type']),
        ]
    
    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        """Generate slug if not provided."""
        if not self.slug:
            self.slug = self._generate_unique_slug()
        super().save(*args, **kwargs)
    
    def _generate_unique_slug(self):
        """
        Generate a unique slug for the form.
        
        @return: Unique slug string.
        """
        from django.utils.text import slugify
        base_slug = slugify(self.title)[:80] or 'form'
        unique_id = uuid.uuid4().hex[:8]
        return f"{base_slug}-{unique_id}"
    
    @property
    def is_published(self):
        """Check if form is published."""
        return self.status == FormStatus.PUBLISHED
    
    @property
    def is_accepting_responses(self):
        """
        Check if form is currently accepting responses.
        
        @return: True if form can receive submissions.
        """
        from django.utils import timezone
        
        if self.status != FormStatus.PUBLISHED:
            return False
        
        now = timezone.now()
        if self.start_date and now < self.start_date:
            return False
        if self.end_date and now > self.end_date:
            return False
        
        return True


class FormSection(TimeStampedModel, OrderedModel):
    """
    Section within a form.
    
    Sections organize questions and can have their own mode in hybrid forms.
    
    Attributes:
        form: Parent form
        title: Section title
        description: Optional section description
        mode: Section-specific mode (for hybrid forms)
        is_visible: Whether section is visible by default
    """
    
    form = models.ForeignKey(
        Form,
        on_delete=models.CASCADE,
        related_name='sections',
        help_text='Parent form'
    )
    title = models.CharField(
        max_length=255,
        help_text='Section title'
    )
    description = models.TextField(
        blank=True,
        help_text='Section description or instructions'
    )
    mode = models.CharField(
        max_length=20,
        choices=[
            ('traditional', 'Traditional'),
            ('conversational', 'Conversational'),
        ],
        default='traditional',
        help_text='Section presentation mode (for hybrid forms)'
    )
    is_visible = models.BooleanField(
        default=True,
        help_text='Whether section is visible by default'
    )
    
    class Meta:
        db_table = 'form_sections'
        verbose_name = 'Form Section'
        verbose_name_plural = 'Form Sections'
        ordering = ['form', 'order_index']
        unique_together = [['form', 'order_index']]
    
    def __str__(self):
        return f"{self.form.title} - {self.title}"


class Question(TimeStampedModel, OrderedModel):
    """
    Individual question within a section.
    
    Supports all 18 question types defined in the PRD.
    Configuration is stored in a flexible JSON field.
    
    Attributes:
        section: Parent section
        type: Question type (text_short, radio, file_upload, etc.)
        label: Question text/label
        description: Help text or additional instructions
        required: Whether answer is required
        config: JSON configuration (placeholder, validation rules, etc.)
        datasource: Optional link to dynamic data source
        is_visible: Whether question is visible by default
    """
    
    section = models.ForeignKey(
        FormSection,
        on_delete=models.CASCADE,
        related_name='questions',
        help_text='Parent section'
    )
    type = models.CharField(
        max_length=50,
        choices=QuestionType.choices,
        help_text='Question type'
    )
    label = models.TextField(
        help_text='Question text/label'
    )
    description = models.TextField(
        blank=True,
        help_text='Help text or additional instructions'
    )
    required = models.BooleanField(
        default=False,
        help_text='Whether answer is required'
    )
    config = models.JSONField(
        default=dict,
        blank=True,
        help_text='Question configuration (placeholder, validation, etc.)'
    )
    datasource_id = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='ID of dynamic data source (for dropdown_dynamic/cascade)'
    )
    is_visible = models.BooleanField(
        default=True,
        help_text='Whether question is visible by default'
    )
    
    class Meta:
        db_table = 'questions'
        verbose_name = 'Question'
        verbose_name_plural = 'Questions'
        ordering = ['section', 'order_index']
    
    def __str__(self):
        return f"{self.section.form.title} - {self.label[:50]}"
    
    @property
    def is_input_type(self):
        """Check if this is an input question (not a content block)."""
        content_types = [
            QuestionType.SECTION_HEADER,
            QuestionType.CONTENT_IMAGE,
            QuestionType.CONTENT_VIDEO,
            QuestionType.CONTENT_HTML,
        ]
        return self.type not in content_types
    
    @property
    def accepts_multiple_values(self):
        """Check if question accepts multiple values."""
        return self.type in [QuestionType.CHECKBOX]


class QuestionOption(OrderedModel):
    """
    Static option for choice-type questions.
    
    Used for radio, checkbox, dropdown, and image_choice questions.
    
    Attributes:
        question: Parent question
        label: Display label
        value: Stored value
        image_url: Optional image URL (for image_choice)
    """
    
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='options',
        help_text='Parent question'
    )
    label = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Display label (optional for image_choice)'
    )
    value = models.CharField(
        max_length=255,
        help_text='Stored value'
    )
    image_url = models.CharField(
        max_length=500,
        blank=True,
        null=True,
        default='',
        help_text='Image URL or path (for image_choice questions) - accepts full URLs or relative paths'
    )
    
    class Meta:
        db_table = 'question_options'
        verbose_name = 'Question Option'
        verbose_name_plural = 'Question Options'
        ordering = ['question', 'order_index']
    
    def __str__(self):
        return f"{self.question.label[:30]} - {self.label}"


class FormShare(TimeStampedModel):
    """
    Form sharing permission.
    
    Allows form owners to share forms with other users.
    
    Attributes:
        form: Shared form
        user: User who has access
        permission: Access level (view/edit)
    """
    
    class Permission(models.TextChoices):
        VIEW = 'view', 'View Only'
        EDIT = 'edit', 'Can Edit'
        RESPOND = 'respond', 'Can Respond'
    
    form = models.ForeignKey(
        Form,
        on_delete=models.CASCADE,
        related_name='shares',
        help_text='Shared form'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='shared_forms',
        help_text='User who has access'
    )
    permission = models.CharField(
        max_length=10,
        choices=Permission.choices,
        default=Permission.VIEW,
        help_text='Access level'
    )
    
    class Meta:
        db_table = 'form_shares'
        verbose_name = 'Form Share'
        verbose_name_plural = 'Form Shares'
        unique_together = [['form', 'user']]
    
    def __str__(self):
        return f"{self.form.title} shared with {self.user.username}"


class FormVersion(TimeStampedModel):
    """
    Form version for undo/redo functionality.
    
    Stores complete form state as JSON for version history.
    
    Attributes:
        form: Parent form
        version_number: Sequential version number
        snapshot: Complete form state as JSON
        created_by: User who created this version
        description: Optional description of changes
    """
    
    form = models.ForeignKey(
        Form,
        on_delete=models.CASCADE,
        related_name='versions',
        help_text='Parent form'
    )
    version_number = models.PositiveIntegerField(
        help_text='Sequential version number'
    )
    snapshot = models.JSONField(
        help_text='Complete form state as JSON'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='form_versions',
        help_text='User who created this version'
    )
    description = models.CharField(
        max_length=255,
        blank=True,
        help_text='Description of changes'
    )
    
    class Meta:
        db_table = 'form_versions'
        verbose_name = 'Form Version'
        verbose_name_plural = 'Form Versions'
        ordering = ['form', '-version_number']
        unique_together = [['form', 'version_number']]
    
    def __str__(self):
        return f"{self.form.title} v{self.version_number}"

# =============================================================================
# Form Builder - Response Models
# Created: 2025-12-07
# Description: Models for form responses, answers, and file uploads
# =============================================================================
"""
Response collection models.

Provides models for:
- FormResponse: Individual form submissions
- ResponseAnswer: Answers to individual questions
- FileUpload: Uploaded files associated with responses
"""

import uuid
import secrets
from django.db import models
from django.conf import settings

from apps.core.models import TimeStampedModel


class ResponseStatus(models.TextChoices):
    """Response status choices."""
    DRAFT = 'draft', 'Draft'
    SUBMITTED = 'submitted', 'Submitted'
    PARTIAL = 'partial', 'Partial'


class FormResponse(TimeStampedModel):
    """
    Individual form submission/response.
    
    Tracks a single submission to a form, including metadata about
    the respondent, submission time, and completion status.
    
    Attributes:
        form: The form being responded to
        respondent: The user who submitted (optional for anonymous)
        status: Draft, partial, or submitted
        resume_token: Unique token to resume incomplete submissions
        submitted_at: When the response was finalized
        ip_address: Respondent's IP address
        user_agent: Respondent's browser/device info
        metadata: Additional tracking data (device, referrer, etc.)
    """
    
    form = models.ForeignKey(
        'forms.Form',
        on_delete=models.CASCADE,
        related_name='responses',
        help_text='Form being responded to'
    )
    respondent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='form_responses',
        help_text='User who submitted (null for anonymous)'
    )
    status = models.CharField(
        max_length=20,
        choices=ResponseStatus.choices,
        default=ResponseStatus.DRAFT,
        help_text='Response status'
    )
    resume_token = models.CharField(
        max_length=64,
        unique=True,
        blank=True,
        default='',
        help_text='Token to resume incomplete submission'
    )
    submitted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When the response was submitted'
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text='Respondent IP address'
    )
    user_agent = models.TextField(
        blank=True,
        help_text='Respondent browser/device info'
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text='Additional metadata (device, referrer, duration, etc.)'
    )
    
    class Meta:
        db_table = 'form_responses'
        verbose_name = 'Form Response'
        verbose_name_plural = 'Form Responses'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['form', 'status']),
            models.Index(fields=['respondent']),
            models.Index(fields=['resume_token']),
            models.Index(fields=['submitted_at']),
        ]
    
    def __str__(self):
        return f"Response to {self.form.title} ({self.status})"
    
    def save(self, *args, **kwargs):
        """Generate resume token if not set."""
        if not self.resume_token or self.resume_token == '':
            # Generate unique token (secrets imported at module level)
            self.resume_token = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)
    
    @property
    def is_complete(self):
        """Check if response is fully submitted."""
        return self.status == ResponseStatus.SUBMITTED
    
    @property
    def completion_time(self):
        """Calculate time from start to submission."""
        if self.submitted_at and self.created_at:
            return (self.submitted_at - self.created_at).total_seconds()
        return None


class ResponseAnswer(TimeStampedModel):
    """
    Answer to an individual question.
    
    Stores the value(s) submitted for each question in a response.
    Supports multiple value types through flexible JSON storage.
    
    Attributes:
        response: Parent form response
        question: The question being answered
        value: Answer value (text, number, date, etc.)
        values: Multiple values (for checkbox, ranking, etc.)
        file_upload: Associated file upload (if applicable)
    """
    
    response = models.ForeignKey(
        FormResponse,
        on_delete=models.CASCADE,
        related_name='answers',
        help_text='Parent form response'
    )
    question = models.ForeignKey(
        'forms.Question',
        on_delete=models.CASCADE,
        related_name='answers',
        help_text='Question being answered'
    )
    value = models.TextField(
        blank=True,
        help_text='Single answer value (text, number, date, etc.)'
    )
    values = models.JSONField(
        default=list,
        blank=True,
        help_text='Multiple values (for checkbox, ranking, matrix, etc.)'
    )
    
    class Meta:
        db_table = 'response_answers'
        verbose_name = 'Response Answer'
        verbose_name_plural = 'Response Answers'
        unique_together = [['response', 'question']]
    
    def __str__(self):
        return f"Answer to '{self.question.label[:30]}'"
    
    @property
    def display_value(self):
        """Get display-friendly value."""
        if self.values:
            return ', '.join(str(v) for v in self.values)
        return self.value or ''


class FileUpload(TimeStampedModel):
    """
    Uploaded file associated with a response.
    
    Stores metadata about files uploaded during form submission.
    Files are stored locally in the uploads directory.
    
    Attributes:
        response: Associated form response
        question: Question the file was uploaded for
        original_filename: Original name of the uploaded file
        stored_filename: Name used for storage (UUID-based)
        file_path: Path to the file in storage
        file_size: Size in bytes
        mime_type: File MIME type
        checksum: MD5 hash for integrity verification
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    response = models.ForeignKey(
        FormResponse,
        on_delete=models.CASCADE,
        related_name='files',
        null=True,
        blank=True,
        help_text='Associated form response'
    )
    question = models.ForeignKey(
        'forms.Question',
        on_delete=models.CASCADE,
        related_name='uploads',
        null=True,
        blank=True,
        help_text='Question the file was uploaded for'
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploads',
        help_text='User who uploaded the file'
    )
    original_filename = models.CharField(
        max_length=255,
        help_text='Original filename'
    )
    stored_filename = models.CharField(
        max_length=255,
        help_text='Filename used in storage'
    )
    file_path = models.CharField(
        max_length=512,
        help_text='Full path to file in storage'
    )
    file_size = models.PositiveIntegerField(
        help_text='File size in bytes'
    )
    mime_type = models.CharField(
        max_length=100,
        help_text='File MIME type'
    )
    checksum = models.CharField(
        max_length=64,
        blank=True,
        help_text='MD5 checksum for integrity'
    )
    
    class Meta:
        db_table = 'file_uploads'
        verbose_name = 'File Upload'
        verbose_name_plural = 'File Uploads'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.original_filename
    
    @property
    def file_url(self):
        """Get URL to access the file."""
        return f"{settings.MEDIA_URL}{self.file_path}"
    
    @property
    def is_image(self):
        """Check if file is an image."""
        return self.mime_type.startswith('image/')
    
    @property
    def extension(self):
        """Get file extension."""
        if '.' in self.original_filename:
            return self.original_filename.rsplit('.', 1)[1].lower()
        return ''

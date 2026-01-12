# =============================================================================
# Form Builder - Response Models
# Created: 2025-12-07
# Updated: 2025-12-29
# Changes:
# - Added NotificationLog model to track email notification sends (2025-12-29)
# - Added question_order field to ResponseAnswer to preserve display order
# - Answers now ordered by question_order for consistent display even after question deletion
# Description: Models for form responses, answers, file uploads, and notification logs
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
        """
        Get time from form open to submission in seconds.
        
        Uses accurate client-side timing from metadata if available,
        otherwise falls back to server-side estimate (created_at to submitted_at).
        """
        # Prefer accurate client-side duration from metadata
        if self.metadata and 'duration_seconds' in self.metadata:
            return self.metadata['duration_seconds']
        
        # Fallback to server-side estimate
        if self.submitted_at and self.created_at:
            return (self.submitted_at - self.created_at).total_seconds()
        return None


class ResponseAnswer(TimeStampedModel):
    """
    Answer to an individual question.
    
    Stores the value(s) submitted for each question in a response.
    Supports multiple value types through flexible JSON storage.
    
    When a question is deleted from a form, the answer persists with
    question_label and question_type preserved for historical context.
    
    Attributes:
        response: Parent form response
        question: The question being answered (nullable if question deleted)
        question_label: Stored label for when question is deleted
        question_type: Stored type for when question is deleted
        value: Answer value (text, number, date, etc.)
        values: Multiple values (for checkbox, ranking, etc.)
    """
    
    response = models.ForeignKey(
        FormResponse,
        on_delete=models.CASCADE,
        related_name='answers',
        help_text='Parent form response'
    )
    question = models.ForeignKey(
        'forms.Question',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='answers',
        help_text='Question being answered (null if question was deleted)'
    )
    # Store question info so answers persist even if question is deleted
    question_label = models.CharField(
        max_length=500,
        blank=True,
        default='',
        help_text='Question label (preserved when question is deleted)'
    )
    question_type = models.CharField(
        max_length=50,
        blank=True,
        default='',
        help_text='Question type (preserved when question is deleted)'
    )
    question_order = models.IntegerField(
        default=0,
        help_text='Question order at time of submission (for display ordering)'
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
    display_label = models.TextField(
        blank=True,
        default='',
        help_text='Display label for the value at time of submission (for dropdown_dynamic, stores the label when value is an ID)'
    )
    
    class Meta:
        db_table = 'response_answers'
        verbose_name = 'Response Answer'
        verbose_name_plural = 'Response Answers'
        ordering = ['question_order', 'id']
    
    def __str__(self):
        label = self.question.label[:30] if self.question else (self.question_label[:30] or 'Deleted Question')
        return f"Answer to '{label}'"
    
    def save(self, *args, **kwargs):
        """Store question label, type, and order for persistence."""
        if self.question:
            if not self.question_label:
                self.question_label = self.question.label
                self.question_type = self.question.type
            if self.question_order == 0:
                # Calculate order: section order * 1000 + question order
                # This ensures questions are ordered by section first, then by position within section
                section_order = self.question.section.order_index if self.question.section else 0
                self.question_order = (section_order * 1000) + self.question.order_index
        super().save(*args, **kwargs)
    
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
        on_delete=models.SET_NULL,
        related_name='uploads',
        null=True,
        blank=True,
        help_text='Question the file was uploaded for (null if question was deleted)'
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


class NotificationStatus(models.TextChoices):
    """Notification delivery status choices."""
    PENDING = 'pending', 'Pending'
    SENT = 'sent', 'Sent'
    FAILED = 'failed', 'Failed'
    SKIPPED = 'skipped', 'Skipped'


class NotificationLog(TimeStampedModel):
    """
    Log of notification emails sent for form responses.
    
    Tracks every notification attempt including successful sends,
    failures, and skipped notifications (due to conditional logic, etc.)
    
    Attributes:
        form: The form this notification belongs to
        response: The form response that triggered the notification
        notification_name: Name of the notification configuration
        notification_event: Event type (submission, save_draft, etc.)
        status: Delivery status (sent, failed, skipped)
        recipients: JSON list of email addresses
        subject: Email subject line sent
        from_email: Sender email address
        reply_to: Reply-to address
        error_message: Error details if failed
        skip_reason: Reason for skipping (conditional logic, no recipients, etc.)
        sent_at: Timestamp when email was successfully sent
        retry_count: Number of retry attempts
        metadata: Additional info (headers, merge tag values, etc.)
    """
    
    form = models.ForeignKey(
        'forms.Form',
        on_delete=models.CASCADE,
        related_name='notification_logs',
        help_text='Form this notification belongs to'
    )
    response = models.ForeignKey(
        FormResponse,
        on_delete=models.CASCADE,
        related_name='notification_logs',
        help_text='Response that triggered this notification'
    )
    notification_name = models.CharField(
        max_length=255,
        help_text='Name of the notification configuration'
    )
    notification_event = models.CharField(
        max_length=50,
        default='submission',
        help_text='Event type that triggered notification'
    )
    status = models.CharField(
        max_length=20,
        choices=NotificationStatus.choices,
        default=NotificationStatus.PENDING,
        help_text='Delivery status'
    )
    recipients = models.JSONField(
        default=list,
        blank=True,
        help_text='List of recipient email addresses'
    )
    subject = models.CharField(
        max_length=500,
        blank=True,
        help_text='Email subject line'
    )
    from_email = models.CharField(
        max_length=255,
        blank=True,
        help_text='Sender email address'
    )
    reply_to = models.CharField(
        max_length=255,
        blank=True,
        help_text='Reply-to address'
    )
    error_message = models.TextField(
        blank=True,
        help_text='Error details if notification failed'
    )
    skip_reason = models.CharField(
        max_length=255,
        blank=True,
        help_text='Reason notification was skipped'
    )
    sent_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Timestamp when email was sent'
    )
    retry_count = models.PositiveSmallIntegerField(
        default=0,
        help_text='Number of retry attempts'
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text='Additional notification metadata'
    )
    
    class Meta:
        db_table = 'notification_logs'
        verbose_name = 'Notification Log'
        verbose_name_plural = 'Notification Logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['form', 'status']),
            models.Index(fields=['response', 'status']),
            models.Index(fields=['status', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.notification_name} - {self.status} ({self.form_id})"
    
    @property
    def is_successful(self):
        """Check if notification was successfully sent."""
        return self.status == NotificationStatus.SENT
    
    @property
    def recipient_count(self):
        """Get number of recipients."""
        return len(self.recipients) if self.recipients else 0

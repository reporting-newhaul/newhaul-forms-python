# =============================================================================
# Form Builder - Webhook Models
# Updated: 2026-01-15
# Changes:
# - Added conditional execution (execution_conditions, condition_logic) (2026-01-15)
# - Added attempt_count property and can_retry for test compatibility (2025-12-08)
# =============================================================================
"""
Webhook models for form submission notifications.

Supports:
- Multiple webhooks per form
- Configurable events (submission, update, delete)
- Automatic retry with exponential backoff
- Full delivery logging
"""

import json
import time
import hmac
import hashlib
import logging
import requests
from typing import Optional, Dict, Any
from django.db import models
from django.conf import settings
from django.utils import timezone

from apps.core.models import TimeStampedModel

logger = logging.getLogger(__name__)


class WebhookEvent(models.TextChoices):
    """Webhook trigger events."""
    SUBMISSION = 'submission', 'Form Submission'
    UPDATE = 'update', 'Response Update'
    DELETE = 'delete', 'Response Delete'


class DeliveryStatus(models.TextChoices):
    """Webhook delivery status."""
    PENDING = 'pending', 'Pending'
    SUCCESS = 'success', 'Success'
    FAILED = 'failed', 'Failed'
    RETRYING = 'retrying', 'Retrying'


class Webhook(TimeStampedModel):
    """
    Webhook configuration for a form.
    
    Attributes:
        form: The form this webhook belongs to
        url: Target URL for webhook delivery
        secret: Optional secret for HMAC signature
        events: List of events to trigger on
        is_active: Whether webhook is enabled
        headers: Custom headers to include
        max_retries: Maximum retry attempts (default 5)
        
    Conditional Execution:
        execution_conditions: JSON array of conditions (e.g., [{"form_field": "plan", "operator": "equals", "value": "premium"}])
        condition_logic: "AND" or "OR" - how to combine multiple conditions
    """
    
    form = models.ForeignKey(
        'forms.Form',
        on_delete=models.CASCADE,
        related_name='webhooks',
        help_text='Form this webhook belongs to'
    )
    name = models.CharField(
        max_length=255,
        blank=True,
        help_text='Name/description of this webhook'
    )
    url = models.URLField(
        max_length=500,
        help_text='Target URL for webhook delivery'
    )
    secret = models.CharField(
        max_length=255,
        blank=True,
        help_text='Secret for HMAC-SHA256 signature (optional)'
    )
    events = models.JSONField(
        default=list,
        help_text='List of events to trigger on'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this webhook is enabled'
    )
    headers = models.JSONField(
        default=dict,
        blank=True,
        help_text='Custom headers to include in requests'
    )
    max_retries = models.PositiveIntegerField(
        default=5,
        help_text='Maximum retry attempts'
    )
    
    # Conditional execution (similar to database actions)
    execution_conditions = models.JSONField(
        default=list,
        blank=True,
        help_text='Conditions that must be met to trigger this webhook'
    )
    condition_logic = models.CharField(
        max_length=10,
        choices=[('AND', 'AND'), ('OR', 'OR')],
        default='AND',
        help_text='Logic operator for multiple conditions'
    )
    
    class Meta:
        db_table = 'webhooks'
        ordering = ['form', 'name']
        indexes = [
            models.Index(fields=['form', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.form.title} -> {self.url}"
    
    def generate_signature(self, payload: str) -> str:
        """
        Generate HMAC-SHA256 signature for payload.
        
        Args:
            payload: JSON string payload
            
        Returns:
            Hex-encoded signature
        """
        if not self.secret:
            return ''
        
        return hmac.new(
            self.secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
    
    def should_trigger(self, event: str) -> bool:
        """Check if webhook should trigger for given event."""
        if not self.is_active:
            return False
        
        if not self.events:
            return event == WebhookEvent.SUBMISSION
        
        return event in self.events


class WebhookDelivery(TimeStampedModel):
    """
    Log of webhook delivery attempts.
    
    Attributes:
        webhook: The webhook configuration
        event: Event that triggered delivery
        payload: Request payload sent
        status: Delivery status
        response_status: HTTP response status code
        response_body: Response body (truncated)
        attempt: Current attempt number
        next_retry: Scheduled time for next retry
        error_message: Error message if failed
    """
    
    webhook = models.ForeignKey(
        Webhook,
        on_delete=models.CASCADE,
        related_name='deliveries',
        help_text='Webhook configuration'
    )
    event = models.CharField(
        max_length=20,
        choices=WebhookEvent.choices,
        help_text='Event that triggered this delivery'
    )
    payload = models.JSONField(
        help_text='Request payload'
    )
    status = models.CharField(
        max_length=20,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.PENDING,
        help_text='Delivery status'
    )
    response_status = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='HTTP response status code'
    )
    response_body = models.TextField(
        blank=True,
        help_text='Response body (truncated to 1000 chars)'
    )
    attempt = models.PositiveIntegerField(
        default=0,
        help_text='Current attempt number'
    )
    next_retry = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Scheduled time for next retry'
    )
    error_message = models.TextField(
        blank=True,
        help_text='Error message if failed'
    )
    duration_ms = models.PositiveIntegerField(
        default=0,
        help_text='Request duration in milliseconds'
    )
    
    class Meta:
        db_table = 'webhook_deliveries'
        ordering = ['-created_at']
        verbose_name_plural = 'Webhook Deliveries'
        indexes = [
            models.Index(fields=['webhook', 'status']),
            models.Index(fields=['status', 'next_retry']),
        ]
    
    def __str__(self):
        return f"Delivery #{self.id} - {self.event} - {self.status}"
    
    @property
    def attempt_count(self):
        """Alias for attempt field (for backward compatibility)."""
        return self.attempt
    
    @attempt_count.setter
    def attempt_count(self, value):
        """Setter for attempt_count property."""
        self.attempt = value
    
    @property
    def can_retry(self) -> bool:
        """Check if delivery can be retried."""
        return (
            self.status in [DeliveryStatus.FAILED, DeliveryStatus.RETRYING] and
            self.attempt < self.webhook.max_retries
        )
    
    def deliver(self) -> bool:
        """
        Attempt to deliver the webhook.
        
        Returns:
            True if delivery was successful
        """
        self.attempt += 1
        start_time = time.time()
        
        try:
            payload_str = json.dumps(self.payload)
            
            headers = {
                'Content-Type': 'application/json',
                'User-Agent': 'FormBuilder-Webhook/1.0',
                'X-Webhook-Event': self.event,
                'X-Webhook-Delivery': str(self.id),
                **self.webhook.headers
            }
            
            # Add signature if secret is configured
            if self.webhook.secret:
                signature = self.webhook.generate_signature(payload_str)
                headers['X-Webhook-Signature'] = f'sha256={signature}'
            
            response = requests.post(
                self.webhook.url,
                data=payload_str,
                headers=headers,
                timeout=30
            )
            
            self.duration_ms = int((time.time() - start_time) * 1000)
            self.response_status = response.status_code
            self.response_body = response.text[:1000]
            
            if 200 <= response.status_code < 300:
                self.status = DeliveryStatus.SUCCESS
                self.next_retry = None
                self.error_message = ''
                logger.info(f"Webhook delivered successfully: {self.webhook.url}")
                self.save()
                return True
            else:
                raise requests.exceptions.HTTPError(f"HTTP {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            self.duration_ms = int((time.time() - start_time) * 1000)
            self.error_message = str(e)
            logger.warning(f"Webhook delivery failed (attempt {self.attempt}): {e}")
            
            # Schedule retry with exponential backoff
            if self.attempt < self.webhook.max_retries:
                self.status = DeliveryStatus.RETRYING
                backoff = min(2 ** self.attempt * 60, 3600)  # Max 1 hour
                self.next_retry = timezone.now() + timezone.timedelta(seconds=backoff)
            else:
                self.status = DeliveryStatus.FAILED
                self.next_retry = None
                logger.error(f"Webhook delivery failed permanently: {self.webhook.url}")
            
            self.save()
            return False
        
        except Exception as e:
            self.duration_ms = int((time.time() - start_time) * 1000)
            self.error_message = str(e)
            self.status = DeliveryStatus.FAILED
            logger.error(f"Webhook delivery error: {e}")
            self.save()
            return False


def trigger_webhooks(form, event: str, data: Dict[str, Any]) -> None:
    """
    Trigger all active webhooks for a form.
    
    Evaluates conditional execution rules before triggering.
    
    Args:
        form: Form instance or form ID
        event: Event type (submission, update, delete)
        data: Payload data to send (includes form field data for condition evaluation)
    """
    from apps.forms.models import Form
    from apps.database_actions.conditions import evaluate_conditions, ConditionError
    
    # Accept both form instance and form ID
    if isinstance(form, int):
        form = Form.objects.get(id=form)
    
    webhooks = Webhook.objects.filter(form=form, is_active=True)
    
    for webhook in webhooks:
        # Check event match
        if not webhook.should_trigger(event):
            continue
        
        # Check execution conditions
        if webhook.execution_conditions:
            try:
                # Evaluate conditions using form data
                form_data = data.get('answers', {}) if isinstance(data.get('answers'), dict) else {}
                
                # If answers is a list (old format), convert to dict
                if isinstance(data.get('answers'), list):
                    form_data = {}
                    for answer in data.get('answers', []):
                        if 'field_name' in answer and 'value' in answer:
                            form_data[answer['field_name']] = answer['value']
                
                conditions_result = evaluate_conditions(
                    webhook.execution_conditions,
                    form_data,
                    webhook.condition_logic
                )
                
                if not conditions_result['result']:
                    logger.info(f"Webhook {webhook.id} skipped: conditions not met")
                    continue
                    
            except ConditionError as e:
                logger.error(f"Webhook {webhook.id} condition evaluation error: {e}")
                continue
        
        # Conditions met (or no conditions) - trigger webhook
        payload = {
            'event': event,
            'timestamp': timezone.now().isoformat(),
            'form': {
                'id': form.id,
                'title': form.title,
                'slug': form.slug
            },
            'data': data
        }
        
        delivery = WebhookDelivery.objects.create(
            webhook=webhook,
            event=event,
            payload=payload
        )
        
        # Deliver immediately (could be async in production)
        delivery.deliver()


def retry_failed_webhooks() -> int:
    """
    Retry all pending webhook deliveries.
    
    Should be called by a periodic task (cron/celery).
    
    Returns:
        Number of webhooks retried
    """
    now = timezone.now()
    pending = WebhookDelivery.objects.filter(
        status=DeliveryStatus.RETRYING,
        next_retry__lte=now
    ).select_related('webhook')
    
    count = 0
    for delivery in pending:
        delivery.deliver()
        count += 1
    
    return count

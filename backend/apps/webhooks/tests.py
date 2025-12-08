# =============================================================================
# Form Builder - Webhook Tests
# Created: 2025-12-07
# Description: Test suite for webhooks and delivery
# =============================================================================
"""
Tests for the webhooks app.

Coverage:
- Webhook model
- WebhookDelivery model
- Webhook triggering
- Retry logic
- HMAC signature generation
"""

import pytest
import json
import hmac
import hashlib
from django.urls import reverse
from rest_framework import status
from unittest.mock import Mock, patch

from apps.webhooks.models import (
    Webhook, WebhookDelivery, WebhookEvent, DeliveryStatus,
    trigger_webhooks, retry_failed_webhooks
)
from tests.factories import (
    UserFactory, DesignerUserFactory, FormFactory, WebhookFactory,
    WebhookDeliveryFactory, SubmittedResponseFactory
)


# =============================================================================
# Webhook Model Tests
# =============================================================================

@pytest.mark.django_db
class TestWebhookModel:
    """Tests for Webhook model."""
    
    def test_create_webhook(self):
        """Test creating a webhook."""
        form = FormFactory()
        webhook = Webhook.objects.create(
            form=form,
            name='Slack Notification',
            url='https://hooks.slack.com/services/xxx',
            events=['submission'],
            is_active=True
        )
        
        assert webhook.id is not None
        assert webhook.form == form
        assert 'submission' in webhook.events
    
    def test_webhook_str(self):
        """Test webhook string representation."""
        form = FormFactory(title='Contact Form')
        webhook = WebhookFactory(form=form, name='Notifier')
        assert 'Contact Form' in str(webhook) or 'Notifier' in str(webhook)
    
    def test_generate_signature(self):
        """Test HMAC signature generation."""
        webhook = WebhookFactory(secret='my-secret-key')
        payload = json.dumps({'test': 'data'})
        
        signature = webhook.generate_signature(payload)
        
        # Verify signature is correct hexdigest (without sha256= prefix)
        expected = hmac.new(
            b'my-secret-key',
            payload.encode(),
            hashlib.sha256
        ).hexdigest()
        
        assert signature == expected
        assert len(signature) == 64  # SHA256 hexdigest is always 64 chars
    
    def test_generate_signature_no_secret(self):
        """Test signature generation without secret."""
        webhook = WebhookFactory(secret='')
        payload = json.dumps({'test': 'data'})
        
        signature = webhook.generate_signature(payload)
        
        assert signature == ''
    
    def test_multiple_events(self):
        """Test webhook with multiple events."""
        webhook = WebhookFactory(
            events=['submission', 'update', 'delete']
        )
        
        assert len(webhook.events) == 3
        assert 'submission' in webhook.events
        assert 'update' in webhook.events


# =============================================================================
# WebhookDelivery Model Tests
# =============================================================================

@pytest.mark.django_db
class TestWebhookDeliveryModel:
    """Tests for WebhookDelivery model."""
    
    def test_create_delivery(self):
        """Test creating a delivery record."""
        webhook = WebhookFactory()
        delivery = WebhookDelivery.objects.create(
            webhook=webhook,
            event='submission',
            payload={'data': 'test'},
            status=DeliveryStatus.PENDING
        )
        
        assert delivery.id is not None
        assert delivery.attempt_count == 0
    
    def test_delivery_str(self):
        """Test delivery string representation."""
        delivery = WebhookDeliveryFactory()
        string = str(delivery)
        assert str(delivery.id) in string or delivery.event in string
    
    def test_can_retry(self):
        """Test can_retry property."""
        webhook = WebhookFactory(max_retries=3)
        delivery = WebhookDeliveryFactory(
            webhook=webhook,
            status='failed',
            attempt=1
        )
        
        assert delivery.can_retry
        
        delivery.attempt = 5
        assert not delivery.can_retry
    
    def test_can_retry_success_status(self):
        """Test can_retry is False for success."""
        delivery = WebhookDeliveryFactory(status='success')
        assert not delivery.can_retry


# =============================================================================
# Webhook Triggering Tests
# =============================================================================

@pytest.mark.django_db
class TestWebhookTriggering:
    """Tests for webhook triggering functionality."""
    
    @patch('apps.webhooks.models.requests.post')
    def test_trigger_webhooks(self, mock_post):
        """Test triggering webhooks for an event."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = 'OK'
        mock_response.headers = {}
        mock_post.return_value = mock_response
        
        form = FormFactory()
        WebhookFactory(form=form, events=['submission'], is_active=True)
        
        response = SubmittedResponseFactory(form=form)
        
        trigger_webhooks(form.id, 'submission', {'response_id': response.id})
        
        # Verify webhook was called
        mock_post.assert_called_once()
    
    @patch('apps.webhooks.models.requests.post')
    def test_trigger_inactive_webhook(self, mock_post):
        """Test inactive webhooks are not triggered."""
        form = FormFactory()
        WebhookFactory(form=form, events=['submission'], is_active=False)
        
        trigger_webhooks(form.id, 'submission', {'test': 'data'})
        
        mock_post.assert_not_called()
    
    @patch('apps.webhooks.models.requests.post')
    def test_trigger_wrong_event(self, mock_post):
        """Test webhooks not triggered for wrong event."""
        form = FormFactory()
        WebhookFactory(form=form, events=['submission'], is_active=True)
        
        trigger_webhooks(form.id, 'delete', {'test': 'data'})
        
        mock_post.assert_not_called()
    
    @patch('apps.webhooks.models.requests.post')
    def test_delivery_logged_on_success(self, mock_post):
        """Test delivery is logged on success."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = 'OK'
        mock_response.headers = {'X-Request-Id': '12345'}
        mock_post.return_value = mock_response
        
        form = FormFactory()
        webhook = WebhookFactory(form=form, events=['submission'], is_active=True)
        
        trigger_webhooks(form.id, 'submission', {'test': 'data'})
        
        delivery = WebhookDelivery.objects.filter(webhook=webhook).first()
        assert delivery is not None
        assert delivery.status == DeliveryStatus.SUCCESS
        assert delivery.response_status == 200
    
    @patch('apps.webhooks.models.requests.post')
    def test_delivery_logged_on_failure(self, mock_post):
        """Test delivery is logged on failure."""
        mock_post.side_effect = Exception('Connection error')
        
        form = FormFactory()
        webhook = WebhookFactory(form=form, events=['submission'], is_active=True)
        
        trigger_webhooks(form.id, 'submission', {'test': 'data'})
        
        delivery = WebhookDelivery.objects.filter(webhook=webhook).first()
        assert delivery is not None
        assert delivery.status in [DeliveryStatus.FAILED, DeliveryStatus.RETRYING]


# =============================================================================
# Retry Logic Tests
# =============================================================================

@pytest.mark.django_db
class TestWebhookRetry:
    """Tests for webhook retry logic."""
    
    @patch('apps.webhooks.models.requests.post')
    def test_retry_failed_delivery(self, mock_post):
        """Test retrying a failed delivery."""
        from django.utils import timezone
        
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = 'OK'
        mock_response.headers = {}
        mock_post.return_value = mock_response
        
        webhook = WebhookFactory(max_retries=3)
        delivery = WebhookDeliveryFactory(
            webhook=webhook,
            status='retrying',
            attempt=1,
            next_retry=timezone.now() - timezone.timedelta(minutes=1)  # Past retry time
        )
        
        retry_failed_webhooks()
        
        delivery.refresh_from_db()
        assert delivery.status == DeliveryStatus.SUCCESS
    
    def test_max_retries_exceeded(self):
        """Test delivery fails after max retries."""
        webhook = WebhookFactory(max_retries=3)
        delivery = WebhookDeliveryFactory(
            webhook=webhook,
            status='retrying',
            attempt=5
        )
        
        assert not delivery.can_retry


# =============================================================================
# Webhook API Tests
# =============================================================================

@pytest.mark.django_db
class TestWebhookAPI:
    """Tests for Webhook API endpoints."""
    
    def test_list_webhooks(self, designer_client, designer_user):
        """Test listing webhooks for a form."""
        form = FormFactory(owner=designer_user)
        WebhookFactory.create_batch(3, form=form)
        
        url = reverse('form-webhooks-list', args=[form.id])
        response = designer_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']) == 3
    
    def test_create_webhook(self, designer_client, designer_user):
        """Test creating a webhook."""
        form = FormFactory(owner=designer_user)
        
        url = reverse('form-webhooks-list', args=[form.id])
        data = {
            'name': 'New Webhook',
            'url': 'https://example.com/webhook',
            'events': ['submission'],
            'is_active': True
        }
        response = designer_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Webhook.objects.filter(form=form).count() == 1
    
    def test_update_webhook(self, designer_client, designer_user):
        """Test updating a webhook."""
        form = FormFactory(owner=designer_user)
        webhook = WebhookFactory(form=form)
        
        url = reverse('form-webhooks-detail', args=[form.id, webhook.id])
        response = designer_client.patch(url, {'name': 'Updated Name'})
        
        assert response.status_code == status.HTTP_200_OK
        webhook.refresh_from_db()
        assert webhook.name == 'Updated Name'
    
    def test_delete_webhook(self, designer_client, designer_user):
        """Test deleting a webhook."""
        form = FormFactory(owner=designer_user)
        webhook = WebhookFactory(form=form)
        
        url = reverse('form-webhooks-detail', args=[form.id, webhook.id])
        response = designer_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Webhook.objects.filter(id=webhook.id).exists()
    
    def test_test_webhook(self, designer_client, designer_user):
        """Test webhook test endpoint."""
        form = FormFactory(owner=designer_user)
        webhook = WebhookFactory(form=form)
        
        with patch('apps.webhooks.models.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.text = 'OK'
            mock_post.return_value = mock_response
            
            url = reverse('form-webhooks-test', args=[form.id, webhook.id])
            response = designer_client.post(url)
            
            assert response.status_code == status.HTTP_200_OK


# =============================================================================
# Webhook Factory Tests
# =============================================================================

@pytest.mark.django_db
class TestWebhookFactories:
    """Tests for webhook factories."""
    
    def test_webhook_factory(self):
        """Test WebhookFactory creates valid webhook."""
        webhook = WebhookFactory()
        assert webhook.id is not None
        assert webhook.form is not None
        assert webhook.url
        assert webhook.secret
    
    def test_delivery_factory(self):
        """Test WebhookDeliveryFactory."""
        delivery = WebhookDeliveryFactory()
        assert delivery.id is not None
        assert delivery.webhook is not None
        assert delivery.status == 'pending'

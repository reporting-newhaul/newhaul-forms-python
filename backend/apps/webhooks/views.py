# =============================================================================
# Form Builder - Webhook Views
# Updated: 2025-12-07
# Description: API views for webhook management
# =============================================================================
"""
Webhook API views.

Endpoints:
- GET    /api/forms/{form_id}/webhooks/           - List webhooks
- POST   /api/forms/{form_id}/webhooks/           - Create webhook
- GET    /api/forms/{form_id}/webhooks/{id}/      - Get webhook details
- PUT    /api/forms/{form_id}/webhooks/{id}/      - Update webhook
- DELETE /api/forms/{form_id}/webhooks/{id}/      - Delete webhook
- POST   /api/forms/{form_id}/webhooks/{id}/test/ - Test webhook
- GET    /api/forms/{form_id}/webhooks/{id}/logs/ - Get delivery logs
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone

from apps.core.mixins import SuccessResponseMixin
from apps.core.permissions import IsDesigner
from apps.forms.models import Form
from .models import Webhook, WebhookDelivery, WebhookEvent, DeliveryStatus
from .serializers import (
    WebhookSerializer,
    WebhookCreateSerializer,
    WebhookDeliverySerializer,
    WebhookTestSerializer
)


class WebhookViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for Webhook management.
    
    Nested under forms: /api/forms/{form_id}/webhooks/
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    
    def get_queryset(self):
        """Return webhooks for the specified form."""
        form_pk = self.kwargs.get('form_pk')
        if form_pk:
            return Webhook.objects.filter(form_id=form_pk)
        return Webhook.objects.none()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action in ['create', 'update', 'partial_update']:
            return WebhookCreateSerializer
        if self.action == 'test':
            return WebhookTestSerializer
        return WebhookSerializer
    
    def list(self, request, form_pk=None):
        """List all webhooks for a form."""
        queryset = self.get_queryset()
        serializer = WebhookSerializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request, form_pk=None):
        """Create a new webhook."""
        form = get_object_or_404(Form, pk=form_pk)
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        webhook = serializer.save(form=form)
        
        return self.created_response(
            data=WebhookSerializer(webhook).data,
            message='Webhook created successfully.'
        )
    
    def retrieve(self, request, pk=None, form_pk=None):
        """Get webhook details."""
        webhook = self.get_object()
        serializer = WebhookSerializer(webhook)
        return self.success_response(data=serializer.data)
    
    def update(self, request, pk=None, form_pk=None, partial=False):
        """Update a webhook."""
        webhook = self.get_object()
        serializer = self.get_serializer(webhook, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=WebhookSerializer(webhook).data,
            message='Webhook updated successfully.'
        )
    
    def destroy(self, request, pk=None, form_pk=None):
        """Delete a webhook."""
        webhook = self.get_object()
        webhook.delete()
        return self.no_content_response()
    
    @action(detail=True, methods=['post'])
    def test(self, request, pk=None, form_pk=None):
        """
        Test webhook delivery with sample payload.
        """
        webhook = self.get_object()
        serializer = WebhookTestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Create test payload
        form = webhook.form
        test_payload = serializer.validated_data.get('payload') or {
            'test': True,
            'message': 'This is a test webhook delivery'
        }
        
        payload = {
            'event': 'test',
            'timestamp': timezone.now().isoformat(),
            'form': {
                'id': form.id,
                'title': form.title,
                'slug': form.slug
            },
            'data': test_payload
        }
        
        # Create and deliver
        delivery = WebhookDelivery.objects.create(
            webhook=webhook,
            event='test',
            payload=payload
        )
        
        success = delivery.deliver()
        
        return self.success_response(
            data={
                'success': success,
                'delivery_id': delivery.id,
                'status': delivery.status,
                'response_status': delivery.response_status,
                'response_body': delivery.response_body[:500] if delivery.response_body else None,
                'error_message': delivery.error_message,
                'duration_ms': delivery.duration_ms
            },
            message='Test delivery completed.' if success else 'Test delivery failed.'
        )
    
    @action(detail=True, methods=['get'])
    def logs(self, request, pk=None, form_pk=None):
        """Get delivery logs for this webhook."""
        webhook = self.get_object()
        deliveries = webhook.deliveries.all()[:100]
        serializer = WebhookDeliverySerializer(deliveries, many=True)
        
        return self.success_response(data=serializer.data)
    
    @action(detail=True, methods=['post'])
    def retry(self, request, pk=None, form_pk=None):
        """Retry failed deliveries for this webhook."""
        webhook = self.get_object()
        
        failed = webhook.deliveries.filter(
            status__in=[DeliveryStatus.FAILED, DeliveryStatus.RETRYING]
        )
        
        retried = 0
        for delivery in failed[:10]:  # Limit to 10 at a time
            delivery.status = DeliveryStatus.PENDING
            delivery.attempt = 0
            delivery.save()
            delivery.deliver()
            retried += 1
        
        return self.success_response(
            data={'retried': retried},
            message=f'Retried {retried} deliveries.'
        )

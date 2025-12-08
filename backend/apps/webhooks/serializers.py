# =============================================================================
# Form Builder - Webhook Serializers
# Updated: 2025-12-07
# Description: Serializers for webhook configuration and delivery logs
# =============================================================================
"""
Webhook serializers for API endpoints.
"""

from rest_framework import serializers
from .models import Webhook, WebhookDelivery, WebhookEvent


class WebhookSerializer(serializers.ModelSerializer):
    """Full serializer for webhook configuration."""
    
    event_choices = serializers.SerializerMethodField()
    delivery_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Webhook
        fields = [
            'id', 'name', 'url', 'secret', 'events', 'is_active',
            'headers', 'max_retries', 'event_choices', 'delivery_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
        extra_kwargs = {
            'secret': {'write_only': True}
        }
    
    def get_event_choices(self, obj):
        return [{'value': e.value, 'label': e.label} for e in WebhookEvent]
    
    def get_delivery_count(self, obj):
        return obj.deliveries.count()


class WebhookCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating webhooks."""
    
    class Meta:
        model = Webhook
        fields = ['name', 'url', 'secret', 'events', 'is_active', 'headers', 'max_retries']
    
    def validate_events(self, value):
        valid_events = [e.value for e in WebhookEvent]
        for event in value:
            if event not in valid_events:
                raise serializers.ValidationError(f"Invalid event: {event}")
        return value


class WebhookDeliverySerializer(serializers.ModelSerializer):
    """Serializer for webhook delivery logs."""
    
    webhook_name = serializers.CharField(source='webhook.name', read_only=True)
    webhook_url = serializers.CharField(source='webhook.url', read_only=True)
    
    class Meta:
        model = WebhookDelivery
        fields = [
            'id', 'webhook', 'webhook_name', 'webhook_url', 'event',
            'status', 'response_status', 'response_body', 'attempt',
            'next_retry', 'error_message', 'duration_ms', 'created_at'
        ]


class WebhookTestSerializer(serializers.Serializer):
    """Serializer for testing webhook delivery."""
    
    payload = serializers.JSONField(required=False, default=dict)

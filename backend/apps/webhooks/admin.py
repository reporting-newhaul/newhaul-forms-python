# =============================================================================
# Form Builder - Webhook Admin
# Updated: 2025-12-07
# Description: Django admin configuration for webhooks
# =============================================================================
"""
Webhook admin configuration.
"""

from django.contrib import admin
from .models import Webhook, WebhookDelivery


@admin.register(Webhook)
class WebhookAdmin(admin.ModelAdmin):
    """Admin for Webhook model."""
    
    list_display = ['form', 'name', 'url', 'is_active', 'max_retries', 'created_at']
    list_filter = ['is_active', 'events']
    search_fields = ['name', 'url', 'form__title']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        (None, {
            'fields': ('form', 'name', 'url', 'is_active')
        }),
        ('Configuration', {
            'fields': ('events', 'secret', 'headers', 'max_retries'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(WebhookDelivery)
class WebhookDeliveryAdmin(admin.ModelAdmin):
    """Admin for WebhookDelivery model."""
    
    list_display = ['webhook', 'event', 'status', 'response_status', 'attempt', 'duration_ms', 'created_at']
    list_filter = ['status', 'event']
    readonly_fields = [
        'webhook', 'event', 'payload', 'status', 'response_status',
        'response_body', 'attempt', 'next_retry', 'error_message',
        'duration_ms', 'created_at'
    ]
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False

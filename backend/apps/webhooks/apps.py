# =============================================================================
# Form Builder - Webhooks App Configuration
# Created: 2025-12-07
# =============================================================================
"""Webhooks app configuration."""

from django.apps import AppConfig


class WebhooksConfig(AppConfig):
    """Configuration for the webhooks application."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.webhooks'
    verbose_name = 'Webhooks'

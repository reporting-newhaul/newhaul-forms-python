# =============================================================================
# Form Builder - Analytics App Configuration
# Created: 2025-12-07
# =============================================================================
"""Analytics app configuration."""

from django.apps import AppConfig


class AnalyticsConfig(AppConfig):
    """Configuration for the analytics application."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.analytics'
    verbose_name = 'Analytics'

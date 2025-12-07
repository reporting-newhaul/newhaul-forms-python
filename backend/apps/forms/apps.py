# =============================================================================
# Form Builder - Forms App Configuration
# Created: 2025-12-07
# =============================================================================
"""Forms app configuration."""

from django.apps import AppConfig


class FormsConfig(AppConfig):
    """Configuration for the forms application."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.forms'
    verbose_name = 'Forms'

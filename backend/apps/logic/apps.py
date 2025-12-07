# =============================================================================
# Form Builder - Logic App Configuration
# Created: 2025-12-07
# =============================================================================
"""Logic app configuration."""

from django.apps import AppConfig


class LogicConfig(AppConfig):
    """Configuration for the logic application."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.logic'
    verbose_name = 'Logic Rules'

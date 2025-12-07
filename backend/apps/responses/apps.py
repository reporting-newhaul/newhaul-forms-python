# =============================================================================
# Form Builder - Responses App Configuration
# Created: 2025-12-07
# =============================================================================
"""Responses app configuration."""

from django.apps import AppConfig


class ResponsesConfig(AppConfig):
    """Configuration for the responses application."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.responses'
    verbose_name = 'Responses'

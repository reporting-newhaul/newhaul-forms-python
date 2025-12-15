# =============================================================================
# Form Builder - Settings App Configuration
# Created: 2025-12-08
# Description: Django app configuration for settings
# =============================================================================
"""Settings app configuration."""

from django.apps import AppConfig


class SettingsConfig(AppConfig):
    """Configuration for the settings app."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.settings'
    verbose_name = 'System Settings'
    
    def ready(self):
        """
        Initialize settings on app startup.
        
        Creates default settings if they don't exist.
        """
        pass

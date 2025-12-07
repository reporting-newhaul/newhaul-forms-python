# =============================================================================
# Form Builder - Users App Configuration
# Created: 2025-12-07
# =============================================================================
"""Users app configuration."""

from django.apps import AppConfig


class UsersConfig(AppConfig):
    """Configuration for the users application."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.users'
    verbose_name = 'Users'

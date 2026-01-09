# =============================================================================
# Form Builder - Database Actions App Configuration
# Created: 2026-01-07
# Description: App configuration for database actions (write operations)
# =============================================================================

from django.apps import AppConfig


class DatabaseActionsConfig(AppConfig):
    """Configuration for the database_actions app."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.database_actions'
    verbose_name = 'Database Actions'


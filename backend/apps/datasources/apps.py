# =============================================================================
# Form Builder - DataSources App Configuration
# Created: 2025-12-07
# =============================================================================
"""DataSources app configuration."""

from django.apps import AppConfig


class DatasourcesConfig(AppConfig):
    """Configuration for the datasources application."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.datasources'
    verbose_name = 'Data Sources'

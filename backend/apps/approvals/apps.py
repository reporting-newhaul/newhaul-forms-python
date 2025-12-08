# =============================================================================
# Form Builder - Approvals App Configuration
# Updated: 2025-12-07
# Description: Django app config for approval workflows
# =============================================================================

from django.apps import AppConfig


class ApprovalsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.approvals'
    verbose_name = 'Approval Workflows'

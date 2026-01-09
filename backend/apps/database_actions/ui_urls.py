# =============================================================================
# Form Builder - Database Actions UI URLs
# Created: 2026-01-07
# Description: UI URL patterns for database actions
# =============================================================================
"""
UI URL patterns for database actions admin interface.
"""

from django.urls import path
from .ui_views import DatabaseActionsListView

app_name = 'database_actions_ui'

urlpatterns = [
    path('data-management/database-actions/', DatabaseActionsListView.as_view(), name='database-actions-list'),
]


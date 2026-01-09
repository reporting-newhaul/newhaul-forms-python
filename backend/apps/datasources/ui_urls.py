# =============================================================================
# Form Builder - DataSource UI URLs
# Created: 2025-12-23
# Description: URL patterns for admin datasource management pages
# =============================================================================
"""
UI URL patterns for datasource administration.

Routes:
    /admin/connections/   - Database Connections management
    /admin/datasources/   - DataSources management
"""

from django.urls import path
from .template_views import DatabaseConnectionsListView, DataSourcesListView

urlpatterns = [
    path('data/connections/', DatabaseConnectionsListView.as_view(), name='admin-db-connections'),
    path('data/datasources/', DataSourcesListView.as_view(), name='admin-datasources'),
]


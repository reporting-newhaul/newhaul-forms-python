# =============================================================================
# Form Builder - DataSource URLs
# Updated: 2025-12-07
# Description: URL configuration for data source API
# =============================================================================
"""
DataSource URL patterns.

Routes:
    /api/datasources/           - DataSource CRUD
    /api/datasources/{id}/test/ - Test connection
    /api/datasources/{id}/options/ - Fetch options
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DataSourceViewSet

router = DefaultRouter()
router.register(r'datasources', DataSourceViewSet, basename='datasource')

urlpatterns = [
    path('', include(router.urls)),
]

# =============================================================================
# Form Builder - DataSource URLs
# Created: 2025-12-07
# Updated: 2025-12-24
# Changes:
# - Added public endpoint for datasource options (no auth required)
# - Added admin routes for DatabaseConnection and DataSource management
# - Separated admin routes from designer routes
# Description: URL configuration for data source API
# =============================================================================
"""
DataSource URL patterns.

Admin Routes (admin role only):
    /api/admin/connections/           - DatabaseConnection CRUD
    /api/admin/connections/{id}/test/ - Test connection
    /api/admin/connections/{id}/tables/ - List tables
    /api/admin/connections/{id}/columns/ - List columns
    /api/admin/datasources/           - DataSource CRUD (admin)
    /api/admin/datasources/{id}/test/ - Test datasource
    /api/admin/datasources/{id}/preview/ - Preview data

Designer Routes (designer role):
    /api/datasources/available/       - List available datasources
    /api/datasources/{id}/preview/    - Preview datasource data
    /api/datasources/{id}/options/    - Fetch options

Public Routes (no auth required):
    /api/public/datasources/{id}/options/ - Fetch options for public forms

Legacy/Utility Routes:
    /api/datasources/                 - Original datasource CRUD (kept for compatibility)
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import DataSourceViewSet
from .admin_views import DatabaseConnectionViewSet, AdminDataSourceViewSet
from .public_views import PublicDataSourceOptionsView

# Admin router - for admin-only endpoints
admin_router = DefaultRouter()
admin_router.register(r'connections', DatabaseConnectionViewSet, basename='admin-connection')
admin_router.register(r'datasources', AdminDataSourceViewSet, basename='admin-datasource')

# Legacy router - original endpoints
legacy_router = DefaultRouter()
legacy_router.register(r'datasources', DataSourceViewSet, basename='datasource')

urlpatterns = [
    # Public routes (no auth) - for public form dropdown options
    path('public/datasources/<int:pk>/options/', PublicDataSourceOptionsView.as_view(), name='public-datasource-options'),
    
    # Admin routes (under /api/admin/)
    path('admin/', include(admin_router.urls)),
    
    # Legacy/designer routes (under /api/)
    path('', include(legacy_router.urls)),
]

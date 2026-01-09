# =============================================================================
# Form Builder - Database Action URLs
# Created: 2026-01-07
# Description: URL configuration for database actions
# =============================================================================
"""
URL configuration for database actions.

Admin API (global actions):
    /api/database-actions/

Form Builder API (assignments):
    /api/forms/{form_id}/database-actions/
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers as nested_routers

from .views import DatabaseActionViewSet, FormDatabaseActionViewSet

# Admin API router
admin_router = DefaultRouter()
admin_router.register(
    r'database-actions',
    DatabaseActionViewSet,
    basename='database-action'
)

# Form Builder API router (nested under forms)
# This will be registered in the forms app

app_name = 'database_actions'

urlpatterns = [
    # Admin API (directly at /api/database-actions/)
    path('', include(admin_router.urls)),
]


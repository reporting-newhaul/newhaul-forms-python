# =============================================================================
# Form Builder - DataSource Template Views
# Created: 2025-12-23
# Description: Template-based views for admin datasource management UI
# =============================================================================
"""
Template views for the datasource admin interface.

Provides HTML pages for:
- Database Connections management (admin only)
- DataSources management (admin only)
"""

from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.core.permissions import IsAdmin


class AdminRequiredMixin(LoginRequiredMixin):
    """
    Mixin that requires user to be an admin.
    
    Redirects to login if not authenticated,
    returns 403 if authenticated but not admin.
    """
    
    def dispatch(self, request, *args, **kwargs):
        """
        Check if user is admin before processing request.
        
        @param request: HTTP request.
        @return: Response or redirect.
        """
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if request.user.role != 'admin':
            from django.http import HttpResponseForbidden
            return HttpResponseForbidden("Admin access required")
        
        return super().dispatch(request, *args, **kwargs)


class DatabaseConnectionsListView(AdminRequiredMixin, TemplateView):
    """
    Admin page for managing database connections.
    
    Renders the list view with CRUD functionality.
    Data is loaded via Alpine.js from the API.
    """
    
    template_name = 'datasources/admin/connections_list.html'


class DataSourcesListView(AdminRequiredMixin, TemplateView):
    """
    Admin page for managing datasources.
    
    Renders the list view with CRUD functionality.
    Data is loaded via Alpine.js from the API.
    """
    
    template_name = 'datasources/admin/datasources_list.html'


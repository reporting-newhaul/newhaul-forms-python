# =============================================================================
# Form Builder - Database Actions UI Views
# Created: 2026-01-07
# Description: UI views for database actions admin interface
# =============================================================================
"""
UI views for database actions management.

Admin-only interface for creating and managing database actions.
"""

from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin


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


class DatabaseActionsListView(AdminRequiredMixin, TemplateView):
    """
    Admin page for managing database actions.
    
    Renders the list view with CRUD functionality.
    Data is loaded via Alpine.js from the API.
    """
    
    template_name = 'database_actions/database_actions_list.html'


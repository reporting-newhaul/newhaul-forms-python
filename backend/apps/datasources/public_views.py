# =============================================================================
# Form Builder - DataSource Public Views
# Created: 2025-12-24
# Description: Public API views for datasource options (no auth required)
#
# These endpoints are used by public forms to fetch dropdown options.
# Access control (is_public/allowed_users) is for DESIGNERS only.
# Anyone filling out a published form should see the dropdown options.
# =============================================================================
"""
Public DataSource API views.

These endpoints allow public/anonymous access to datasource options
for use in published forms. The datasource access control only restricts
which designers can USE a datasource in their forms, not who can see
the options when filling out a form.

Endpoints:
- GET /api/public/datasources/{id}/options/ - Fetch options (no auth)
"""

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from apps.core.mixins import SuccessResponseMixin
from .models import DataSource
from .engine import DataSourceEngine


class PublicDataSourceOptionsView(SuccessResponseMixin, APIView):
    """
    Public endpoint to fetch datasource options.
    
    This is used by public forms with dynamic dropdowns.
    No authentication required - if a form uses a datasource,
    anyone who can view the form should see the options.
    
    Only active datasources can be queried.
    """
    
    permission_classes = [AllowAny]
    
    def get(self, request, pk):
        """
        Fetch options from a datasource.
        
        Args:
            pk: Datasource ID
            
        Query params:
            parent_value: Value for cascading filter (optional)
            
        Returns:
            List of {value, label} options
        """
        try:
            # Only allow active datasources
            datasource = DataSource.objects.get(pk=pk, is_active=True)
        except DataSource.DoesNotExist:
            return self.error_response(
                message='Datasource not found or inactive',
                status_code=status.HTTP_404_NOT_FOUND
            )
        
        parent_value = request.query_params.get('parent_value', '')
        
        engine = DataSourceEngine(datasource)
        
        try:
            options = engine.fetch_options(
                parent_value=parent_value if parent_value else None
            )
            return self.success_response(data=options)
            
        except Exception as e:
            return self.error_response(
                message=f'Failed to fetch options: {str(e)}',
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


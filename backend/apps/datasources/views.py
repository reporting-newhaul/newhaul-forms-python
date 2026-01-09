# =============================================================================
# Form Builder - DataSource Views
# Created: 2025-12-07
# Updated: 2025-12-23
# Changes:
# - Updated to use access control (is_public/allowed_users) instead of owner
# - Added available action for designers
# - Updated serializers for new model structure
# Description: API views for designer data source access
# =============================================================================
"""
DataSource API views for designers.

These endpoints allow designers to browse and use datasources
they have access to (public or explicitly allowed).

Endpoints:
- GET    /api/datasources/           - List accessible datasources
- GET    /api/datasources/{id}/      - Get datasource details
- GET    /api/datasources/{id}/options/ - Fetch options
- GET    /api/datasources/{id}/preview/ - Preview options
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q

from apps.core.mixins import SuccessResponseMixin
from apps.core.permissions import IsDesigner
from .models import DataSource, DataSourceLog
from .serializers import (
    DataSourceSerializer,
    DataSourceListSerializer,
    DataSourceLogSerializer,
)
from .engine import DataSourceEngine


class DataSourceViewSet(SuccessResponseMixin, viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for designers to access available datasources.
    
    Designers can browse datasources they have access to
    (public or in their allowed_users list).
    
    CRUD operations are admin-only via AdminDataSourceViewSet.
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    
    def get_queryset(self):
        """
        Return datasources the user can access.
        
        Access rules:
        - Admins see all active datasources
        - Designers/others see public + explicitly allowed
        """
        user = self.request.user
        base_qs = DataSource.objects.filter(is_active=True).select_related('connection')
        
        # Admins see everything
        if user.role == 'admin':
            return base_qs
        
        # Others see public + allowed
        return base_qs.filter(
            Q(is_public=True) | Q(allowed_users=user)
        ).distinct()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'list':
            return DataSourceListSerializer
        return DataSourceSerializer
    
    def list(self, request):
        """List accessible datasources."""
        queryset = self.get_queryset()
        
        # Filter by type if requested
        ds_type = request.query_params.get('type')
        if ds_type:
            queryset = queryset.filter(type=ds_type)
        
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def retrieve(self, request, pk=None):
        """Get datasource details."""
        datasource = self.get_object()
        serializer = DataSourceSerializer(datasource)
        return self.success_response(data=serializer.data)
    
    @action(detail=True, methods=['get'])
    def options(self, request, pk=None):
        """
        Fetch options from datasource.
        
        Query params:
            parent_value: Value for cascading filter
            refresh: Force cache refresh if 'true'
        """
        datasource = self.get_object()
        parent_value = request.query_params.get('parent_value', '')
        force_refresh = request.query_params.get('refresh', '').lower() == 'true'
        
        engine = DataSourceEngine(datasource)
        
        try:
            options = engine.fetch_options(
                parent_value=parent_value if parent_value else None,
                force_refresh=force_refresh
            )
            return self.success_response(data=options)
            
        except Exception as e:
            return self.error_response(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['get'])
    def preview(self, request, pk=None):
        """
        Preview datasource options (limited count).
        
        Query params:
            parent_value: Filter by parent value (for cascading)
        """
        datasource = self.get_object()
        parent_value = request.query_params.get('parent_value', '')
        
        engine = DataSourceEngine(datasource)
        
        try:
            options = engine.fetch_options(
                parent_value=parent_value if parent_value else None
            )
            preview = options[:datasource.preview_count]
            
            return self.success_response(data={
                'options': preview,
                'total_count': len(options),
                'preview_count': len(preview)
            })
            
        except Exception as e:
            return self.error_response(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['get'])
    def logs(self, request, pk=None):
        """
        Get recent fetch logs for this datasource.
        
        Returns last 20 log entries.
        """
        datasource = self.get_object()
        logs = DataSourceLog.objects.filter(datasource=datasource)[:20]
        serializer = DataSourceLogSerializer(logs, many=True)
        
        return self.success_response(data=serializer.data)

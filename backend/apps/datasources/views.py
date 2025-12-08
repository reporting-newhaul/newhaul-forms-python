# =============================================================================
# Form Builder - DataSource Views
# Updated: 2025-12-07
# Description: API views for data source management
# =============================================================================
"""
DataSource API views.

Endpoints:
- GET    /api/datasources/           - List user's data sources
- POST   /api/datasources/           - Create data source
- GET    /api/datasources/{id}/      - Get data source details
- PUT    /api/datasources/{id}/      - Update data source
- DELETE /api/datasources/{id}/      - Delete data source
- POST   /api/datasources/{id}/test/ - Test connection
- GET    /api/datasources/{id}/options/ - Fetch options
- GET    /api/datasources/{id}/logs/    - Get fetch logs
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django.db.models import Max

from apps.core.mixins import SuccessResponseMixin
from apps.core.permissions import IsDesigner
from .models import DataSource, DataSourceLog
from .serializers import (
    DataSourceSerializer,
    DataSourceCreateSerializer,
    DataSourceListSerializer,
    DataSourceLogSerializer,
    DataSourceTestSerializer,
    DataSourceOptionSerializer
)
from .engine import DataSourceEngine


class DataSourceViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for DataSource management.
    
    Provides CRUD operations plus:
    - Test connection
    - Fetch options (with caching)
    - View fetch logs
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    
    def get_queryset(self):
        """Return data sources owned by the current user."""
        return DataSource.objects.filter(owner=self.request.user)
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'list':
            return DataSourceListSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return DataSourceCreateSerializer
        return DataSourceSerializer
    
    def list(self, request):
        """List all data sources for the user."""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request):
        """Create a new data source."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datasource = serializer.save(owner=request.user)
        
        return self.created_response(
            data=DataSourceSerializer(datasource).data,
            message='Data source created successfully.'
        )
    
    def retrieve(self, request, pk=None):
        """Get data source details."""
        datasource = self.get_object()
        serializer = DataSourceSerializer(datasource)
        return self.success_response(data=serializer.data)
    
    def update(self, request, pk=None, partial=False):
        """Update a data source."""
        datasource = self.get_object()
        serializer = self.get_serializer(datasource, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        # Invalidate cache on update
        datasource.last_cached = None
        datasource.save(update_fields=['last_cached'])
        
        return self.success_response(
            data=DataSourceSerializer(datasource).data,
            message='Data source updated successfully.'
        )
    
    def destroy(self, request, pk=None):
        """Delete a data source."""
        datasource = self.get_object()
        datasource.delete()
        return self.no_content_response()
    
    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        """
        Test data source connection.
        
        Returns sample data and success status.
        """
        datasource = self.get_object()
        engine = DataSourceEngine(datasource)
        result = engine.test_connection()
        
        return self.success_response(data=result)
    
    @action(detail=True, methods=['get'])
    def options(self, request, pk=None):
        """
        Fetch options from data source.
        
        Query params:
            parent_value: Value for cascading filter
            refresh: Force cache refresh if 'true'
        """
        datasource = self.get_object()
        parent_value = request.query_params.get('parent_value', '')
        force_refresh = request.query_params.get('refresh', '').lower() == 'true'
        
        engine = DataSourceEngine(datasource)
        options = engine.fetch_options(
            parent_value=parent_value if parent_value else None,
            force_refresh=force_refresh
        )
        
        return self.success_response(data=options)
    
    @action(detail=True, methods=['get'])
    def logs(self, request, pk=None):
        """
        Get recent fetch logs for this data source.
        
        Returns last 50 log entries.
        """
        datasource = self.get_object()
        logs = DataSourceLog.objects.filter(datasource=datasource)[:50]
        serializer = DataSourceLogSerializer(logs, many=True)
        
        return self.success_response(data=serializer.data)
    
    @action(detail=False, methods=['get'])
    def tables(self, request):
        """
        List available database tables.
        
        For UI to show dropdown of tables when creating DB data source.
        """
        from django.db import connection
        
        tables = []
        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]
        
        # Filter out Django internal tables
        excluded_prefixes = ['django_', 'auth_', 'authtoken_']
        tables = [t for t in tables if not any(t.startswith(p) for p in excluded_prefixes)]
        
        return self.success_response(data=tables)
    
    @action(detail=False, methods=['get'])
    def columns(self, request):
        """
        List columns for a database table.
        
        Query params:
            table: Table name
        """
        table_name = request.query_params.get('table', '')
        if not table_name:
            return self.error_response(
                message='Table name is required',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        from django.db import connection
        
        columns = []
        with connection.cursor() as cursor:
            cursor.execute(f"DESCRIBE `{table_name}`")
            columns = [{'name': row[0], 'type': row[1]} for row in cursor.fetchall()]
        
        return self.success_response(data=columns)

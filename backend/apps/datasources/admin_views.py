# =============================================================================
# Form Builder - DataSource Admin Views
# Created: 2025-12-23
# Description: Admin-only API views for database connections and datasources
# =============================================================================
"""
Admin API views for datasource management.

These endpoints are restricted to admin users only.
Provides full CRUD for database connections and datasources.
"""

from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.core.mixins import SuccessResponseMixin
from apps.core.permissions import IsAdmin
from .models import DatabaseConnection, DataSource, DataSourceLog
from .admin_serializers import (
    DatabaseConnectionListSerializer,
    DatabaseConnectionDetailSerializer,
    DatabaseConnectionCreateSerializer,
    DataSourceListSerializer,
    DataSourceDetailSerializer,
    DataSourceCreateSerializer,
    DataSourceLogSerializer,
)
from .connection_manager import get_connection_manager
from .engine import DataSourceEngine


class DatabaseConnectionViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    Admin-only ViewSet for DatabaseConnection management.
    
    Endpoints:
        GET    /api/admin/connections/              - List all connections
        POST   /api/admin/connections/              - Create connection
        GET    /api/admin/connections/{id}/         - Get connection details
        PATCH  /api/admin/connections/{id}/         - Update connection
        DELETE /api/admin/connections/{id}/         - Delete connection
        POST   /api/admin/connections/{id}/test/    - Test connection
        GET    /api/admin/connections/{id}/tables/  - List tables
        GET    /api/admin/connections/{id}/columns/ - List columns for table
    """
    
    permission_classes = [IsAuthenticated, IsAdmin]
    queryset = DatabaseConnection.objects.all()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'list':
            return DatabaseConnectionListSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return DatabaseConnectionCreateSerializer
        return DatabaseConnectionDetailSerializer
    
    def list(self, request):
        """List all database connections."""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request):
        """Create a new database connection."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        connection = serializer.save(created_by=request.user)
        
        return self.created_response(
            data=DatabaseConnectionDetailSerializer(connection).data,
            message='Database connection created successfully.'
        )
    
    def retrieve(self, request, pk=None):
        """Get database connection details."""
        connection = self.get_object()
        serializer = DatabaseConnectionDetailSerializer(connection)
        return self.success_response(data=serializer.data)
    
    def update(self, request, pk=None, partial=False):
        """Update a database connection."""
        connection = self.get_object()
        serializer = self.get_serializer(connection, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=DatabaseConnectionDetailSerializer(connection).data,
            message='Database connection updated successfully.'
        )
    
    def destroy(self, request, pk=None):
        """
        Delete a database connection.
        
        Fails if datasources are using this connection.
        """
        connection = self.get_object()
        
        # Check if any datasources use this connection
        if connection.datasources.exists():
            return self.error_response(
                message=f'Cannot delete: {connection.datasources.count()} datasource(s) use this connection.',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        connection.delete()
        return self.no_content_response()
    
    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        """
        Test database connection.
        
        Attempts to connect and run a simple query.
        Updates the connection's test status.
        """
        connection = self.get_object()
        
        try:
            manager = get_connection_manager(connection)
            result = manager.test_connection()
            
            # Update connection test status
            connection.last_tested = timezone.now()
            connection.last_test_success = result['success']
            connection.last_test_message = result['message']
            connection.save(update_fields=['last_tested', 'last_test_success', 'last_test_message'])
            
            return self.success_response(data=result)
            
        except Exception as e:
            connection.last_tested = timezone.now()
            connection.last_test_success = False
            connection.last_test_message = str(e)
            connection.save(update_fields=['last_tested', 'last_test_success', 'last_test_message'])
            
            return self.success_response(data={
                'success': False,
                'message': str(e)
            })
    
    @action(detail=True, methods=['get'])
    def tables(self, request, pk=None):
        """
        List available tables in the database.
        
        Returns list of table names.
        """
        connection = self.get_object()
        
        try:
            manager = get_connection_manager(connection)
            tables = manager.list_tables()
            
            # Filter out system tables
            excluded_prefixes = ['django_', 'auth_', 'authtoken_', 'mysql.', 'information_schema.', 'performance_schema.']
            tables = [t for t in tables if not any(t.lower().startswith(p) for p in excluded_prefixes)]
            
            return self.success_response(data=tables)
            
        except Exception as e:
            return self.error_response(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['get'])
    def columns(self, request, pk=None):
        """
        List columns for a table.
        
        Query params:
            table: Table name (required)
        """
        connection = self.get_object()
        table_name = request.query_params.get('table', '')
        
        if not table_name:
            return self.error_response(
                message='Table name is required.',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            manager = get_connection_manager(connection)
            columns = manager.list_columns(table_name)
            return self.success_response(data=columns)
            
        except Exception as e:
            return self.error_response(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AdminDataSourceViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    Admin-only ViewSet for DataSource management.
    
    Endpoints:
        GET    /api/admin/datasources/              - List all datasources
        POST   /api/admin/datasources/              - Create datasource
        GET    /api/admin/datasources/{id}/         - Get datasource details
        PATCH  /api/admin/datasources/{id}/         - Update datasource
        DELETE /api/admin/datasources/{id}/         - Delete datasource
        POST   /api/admin/datasources/{id}/test/    - Test datasource
        GET    /api/admin/datasources/{id}/preview/ - Preview data
        GET    /api/admin/datasources/{id}/logs/    - Get fetch logs
    """
    
    permission_classes = [IsAuthenticated, IsAdmin]
    queryset = DataSource.objects.select_related('connection', 'created_by')
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'list':
            return DataSourceListSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return DataSourceCreateSerializer
        return DataSourceDetailSerializer
    
    def list(self, request):
        """List all datasources."""
        queryset = self.filter_queryset(self.get_queryset())
        
        # Filter by type if requested
        ds_type = request.query_params.get('type')
        if ds_type:
            queryset = queryset.filter(type=ds_type)
        
        # Filter by public/private
        is_public = request.query_params.get('is_public')
        if is_public is not None:
            queryset = queryset.filter(is_public=is_public.lower() == 'true')
        
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request):
        """Create a new datasource."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datasource = serializer.save(created_by=request.user)
        
        return self.created_response(
            data=DataSourceDetailSerializer(datasource).data,
            message='Datasource created successfully.'
        )
    
    def retrieve(self, request, pk=None):
        """Get datasource details."""
        datasource = self.get_object()
        serializer = DataSourceDetailSerializer(datasource)
        return self.success_response(data=serializer.data)
    
    def update(self, request, pk=None, partial=False):
        """Update a datasource."""
        datasource = self.get_object()
        serializer = self.get_serializer(datasource, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        # Invalidate cache on update
        datasource.last_cached = None
        datasource.save(update_fields=['last_cached'])
        
        return self.success_response(
            data=DataSourceDetailSerializer(datasource).data,
            message='Datasource updated successfully.'
        )
    
    def destroy(self, request, pk=None):
        """Delete a datasource."""
        datasource = self.get_object()
        datasource.delete()
        return self.no_content_response()
    
    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        """
        Test datasource by fetching options.
        
        Returns success status and sample data.
        """
        datasource = self.get_object()
        engine = DataSourceEngine(datasource)
        result = engine.test_connection()
        
        return self.success_response(data=result)
    
    @action(detail=True, methods=['get'])
    def preview(self, request, pk=None):
        """
        Preview datasource data.
        
        Query params:
            parent_value: Filter by parent value (for cascading)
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
            
            # Limit to preview_count
            preview = options[:datasource.preview_count]
            
            return self.success_response(data={
                'options': preview,
                'total_count': len(options),
                'preview_count': len(preview),
                'cached': datasource.is_cache_valid() and not parent_value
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
        
        Returns last 50 log entries.
        """
        datasource = self.get_object()
        logs = DataSourceLog.objects.filter(datasource=datasource)[:50]
        serializer = DataSourceLogSerializer(logs, many=True)
        
        return self.success_response(data=serializer.data)


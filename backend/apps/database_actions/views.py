# =============================================================================
# Form Builder - Database Action Views
# Created: 2026-01-07
# Updated: 2026-01-15
# Description: API views for database action management (admin + form builder)
# Changes:
# - Added smart empty value filtering in test endpoint (2026-01-15)
# - Fixed form assignment - include form ID in validation data (2026-01-07)
# =============================================================================
"""
Database Action API views.

Two API levels:

1. Admin API (Global Database Actions):
   - GET    /api/admin/database-actions/           - List all actions
   - POST   /api/admin/database-actions/           - Create action
   - GET    /api/admin/database-actions/{id}/      - Get details
   - PUT    /api/admin/database-actions/{id}/      - Update action
   - DELETE /api/admin/database-actions/{id}/      - Delete action
   - POST   /api/admin/database-actions/{id}/test/ - Test action (dry-run)

2. Form Builder API (Form Assignments):
   - GET    /api/forms/{form_id}/database-actions/             - List assignments
   - POST   /api/forms/{form_id}/database-actions/             - Assign action
   - DELETE /api/forms/{form_id}/database-actions/{id}/        - Remove assignment
   - GET    /api/forms/{form_id}/database-actions/available/   - List available actions
   - GET    /api/forms/{form_id}/database-actions/{id}/logs/   - Get execution logs
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db import transaction

from apps.core.mixins import SuccessResponseMixin
from apps.core.permissions import IsAdmin, IsDesigner
from apps.forms.models import Form
from apps.datasources.models import DatabaseConnection

from .models import (
    DatabaseAction,
    FormDatabaseAction,
    DatabaseActionLog,
    OperationType
)
from .serializers import (
    DatabaseActionListSerializer,
    DatabaseActionDetailSerializer,
    DatabaseActionCreateSerializer,
    FormDatabaseActionSerializer,
    AvailableDatabaseActionSerializer,
    DatabaseActionLogSerializer,
    DatabaseActionLogListSerializer,
    DatabaseActionTestSerializer,
    DatabaseActionTestResultSerializer
)
from .transformations import apply_transformations, TransformationError
from .conditions import evaluate_conditions, ConditionError
from .sql_builder import SQLBuilder, SQLBuilderError


def _should_skip_empty_value(value, skip_if_empty=True):
    """
    Determine if a value should be skipped during database insertion.
    
    Handles empty strings, None, and whitespace-only strings.
    This prevents errors like inserting "" into integer columns.
    
    @param value: The value to check.
    @param skip_if_empty: Whether to skip empty values (default True).
    @return: True if value should be skipped, False otherwise.
    """
    if not skip_if_empty:
        return False
    
    # Skip None values
    if value is None:
        return True
    
    # Skip empty strings and whitespace-only strings
    if isinstance(value, str) and value.strip() == '':
        return True
    
    return False


# =============================================================================
# ADMIN API - GLOBAL DATABASE ACTIONS
# =============================================================================

class DatabaseActionViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for managing global DatabaseActions (Admin only).
    
    Admin endpoint: /api/admin/database-actions/
    """
    
    permission_classes = [IsAuthenticated, IsAdmin]
    
    def get_queryset(self):
        """Return all database actions for admins."""
        return DatabaseAction.objects.select_related(
            'datasource', 'created_by'
        ).prefetch_related('allowed_users')
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action in ['create', 'update', 'partial_update']:
            return DatabaseActionCreateSerializer
        if self.action == 'retrieve':
            return DatabaseActionDetailSerializer
        if self.action == 'test':
            return DatabaseActionTestSerializer
        return DatabaseActionListSerializer
    
    def list(self, request):
        """List all database actions."""
        queryset = self.get_queryset()
        
        # Filter by operation type
        operation_type = request.query_params.get('operation_type')
        if operation_type:
            queryset = queryset.filter(operation_type=operation_type)
        
        # Filter by active status
        is_active = request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request):
        """Create a new database action."""
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        action = serializer.save()
        
        return self.created_response(
            data=DatabaseActionDetailSerializer(action).data,
            message='Database action created successfully.'
        )
    
    def retrieve(self, request, pk=None):
        """Get database action details."""
        action = self.get_object()
        serializer = self.get_serializer(action)
        return self.success_response(data=serializer.data)
    
    def update(self, request, pk=None, partial=False):
        """Update a database action."""
        action = self.get_object()
        serializer = DatabaseActionCreateSerializer(
            action,
            data=request.data,
            partial=partial,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=DatabaseActionDetailSerializer(action).data,
            message='Database action updated successfully.'
        )
    
    def destroy(self, request, pk=None):
        """Delete a database action."""
        action = self.get_object()
        
        # Check if action is used by any forms
        form_count = action.form_assignments.count()
        if form_count > 0:
            return self.error_response(
                message=f'Cannot delete action: assigned to {form_count} form(s).',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        action.delete()
        return self.no_content_response()
    
    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        """
        Test database action with sample data (dry-run).
        
        Returns SQL preview and transformation results without executing.
        """
        action = self.get_object()
        serializer = DatabaseActionTestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        form_data = serializer.validated_data['form_data']
        
        try:
            # 1. Evaluate conditions
            conditions_result = evaluate_conditions(
                action.execution_conditions,
                form_data,
                action.condition_logic
            )
            
            conditions_met = conditions_result['result']
            
            if not conditions_met:
                return self.success_response(
                    data={
                        'success': True,
                        'skipped': True,
                        'conditions_met': False,
                        'condition_results': conditions_result,
                        'message': 'Action would be skipped: conditions not met'
                    }
                )
            
            # 2. Apply transformations and build data
            transformed_data = {}
            
            for mapping in action.field_mappings:
                db_column = mapping['db_column']
                
                # Get source value
                if 'form_field' in mapping:
                    value = form_data.get(mapping['form_field'])
                elif 'static_value' in mapping:
                    value = mapping['static_value']
                    # Skip SQL functions in dry-run
                    if mapping.get('is_function'):
                        transformed_data[db_column] = f"<FUNCTION: {value}>"
                        continue
                else:
                    continue
                
                # Apply transformations
                transformations = mapping.get('transformations', [])
                if transformations:
                    value = apply_transformations(value, transformations)
                
                # Get skip_if_empty setting (default: True to prevent empty string errors)
                skip_if_empty = mapping.get('skip_if_empty', True)
                
                # Skip empty values (prevents "" insertion into INT/DATE columns)
                if not _should_skip_empty_value(value, skip_if_empty):
                    transformed_data[db_column] = value
            
            # 3. Generate SQL preview
            builder = SQLBuilder(db_type=action.datasource.db_type)
            
            if action.operation_type == OperationType.INSERT:
                sql, params = builder.build_insert(
                    table=action.target_table,
                    data=transformed_data,
                    allowed_columns=action.allowed_columns
                )
            
            elif action.operation_type == OperationType.UPDATE:
                sql, params = builder.build_update(
                    table=action.target_table,
                    data=transformed_data,
                    where_conditions=action.where_conditions,
                    allowed_columns=action.allowed_columns
                )
            
            elif action.operation_type == OperationType.UPSERT:
                sql, params = builder.build_upsert(
                    table=action.target_table,
                    data=transformed_data,
                    unique_keys=action.upsert_unique_keys,
                    on_conflict=action.upsert_on_conflict,
                    allowed_columns=action.allowed_columns
                )
            
            elif action.operation_type == OperationType.BULK_INSERT:
                # For bulk, split form field value by separator
                # (simplified for test - assumes first mapping contains bulk data)
                if action.field_mappings:
                    first_mapping = action.field_mappings[0]
                    if 'form_field' in first_mapping:
                        bulk_value = form_data.get(first_mapping['form_field'], '')
                        rows = bulk_value.split(action.bulk_field_separator)
                        
                        # Create rows (simplified)
                        bulk_rows = []
                        for row_value in rows[:5]:  # Preview first 5 rows
                            row = {db_col: row_value.strip() for db_col in transformed_data.keys()}
                            bulk_rows.append(row)
                        
                        if bulk_rows:
                            sql, params = builder.build_bulk_insert(
                                table=action.target_table,
                                rows=bulk_rows,
                                allowed_columns=action.allowed_columns
                            )
                        else:
                            sql = "-- No data for bulk insert"
                            params = []
                else:
                    sql = "-- No field mappings configured"
                    params = []
            
            # Format SQL for preview
            sql_preview = builder.format_sql_preview(sql, params)
            
            return self.success_response(
                data={
                    'success': True,
                    'sql_preview': sql_preview,
                    'parameters': params,
                    'transformed_data': transformed_data,
                    'conditions_met': conditions_met,
                    'condition_results': conditions_result
                }
            )
        
        except (TransformationError, ConditionError, SQLBuilderError) as e:
            return self.error_response(
                message=f'Test failed: {str(e)}',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return self.error_response(
                message=f'Unexpected error: {str(e)}',
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# =============================================================================
# FORM BUILDER API - FORM ASSIGNMENTS
# =============================================================================

class FormDatabaseActionViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for managing DatabaseAction assignments to forms.
    
    Nested under forms: /api/forms/{form_id}/database-actions/
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    http_method_names = ['get', 'post', 'patch', 'delete']  # PATCH for field mapping updates
    
    def get_queryset(self):
        """Return database action assignments for the specified form."""
        form_pk = self.kwargs.get('form_pk')
        if form_pk:
            return FormDatabaseAction.objects.filter(
                form_id=form_pk
            ).select_related(
                'database_action',
                'database_action__datasource',
                'assigned_by'
            )
        return FormDatabaseAction.objects.none()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        return FormDatabaseActionSerializer
    
    def list(self, request, form_pk=None):
        """List all database action assignments for a form."""
        queryset = self.get_queryset().order_by('execution_order', 'created_at')
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request, form_pk=None):
        """Assign a database action to a form."""
        form = get_object_or_404(Form, pk=form_pk)
        
        # Add form to the request data for validation
        data = request.data.copy()
        data['form'] = form.id
        
        serializer = self.get_serializer(
            data=data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        assignment = serializer.save()
        
        return self.created_response(
            data=self.get_serializer(assignment).data,
            message='Database action assigned successfully.'
        )
    
    def partial_update(self, request, pk=None, form_pk=None):
        """Update field mappings for a database action assignment."""
        assignment = self.get_object()
        
        serializer = self.get_serializer(
            assignment,
            data=request.data,
            partial=True,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=serializer.data,
            message='Field mappings updated successfully.'
        )
    
    def destroy(self, request, pk=None, form_pk=None):
        """Remove a database action assignment."""
        assignment = self.get_object()
        assignment.delete()
        return self.no_content_response()
    
    @action(detail=False, methods=['get'])
    def available(self, request, form_pk=None):
        """
        List available database actions for assignment.
        
        Returns only actions the user has access to.
        """
        user = request.user
        
        # Get all active database actions
        queryset = DatabaseAction.objects.filter(is_active=True).select_related('datasource')
        
        # Filter by user access
        if not (user.is_staff or user.is_superuser or getattr(user, 'role', None) == 'admin'):
            # Non-admins see only: public actions + actions they're allowed to use
            from django.db.models import Q
            queryset = queryset.filter(
                Q(availability='all') | Q(allowed_users=user)
            ).distinct()
        
        serializer = AvailableDatabaseActionSerializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    @action(detail=True, methods=['get'])
    def logs(self, request, pk=None, form_pk=None):
        """Get execution logs for a specific form database action."""
        assignment = self.get_object()
        
        logs = DatabaseActionLog.objects.filter(
            form_database_action=assignment
        ).order_by('-created_at')
        
        # Pagination
        limit = int(request.query_params.get('limit', 50))
        offset = int(request.query_params.get('offset', 0))
        
        logs = logs[offset:offset + limit]
        
        serializer = DatabaseActionLogListSerializer(logs, many=True)
        return self.success_response(data=serializer.data)


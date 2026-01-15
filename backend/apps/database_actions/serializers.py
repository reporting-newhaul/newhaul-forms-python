# =============================================================================
# Form Builder - Database Action Serializers
# Created: 2026-01-07
# Updated: 2026-01-15
# Description: Serializers for database actions (admin and form builder APIs)
# Changes:
# - Added execution_conditions and condition_logic to list serializer (2026-01-15)
# - Added field_mappings and where_conditions to all serializers for field mapping UI (2026-01-07)
# =============================================================================
"""
Serializers for database actions.

Two API levels:
1. Admin API: Create/manage global DatabaseAction configurations
2. Form Builder API: Assign DatabaseActions to forms
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model

from .models import (
    DatabaseAction,
    FormDatabaseAction,
    DatabaseActionLog,
    OperationType,
    UpsertConflictAction,
    AvailabilityType,
    ExecutionStatus
)
from apps.datasources.models import DatabaseConnection

User = get_user_model()


# =============================================================================
# DATABASE ACTION SERIALIZERS (Admin API)
# =============================================================================

class DatabaseActionListSerializer(serializers.ModelSerializer):
    """Serializer for listing database actions."""
    
    datasource_name = serializers.CharField(source='datasource.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, allow_null=True)
    form_count = serializers.SerializerMethodField()
    
    class Meta:
        model = DatabaseAction
        fields = [
            'id', 'name', 'description', 'operation_type',
            'target_table', 'datasource', 'datasource_name',
            'is_active', 'availability', 'created_by', 'created_by_name',
            'form_count', 'field_mappings', 'where_conditions',
            'created_at', 'updated_at'
        ]
    
    def get_form_count(self, obj):
        """Get count of forms using this action."""
        return obj.form_assignments.count()


class DatabaseActionDetailSerializer(serializers.ModelSerializer):
    """Serializer for viewing database action details."""
    
    datasource_name = serializers.CharField(source='datasource.name', read_only=True)
    datasource_type = serializers.CharField(source='datasource.db_type', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, allow_null=True)
    form_count = serializers.SerializerMethodField()
    allowed_user_details = serializers.SerializerMethodField()
    
    class Meta:
        model = DatabaseAction
        fields = [
            'id', 'name', 'description', 'datasource', 'datasource_name', 'datasource_type',
            'operation_type', 'target_table', 'field_mappings',
            'where_conditions', 'upsert_unique_keys', 'upsert_on_conflict',
            'bulk_field_separator', 'bulk_max_rows',
            'allowed_columns', 'is_active', 'availability', 'allowed_users',
            'allowed_user_details', 'created_by', 'created_by_name',
            'form_count', 'created_at', 'updated_at'
        ]
    
    def get_form_count(self, obj):
        """Get count of forms using this action."""
        return obj.form_assignments.count()
    
    def get_allowed_user_details(self, obj):
        """Get details of allowed users."""
        if obj.availability != AvailabilityType.SPECIFIC_USERS:
            return []
        return [
            {'id': user.id, 'username': user.username, 'email': user.email}
            for user in obj.allowed_users.all()
        ]


class DatabaseActionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating database actions."""
    
    class Meta:
        model = DatabaseAction
        fields = [
            'name', 'description', 'datasource', 'operation_type', 'target_table',
            'field_mappings', 'where_conditions', 'upsert_unique_keys', 'upsert_on_conflict',
            'bulk_field_separator', 'bulk_max_rows',
            'allowed_columns', 'is_active', 'availability', 'allowed_users'
        ]
    
    def validate_name(self, value):
        """Ensure name is reasonably unique."""
        instance = self.instance
        if DatabaseAction.objects.filter(name=value).exclude(pk=instance.pk if instance else None).exists():
            # Allow duplicate names but warn (they're identified by ID in practice)
            pass
        return value
    
    def validate(self, data):
        """Validate operation-specific requirements."""
        operation_type = data.get('operation_type', self.instance.operation_type if self.instance else None)
        
        # UPDATE requires WHERE conditions
        if operation_type == OperationType.UPDATE:
            where_conditions = data.get('where_conditions', [])
            if not where_conditions and (not self.instance or not self.instance.where_conditions):
                raise serializers.ValidationError({
                    'where_conditions': 'WHERE conditions are required for UPDATE operations'
                })
        
        # UPSERT requires unique keys
        if operation_type == OperationType.UPSERT:
            unique_keys = data.get('upsert_unique_keys', [])
            if not unique_keys and (not self.instance or not self.instance.upsert_unique_keys):
                raise serializers.ValidationError({
                    'upsert_unique_keys': 'Unique keys are required for UPSERT operations'
                })
        
        # BULK requires separator
        if operation_type == OperationType.BULK_INSERT:
            separator = data.get('bulk_field_separator', '')
            if not separator and (not self.instance or not self.instance.bulk_field_separator):
                raise serializers.ValidationError({
                    'bulk_field_separator': 'Field separator is required for BULK operations'
                })
        
        return data
    
    def create(self, validated_data):
        """Create with audit info."""
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


# =============================================================================
# FORM DATABASE ACTION SERIALIZERS (Form Builder API)
# =============================================================================

class FormDatabaseActionSerializer(serializers.ModelSerializer):
    """Serializer for form database action assignments."""
    
    database_action_name = serializers.CharField(source='database_action.name', read_only=True)
    database_action_description = serializers.CharField(source='database_action.description', read_only=True)
    database_action_type = serializers.CharField(source='database_action.operation_type', read_only=True)
    assigned_by_name = serializers.CharField(source='assigned_by.username', read_only=True, allow_null=True)
    
    class Meta:
        model = FormDatabaseAction
        fields = [
            'id', 'form', 'database_action', 'database_action_name',
            'database_action_description', 'database_action_type',
            'is_active', 'execution_order', 'field_mappings', 'where_conditions',
            'execution_conditions', 'condition_logic',
            'assigned_by', 'assigned_by_name',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['assigned_by', 'assigned_by_name']
    
    def validate(self, data):
        """Validate form assignment."""
        form = data.get('form')
        database_action = data.get('database_action')
        
        # For partial updates, use existing database_action if not provided
        if self.instance and not database_action:
            database_action = self.instance.database_action
        
        # Check if assignment already exists (for create)
        if not self.instance and form and database_action:
            if FormDatabaseAction.objects.filter(form=form, database_action=database_action).exists():
                raise serializers.ValidationError(
                    "This database action is already assigned to this form"
                )
        
        # Check if user has access to the database action (only for create or if being changed)
        if database_action and data.get('database_action'):
            user = self.context['request'].user
            if not database_action.can_user_access(user):
                raise serializers.ValidationError({
                    'database_action': 'You do not have access to this database action'
                })
        
        return data
    
    def create(self, validated_data):
        """Create with audit info."""
        validated_data['assigned_by'] = self.context['request'].user
        return super().create(validated_data)


class AvailableDatabaseActionSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing available database actions (for dropdown)."""
    
    datasource_name = serializers.CharField(source='datasource.name', read_only=True)
    
    class Meta:
        model = DatabaseAction
        fields = [
            'id', 'name', 'description', 'operation_type', 'datasource_name',
            'field_mappings', 'where_conditions'
        ]


# =============================================================================
# DATABASE ACTION LOG SERIALIZERS
# =============================================================================

class DatabaseActionLogSerializer(serializers.ModelSerializer):
    """Serializer for database action execution logs."""
    
    database_action_name = serializers.CharField(
        source='form_database_action.database_action.name',
        read_only=True
    )
    operation_type = serializers.CharField(
        source='form_database_action.database_action.operation_type',
        read_only=True
    )
    form_name = serializers.CharField(
        source='form_database_action.form.title',
        read_only=True
    )
    
    class Meta:
        model = DatabaseActionLog
        fields = [
            'id', 'form_database_action', 'database_action_name', 'operation_type',
            'form_name', 'form_response', 'status', 'sql_generated', 'rows_affected',
            'execution_time_ms', 'conditions_met', 'condition_results',
            'error_message', 'transformed_data', 'created_at'
        ]


class DatabaseActionLogListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing logs."""
    
    database_action_name = serializers.CharField(
        source='form_database_action.database_action.name',
        read_only=True
    )
    operation_type = serializers.CharField(
        source='form_database_action.database_action.operation_type',
        read_only=True
    )
    
    class Meta:
        model = DatabaseActionLog
        fields = [
            'id', 'database_action_name', 'operation_type', 'status',
            'rows_affected', 'execution_time_ms', 'conditions_met',
            'error_message', 'created_at'
        ]


# =============================================================================
# TEST/PREVIEW SERIALIZERS
# =============================================================================

class DatabaseActionTestSerializer(serializers.Serializer):
    """Serializer for testing database actions (dry-run)."""
    
    form_data = serializers.JSONField(
        help_text='Sample form data for testing'
    )
    
    def validate_form_data(self, value):
        """Ensure form_data is a dict."""
        if not isinstance(value, dict):
            raise serializers.ValidationError("form_data must be an object")
        return value


class DatabaseActionTestResultSerializer(serializers.Serializer):
    """Serializer for test results."""
    
    success = serializers.BooleanField()
    sql_preview = serializers.CharField()
    parameters = serializers.ListField()
    transformed_data = serializers.JSONField()
    conditions_met = serializers.BooleanField()
    condition_results = serializers.JSONField()
    validation_errors = serializers.ListField(required=False)
    error_message = serializers.CharField(required=False)


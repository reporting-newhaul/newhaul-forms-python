# =============================================================================
# Form Builder - Database Action Admin
# Created: 2026-01-07
# Description: Django admin configuration for database actions
# =============================================================================
"""
Django admin for database actions (for superadmin debugging).

Note: Primary management interface is the custom admin UI, not Django admin.
"""

from django.contrib import admin
from .models import DatabaseAction, FormDatabaseAction, DatabaseActionLog


@admin.register(DatabaseAction)
class DatabaseActionAdmin(admin.ModelAdmin):
    """Admin interface for DatabaseAction model."""
    
    list_display = [
        'id', 'name', 'operation_type', 'target_table',
        'datasource', 'is_active', 'availability', 'created_at'
    ]
    list_filter = ['operation_type', 'is_active', 'availability', 'created_at']
    search_fields = ['name', 'description', 'target_table']
    readonly_fields = ['created_at', 'updated_at', 'created_by']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'datasource', 'is_active')
        }),
        ('Operation', {
            'fields': ('operation_type', 'target_table', 'field_mappings')
        }),
        ('Conditional Execution', {
            'fields': ('execution_conditions', 'condition_logic'),
            'classes': ('collapse',)
        }),
        ('UPDATE Settings', {
            'fields': ('where_conditions',),
            'classes': ('collapse',)
        }),
        ('UPSERT Settings', {
            'fields': ('upsert_unique_keys', 'upsert_on_conflict'),
            'classes': ('collapse',)
        }),
        ('BULK Settings', {
            'fields': ('bulk_field_separator', 'bulk_max_rows'),
            'classes': ('collapse',)
        }),
        ('Security', {
            'fields': ('allowed_columns',)
        }),
        ('Access Control', {
            'fields': ('availability', 'allowed_users')
        }),
        ('Audit', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    filter_horizontal = ['allowed_users']


@admin.register(FormDatabaseAction)
class FormDatabaseActionAdmin(admin.ModelAdmin):
    """Admin interface for FormDatabaseAction model."""
    
    list_display = [
        'id', 'form', 'database_action', 'is_active',
        'execution_order', 'assigned_by', 'created_at'
    ]
    list_filter = ['is_active', 'created_at']
    search_fields = ['form__name', 'database_action__name']
    readonly_fields = ['created_at', 'updated_at', 'assigned_by']
    
    fieldsets = (
        (None, {
            'fields': ('form', 'database_action', 'is_active', 'execution_order')
        }),
        ('Audit', {
            'fields': ('assigned_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(DatabaseActionLog)
class DatabaseActionLogAdmin(admin.ModelAdmin):
    """Admin interface for DatabaseActionLog model."""
    
    list_display = [
        'id', 'form_database_action', 'status', 'rows_affected',
        'execution_time_ms', 'conditions_met', 'created_at'
    ]
    list_filter = ['status', 'conditions_met', 'created_at']
    search_fields = [
        'form_database_action__database_action__name',
        'error_message'
    ]
    readonly_fields = [
        'form_database_action', 'form_response', 'status',
        'sql_generated', 'rows_affected', 'execution_time_ms',
        'conditions_met', 'condition_results', 'error_message',
        'error_details', 'transformed_data', 'original_data',
        'created_at', 'updated_at'
    ]
    
    fieldsets = (
        ('Reference', {
            'fields': ('form_database_action', 'form_response')
        }),
        ('Execution', {
            'fields': ('status', 'sql_generated', 'rows_affected', 'execution_time_ms')
        }),
        ('Conditions', {
            'fields': ('conditions_met', 'condition_results'),
            'classes': ('collapse',)
        }),
        ('Data', {
            'fields': ('original_data', 'transformed_data'),
            'classes': ('collapse',)
        }),
        ('Errors', {
            'fields': ('error_message', 'error_details'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def has_add_permission(self, request):
        """Prevent manual creation of logs."""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Prevent editing logs."""
        return False


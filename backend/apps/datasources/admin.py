# =============================================================================
# Form Builder - DataSource Admin
# Created: 2025-12-07
# Updated: 2026-01-09
# Changes:
# - Added return_all_columns field to admin interface (2026-01-09)
#   * Appears in Database Configuration fieldset
#   * Added to list_display and list_filter for easy filtering
#   * Enables multi-column datasource functionality
# - Added DatabaseConnection admin
# - Updated DataSource admin for new fields (removed owner, added connection)
# - Added access control fields
# Description: Django admin configuration for data sources
# =============================================================================
"""
DataSource admin configuration.
"""

from django.contrib import admin
from .models import DatabaseConnection, DataSource, DataSourceLog


@admin.register(DatabaseConnection)
class DatabaseConnectionAdmin(admin.ModelAdmin):
    """Admin for DatabaseConnection model."""
    
    list_display = ['name', 'db_type', 'host', 'database', 'is_active', 'last_tested', 'last_test_success']
    list_filter = ['db_type', 'is_active', 'last_test_success']
    search_fields = ['name', 'description', 'host', 'database']
    readonly_fields = ['last_tested', 'last_test_success', 'last_test_message', 'created_at', 'updated_at']
    
    fieldsets = (
        (None, {
            'fields': ('name', 'description', 'db_type', 'is_active')
        }),
        ('Connection Details', {
            'fields': ('host', 'port', 'database', 'username', 'password'),
        }),
        ('Safety Limits', {
            'fields': ('query_timeout', 'max_rows'),
        }),
        ('Test Results', {
            'fields': ('last_tested', 'last_test_success', 'last_test_message'),
            'classes': ('collapse',),
        }),
        ('Audit', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(DataSource)
class DataSourceAdmin(admin.ModelAdmin):
    """Admin for DataSource model."""
    
    list_display = ['display_name', 'name', 'type', 'connection', 'is_public', 'is_active', 'return_all_columns', 'cache_ttl', 'last_cached']
    list_filter = ['type', 'is_active', 'is_public', 'return_all_columns', 'auth_type']
    search_fields = ['name', 'display_name', 'display_description', 'db_table', 'api_url']
    readonly_fields = ['last_cached', 'created_at', 'updated_at']
    filter_horizontal = ['allowed_users']
    
    fieldsets = (
        (None, {
            'fields': ('name', 'display_name', 'display_description', 'type', 'is_active')
        }),
        ('Database Configuration', {
            'fields': ('connection', 'db_table', 'db_query', 'allow_custom_query', 
                      'value_column', 'label_column', 'parent_column', 'order_column', 'where_clause',
                      'return_all_columns'),
            'classes': ('collapse',),
        }),
        ('API Configuration', {
            'fields': ('api_url', 'api_method', 'api_headers', 'api_body', 'response_path', 'value_path', 'label_path'),
            'classes': ('collapse',),
        }),
        ('Authentication (API)', {
            'fields': ('auth_type', 'auth_config'),
            'classes': ('collapse',),
        }),
        ('Access Control', {
            'fields': ('is_public', 'allowed_users'),
        }),
        ('Preview & Caching', {
            'fields': ('preview_count', 'cache_ttl', 'last_cached', 'cached_data'),
            'classes': ('collapse',),
        }),
        ('Audit', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(DataSourceLog)
class DataSourceLogAdmin(admin.ModelAdmin):
    """Admin for DataSourceLog model."""
    
    list_display = ['datasource', 'success', 'duration_ms', 'record_count', 'parent_value', 'created_at']
    list_filter = ['success', 'datasource']
    readonly_fields = ['datasource', 'success', 'duration_ms', 'record_count', 'error_message', 'parent_value', 'created_at']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False

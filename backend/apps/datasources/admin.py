# =============================================================================
# Form Builder - DataSource Admin
# Updated: 2025-12-07
# Description: Django admin configuration for data sources
# =============================================================================
"""
DataSource admin configuration.
"""

from django.contrib import admin
from .models import DataSource, DataSourceLog


@admin.register(DataSource)
class DataSourceAdmin(admin.ModelAdmin):
    """Admin for DataSource model."""
    
    list_display = ['name', 'type', 'owner', 'is_active', 'cache_ttl', 'last_cached', 'created_at']
    list_filter = ['type', 'is_active', 'auth_type']
    search_fields = ['name', 'description', 'db_table', 'api_url']
    readonly_fields = ['last_cached', 'created_at', 'updated_at']
    
    fieldsets = (
        (None, {
            'fields': ('name', 'description', 'type', 'owner', 'is_active')
        }),
        ('Database Configuration', {
            'fields': ('db_table', 'db_query', 'value_column', 'label_column', 'parent_column', 'order_column'),
            'classes': ('collapse',),
        }),
        ('API Configuration', {
            'fields': ('api_url', 'api_method', 'api_headers', 'api_body', 'response_path', 'value_path', 'label_path'),
            'classes': ('collapse',),
        }),
        ('Authentication', {
            'fields': ('auth_type', 'auth_config'),
            'classes': ('collapse',),
        }),
        ('Caching', {
            'fields': ('cache_ttl', 'last_cached', 'cached_data'),
            'classes': ('collapse',),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(DataSourceLog)
class DataSourceLogAdmin(admin.ModelAdmin):
    """Admin for DataSourceLog model."""
    
    list_display = ['datasource', 'success', 'duration_ms', 'record_count', 'created_at']
    list_filter = ['success', 'datasource']
    readonly_fields = ['datasource', 'success', 'duration_ms', 'record_count', 'error_message', 'created_at']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False

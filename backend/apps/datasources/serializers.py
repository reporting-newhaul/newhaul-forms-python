# =============================================================================
# Form Builder - DataSource Serializers
# Created: 2025-12-07
# Updated: 2025-12-24
# Changes:
# - Added has_parent_column to ListSerializer for cascading dropdown support
# - Updated for new model structure (display_name, connection, etc.)
# - Removed owner field (access control via is_public/allowed_users now)
# - Added connection info for database types
# Description: Serializers for designer data source access
# =============================================================================
"""
DataSource serializers for designer API endpoints.

These serializers provide read access to datasources for designers.
Admin CRUD uses separate serializers in admin_serializers.py.
"""

from rest_framework import serializers
from .models import DataSource, DataSourceLog, DataSourceType, AuthType


class DataSourceListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing datasources (designer view)."""
    
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    connection_name = serializers.CharField(source='connection.name', read_only=True, allow_null=True)
    has_parent_column = serializers.SerializerMethodField()
    
    class Meta:
        model = DataSource
        fields = [
            'id', 'name', 'display_name', 'display_description',
            'type', 'type_display',
            'connection_name', 'db_table',
            'has_parent_column',  # For cascading dropdown support
            'return_all_columns',  # For multi-field population
            'is_active', 'preview_count',
            'created_at'
        ]
    
    def get_has_parent_column(self, obj):
        """Check if this datasource supports cascading."""
        return bool(obj.parent_column)


class DataSourceSerializer(serializers.ModelSerializer):
    """
    Full serializer for datasource details (designer view).
    
    Excludes sensitive fields like auth_config passwords.
    """
    
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    auth_type_display = serializers.CharField(source='get_auth_type_display', read_only=True)
    is_cache_valid = serializers.BooleanField(read_only=True)
    connection_name = serializers.CharField(source='connection.name', read_only=True, allow_null=True)
    has_parent_column = serializers.SerializerMethodField()
    
    class Meta:
        model = DataSource
        fields = [
            'id', 'name', 'display_name', 'display_description',
            'type', 'type_display',
            'is_active', 'created_at', 'updated_at',
            # Database info (no connection details)
            'connection_name', 'db_table',
            'value_column', 'label_column',
            'parent_column', 'has_parent_column',
            'return_all_columns',  # For multi-field population
            # API fields (no auth secrets)
            'api_url', 'api_method', 'auth_type', 'auth_type_display',
            'response_path', 'value_path', 'label_path',
            # Caching
            'cache_ttl', 'last_cached', 'is_cache_valid',
            'preview_count'
        ]
        # Note: auth_config is intentionally excluded for security
    
    def get_has_parent_column(self, obj):
        """Check if this datasource supports cascading."""
        return bool(obj.parent_column)


class DataSourceLogSerializer(serializers.ModelSerializer):
    """Serializer for datasource fetch logs."""
    
    class Meta:
        model = DataSourceLog
        fields = [
            'id', 'success', 'duration_ms', 'record_count',
            'error_message', 'parent_value', 'created_at'
        ]


class DataSourceOptionSerializer(serializers.Serializer):
    """Serializer for datasource options response."""
    
    value = serializers.CharField()
    label = serializers.CharField()
    data = serializers.DictField(required=False)  # All columns when return_all_columns=True


class DataSourceTestSerializer(serializers.Serializer):
    """Serializer for test connection request."""
    
    parent_value = serializers.CharField(required=False, allow_blank=True)

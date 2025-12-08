# =============================================================================
# Form Builder - DataSource Serializers
# Updated: 2025-12-07
# Description: Serializers for data source CRUD and option fetching
# =============================================================================
"""
DataSource serializers for API endpoints.
"""

from rest_framework import serializers
from .models import DataSource, DataSourceLog, DataSourceType, AuthType


class DataSourceSerializer(serializers.ModelSerializer):
    """Full serializer for data source details."""
    
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    auth_type_display = serializers.CharField(source='get_auth_type_display', read_only=True)
    is_cache_valid = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = DataSource
        fields = [
            'id', 'name', 'description', 'type', 'type_display',
            'is_active', 'created_at', 'updated_at',
            # Database fields
            'db_table', 'db_query', 'value_column', 'label_column',
            'parent_column', 'order_column',
            # API fields
            'api_url', 'api_method', 'api_headers', 'api_body',
            'auth_type', 'auth_type_display', 'auth_config',
            'response_path', 'value_path', 'label_path',
            # Caching
            'cache_ttl', 'last_cached', 'is_cache_valid'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'last_cached']
    
    def validate(self, data):
        """Validate based on data source type."""
        ds_type = data.get('type', self.instance.type if self.instance else DataSourceType.DATABASE)
        
        if ds_type == DataSourceType.DATABASE:
            # Either db_table or db_query must be provided
            if not data.get('db_table') and not data.get('db_query'):
                raise serializers.ValidationError({
                    'db_table': 'Either db_table or db_query must be provided for database sources'
                })
            # value_column and label_column required
            if not data.get('value_column'):
                raise serializers.ValidationError({
                    'value_column': 'value_column is required for database sources'
                })
            if not data.get('label_column'):
                raise serializers.ValidationError({
                    'label_column': 'label_column is required for database sources'
                })
        
        elif ds_type == DataSourceType.API:
            if not data.get('api_url'):
                raise serializers.ValidationError({
                    'api_url': 'api_url is required for API sources'
                })
        
        return data


class DataSourceCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating data sources."""
    
    class Meta:
        model = DataSource
        fields = [
            'name', 'description', 'type', 'is_active',
            # Database fields
            'db_table', 'db_query', 'value_column', 'label_column',
            'parent_column', 'order_column',
            # API fields
            'api_url', 'api_method', 'api_headers', 'api_body',
            'auth_type', 'auth_config',
            'response_path', 'value_path', 'label_path',
            # Caching
            'cache_ttl'
        ]


class DataSourceListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing data sources."""
    
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    
    class Meta:
        model = DataSource
        fields = ['id', 'name', 'description', 'type', 'type_display', 'is_active', 'created_at']


class DataSourceLogSerializer(serializers.ModelSerializer):
    """Serializer for data source logs."""
    
    class Meta:
        model = DataSourceLog
        fields = ['id', 'success', 'duration_ms', 'record_count', 'error_message', 'created_at']


class DataSourceTestSerializer(serializers.Serializer):
    """Serializer for test connection request."""
    
    parent_value = serializers.CharField(required=False, allow_blank=True)


class DataSourceOptionSerializer(serializers.Serializer):
    """Serializer for data source options response."""
    
    value = serializers.CharField()
    label = serializers.CharField()

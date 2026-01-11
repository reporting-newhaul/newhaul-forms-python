# =============================================================================
# Form Builder - DataSource Admin Serializers
# Created: 2025-12-23
# Updated: 2026-01-09
# Changes:
# - Added return_all_columns field to all datasource serializers (2026-01-09)
#   * Included in DataSourceListSerializer for list view
#   * Included in DataSourceDetailSerializer for detail view
#   * Included in DataSourceCreateSerializer for create/update operations
# Description: Serializers for admin-only datasource management
# =============================================================================
"""
Admin serializers for database connections and datasources.

These serializers are used by admin endpoints and include
sensitive fields that should not be exposed to regular users.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model

from .models import DatabaseConnection, DataSource, DataSourceLog

User = get_user_model()


# =============================================================================
# Database Connection Serializers (Admin Only)
# =============================================================================

class DatabaseConnectionListSerializer(serializers.ModelSerializer):
    """Serializer for listing database connections (no sensitive data)."""
    
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, allow_null=True)
    datasource_count = serializers.SerializerMethodField()
    
    class Meta:
        model = DatabaseConnection
        fields = [
            'id', 'name', 'description', 'db_type', 
            'host', 'port', 'database', 'username',
            'is_active', 'query_timeout', 'max_rows',
            'last_tested', 'last_test_success', 'last_test_message',
            'created_by', 'created_by_name', 'datasource_count',
            'created_at', 'updated_at'
        ]
        # Note: password is intentionally excluded
    
    def get_datasource_count(self, obj):
        """Get count of datasources using this connection."""
        return obj.datasources.count()


class DatabaseConnectionDetailSerializer(serializers.ModelSerializer):
    """Serializer for viewing database connection details."""
    
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, allow_null=True)
    connection_string = serializers.CharField(source='connection_string_display', read_only=True)
    datasource_count = serializers.SerializerMethodField()
    
    class Meta:
        model = DatabaseConnection
        fields = [
            'id', 'name', 'description', 'db_type',
            'host', 'port', 'database', 'username',
            'is_active', 'query_timeout', 'max_rows',
            'last_tested', 'last_test_success', 'last_test_message',
            'created_by', 'created_by_name', 'connection_string',
            'datasource_count', 'created_at', 'updated_at'
        ]
        # Note: password is intentionally excluded from read
    
    def get_datasource_count(self, obj):
        """Get count of datasources using this connection."""
        return obj.datasources.count()


class DatabaseConnectionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating database connections."""
    
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    
    class Meta:
        model = DatabaseConnection
        fields = [
            'name', 'description', 'db_type',
            'host', 'port', 'database', 'username', 'password',
            'is_active', 'query_timeout', 'max_rows'
        ]
    
    def validate_name(self, value):
        """Ensure name is unique."""
        instance = self.instance
        if DatabaseConnection.objects.filter(name=value).exclude(pk=instance.pk if instance else None).exists():
            raise serializers.ValidationError("A connection with this name already exists.")
        return value
    
    def update(self, instance, validated_data):
        """
        Update connection, only updating password if provided.
        
        @param instance: Existing DatabaseConnection instance.
        @param validated_data: Validated update data.
        @return: Updated instance.
        """
        # Only update password if a new one is provided
        password = validated_data.pop('password', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if password:
            instance.password = password  # Will be encrypted in save()
        
        instance.save()
        return instance


# =============================================================================
# DataSource Serializers (Admin Only)
# =============================================================================

class UserMinimalSerializer(serializers.ModelSerializer):
    """Minimal user serializer for allowed_users display."""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']


class DataSourceListSerializer(serializers.ModelSerializer):
    """Serializer for listing datasources."""
    
    connection_name = serializers.CharField(source='connection.name', read_only=True, allow_null=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, allow_null=True)
    allowed_user_count = serializers.SerializerMethodField()
    
    class Meta:
        model = DataSource
        fields = [
            'id', 'name', 'display_name', 'display_description', 'type',
            'is_active', 'is_public', 
            'connection', 'connection_name',
            'db_table', 'value_column', 'label_column', 'return_all_columns',
            'api_url',
            'cache_ttl', 'last_cached',
            'created_by', 'created_by_name', 'allowed_user_count',
            'created_at', 'updated_at'
        ]
    
    def get_allowed_user_count(self, obj):
        """Get count of users with specific access."""
        return obj.allowed_users.count()


class DataSourceDetailSerializer(serializers.ModelSerializer):
    """Serializer for datasource details."""
    
    connection_name = serializers.CharField(source='connection.name', read_only=True, allow_null=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, allow_null=True)
    allowed_users_detail = UserMinimalSerializer(source='allowed_users', many=True, read_only=True)
    
    class Meta:
        model = DataSource
        fields = [
            'id', 'name', 'display_name', 'display_description', 'type',
            'is_active', 'is_public',
            # Database fields
            'connection', 'connection_name',
            'db_table', 'db_query', 'allow_custom_query',
            'value_column', 'label_column', 'parent_column', 'order_column', 'where_clause',
            'return_all_columns',
            # API fields
            'api_url', 'api_method', 'api_headers', 'api_body',
            'auth_type', 'auth_config',
            'response_path', 'value_path', 'label_path',
            # Access control
            'allowed_users', 'allowed_users_detail',
            # Preview & caching
            'preview_count', 'cache_ttl', 'last_cached',
            # Audit
            'created_by', 'created_by_name',
            'created_at', 'updated_at'
        ]


class DataSourceCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating datasources."""
    
    allowed_users = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        many=True,
        required=False
    )
    
    class Meta:
        model = DataSource
        fields = [
            'name', 'display_name', 'display_description', 'type',
            'is_active', 'is_public',
            # Database fields
            'connection',
            'db_table', 'db_query', 'allow_custom_query',
            'value_column', 'label_column', 'parent_column', 'order_column', 'where_clause',
            'return_all_columns',
            # API fields
            'api_url', 'api_method', 'api_headers', 'api_body',
            'auth_type', 'auth_config',
            'response_path', 'value_path', 'label_path',
            # Access control
            'allowed_users',
            # Preview & caching
            'preview_count', 'cache_ttl'
        ]
    
    def validate(self, data):
        """Validate datasource configuration."""
        ds_type = data.get('type', self.instance.type if self.instance else None)
        
        if ds_type == 'database':
            # Require connection for database type
            connection = data.get('connection', self.instance.connection if self.instance else None)
            if not connection:
                raise serializers.ValidationError({
                    'connection': 'Database connection is required for database type datasources.'
                })
            
            # Require table or query
            db_table = data.get('db_table', self.instance.db_table if self.instance else '')
            db_query = data.get('db_query', self.instance.db_query if self.instance else '')
            allow_custom = data.get('allow_custom_query', self.instance.allow_custom_query if self.instance else False)
            
            if not db_table and not (allow_custom and db_query):
                raise serializers.ValidationError({
                    'db_table': 'Either table name or custom query is required.'
                })
            
            # Require value and label columns for table-based queries
            if db_table and not (allow_custom and db_query):
                value_col = data.get('value_column', self.instance.value_column if self.instance else '')
                label_col = data.get('label_column', self.instance.label_column if self.instance else '')
                if not value_col or not label_col:
                    raise serializers.ValidationError({
                        'value_column': 'Value and label columns are required for table-based queries.'
                    })
        
        elif ds_type == 'api':
            # Require URL for API type
            api_url = data.get('api_url', self.instance.api_url if self.instance else '')
            if not api_url:
                raise serializers.ValidationError({
                    'api_url': 'API URL is required for API type datasources.'
                })
        
        return data


# =============================================================================
# DataSource Log Serializer
# =============================================================================

class DataSourceLogSerializer(serializers.ModelSerializer):
    """Serializer for datasource fetch logs."""
    
    class Meta:
        model = DataSourceLog
        fields = [
            'id', 'datasource', 'success', 'duration_ms',
            'record_count', 'error_message', 'parent_value', 'created_at'
        ]


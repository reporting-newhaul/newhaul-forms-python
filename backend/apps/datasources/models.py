# =============================================================================
# Form Builder - DataSource Models
# Created: 2025-12-07
# Updated: 2025-12-23
# Changes:
# - Added DatabaseConnection model for secure credential storage
# - Updated DataSource to link to DatabaseConnection
# - Added access control fields (is_public, allowed_users)
# - Added display_name and display_description for designer-friendly UI
# Description: Models for dynamic data sources (DB queries and API endpoints)
# =============================================================================
"""
DataSource models for dynamic dropdown population.

Two-tier architecture:
1. DatabaseConnection: Admin-only, stores encrypted credentials
2. DataSource: Uses connections, visible to designers based on access control

Supports:
- MySQL database queries (via DatabaseConnection)
- External API endpoints with authentication
- Caching with configurable TTL
- Cascading/dependent dropdowns
- Role-based access control
"""

from django.db import models
from django.conf import settings
from apps.core.models import TimeStampedModel


class DatabaseConnection(TimeStampedModel):
    """
    Secure database connection configuration.
    
    Admin-only model that stores encrypted database credentials.
    Designers never see this - they only see DataSources that use it.
    
    Attributes:
        name: Unique name for the connection
        description: Admin notes about this connection
        db_type: Database type (mysql only for now)
        host: Database host
        port: Database port
        database: Database name
        username: Database username
        password: Encrypted password
        is_active: Whether this connection is available for use
        
    Safety:
        query_timeout: Max query execution time
        max_rows: Max rows to return
        
    Audit:
        created_by: Admin who created this
        last_tested: When connection was last tested
        last_test_success: Whether last test passed
    """
    
    class DbType(models.TextChoices):
        MYSQL = 'mysql', 'MySQL'
        # Future: POSTGRESQL = 'postgresql', 'PostgreSQL'
        # Future: SQLITE = 'sqlite', 'SQLite'
    
    name = models.CharField(
        max_length=255,
        unique=True,
        help_text='Unique name for this connection'
    )
    description = models.TextField(
        blank=True,
        help_text='Admin notes about this connection'
    )
    db_type = models.CharField(
        max_length=20,
        choices=DbType.choices,
        default=DbType.MYSQL,
        help_text='Database type'
    )
    host = models.CharField(
        max_length=255,
        help_text='Database host'
    )
    port = models.PositiveIntegerField(
        default=3306,
        help_text='Database port'
    )
    database = models.CharField(
        max_length=255,
        help_text='Database name'
    )
    username = models.CharField(
        max_length=255,
        help_text='Database username'
    )
    password = models.CharField(
        max_length=500,
        blank=True,
        help_text='Encrypted database password'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this connection is available for use'
    )
    
    # Safety limits
    query_timeout = models.PositiveIntegerField(
        default=30,
        help_text='Max query execution time in seconds'
    )
    max_rows = models.PositiveIntegerField(
        default=1000,
        help_text='Max rows to return from queries'
    )
    
    # Audit
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_connections',
        help_text='Admin who created this connection'
    )
    last_tested = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When connection was last tested'
    )
    last_test_success = models.BooleanField(
        default=False,
        help_text='Whether last connection test passed'
    )
    last_test_message = models.TextField(
        blank=True,
        help_text='Message from last connection test'
    )
    
    class Meta:
        db_table = 'database_connections'
        verbose_name = 'Database Connection'
        verbose_name_plural = 'Database Connections'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.get_db_type_display()})"
    
    def save(self, *args, **kwargs):
        """Encrypt password before saving if it's plaintext."""
        from .encryption import encrypt_credential, is_encrypted
        
        if self.password and not is_encrypted(self.password):
            self.password = encrypt_credential(self.password)
        
        super().save(*args, **kwargs)
    
    def get_decrypted_password(self) -> str:
        """
        Get the decrypted password for connecting.
        
        @return: Decrypted password string.
        """
        from .encryption import decrypt_credential
        return decrypt_credential(self.password) if self.password else ''
    
    @property
    def connection_string_display(self) -> str:
        """Get display-safe connection string (no password)."""
        return f"{self.db_type}://{self.username}@{self.host}:{self.port}/{self.database}"


class DataSourceType(models.TextChoices):
    """Types of data sources."""
    DATABASE = 'database', 'Database Query'
    API = 'api', 'External API'


class AuthType(models.TextChoices):
    """Authentication types for API data sources."""
    NONE = 'none', 'No Authentication'
    API_KEY = 'api_key', 'API Key'
    BEARER = 'bearer', 'Bearer Token'
    BASIC = 'basic', 'Basic Auth'
    OAUTH2 = 'oauth2', 'OAuth 2.0'


class DataSource(TimeStampedModel):
    """
    Configuration for a dynamic data source.
    
    Used to populate dropdown options dynamically from:
    - Database tables/queries (via DatabaseConnection)
    - External REST APIs
    
    Access Control:
    - is_public=True: All designers can use this datasource
    - is_public=False: Only allowed_users can use it
    - Admins can always access all datasources
    
    Attributes:
        name: Internal name (admin use)
        display_name: Friendly name shown to designers
        display_description: Description for designers
        type: database or api
        connection: Link to DatabaseConnection (for database type)
        
    Database-specific:
        db_table: Table or view name
        db_query: Raw SQL query (admin-approved only)
        value_column: Column to use as option value
        label_column: Column to use as option label
        parent_column: Column for cascading filter (optional)
        
    API-specific:
        api_url: Full URL of the API endpoint
        api_method: HTTP method (GET/POST)
        api_headers: Additional headers as JSON
        auth_type: Authentication method
        auth_config: Auth credentials as JSON (encrypted)
        response_path: JSONPath to extract options array
        value_path: Path to value field in each item
        label_path: Path to label field in each item
        
    Access Control:
        is_public: If true, all designers can use
        allowed_users: Specific users who can use (if not public)
        
    Caching:
        cache_ttl: Time-to-live in seconds (0 = no cache)
        last_cached: Timestamp of last cache refresh
    """
    
    # Basic info
    name = models.CharField(
        max_length=255,
        help_text='Internal name (admin use)'
    )
    display_name = models.CharField(
        max_length=255,
        default='',
        help_text='Friendly name shown to form designers'
    )
    display_description = models.TextField(
        blank=True,
        help_text='Description of what this datasource returns (for designers)'
    )
    type = models.CharField(
        max_length=20,
        choices=DataSourceType.choices,
        default=DataSourceType.DATABASE,
        help_text='Type of data source'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this data source is active'
    )
    
    # Database connection (for database type)
    connection = models.ForeignKey(
        DatabaseConnection,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='datasources',
        help_text='Database connection to use (admin-managed)'
    )
    
    # Database-specific fields
    db_table = models.CharField(
        max_length=255,
        blank=True,
        help_text='Database table or view name'
    )
    db_query = models.TextField(
        blank=True,
        help_text='Custom SQL query (use {parent_value} for cascading). Admin-approved only.'
    )
    allow_custom_query = models.BooleanField(
        default=False,
        help_text='If false, only table-based queries allowed'
    )
    value_column = models.CharField(
        max_length=255,
        blank=True,
        help_text='Column name for option value'
    )
    label_column = models.CharField(
        max_length=255,
        blank=True,
        help_text='Column name for option label'
    )
    parent_column = models.CharField(
        max_length=255,
        blank=True,
        help_text='Column name for parent filter (cascading dropdowns)'
    )
    order_column = models.CharField(
        max_length=255,
        blank=True,
        help_text='Column name for ordering results'
    )
    where_clause = models.TextField(
        blank=True,
        help_text='Optional WHERE clause (without WHERE keyword)'
    )
    return_all_columns = models.BooleanField(
        default=False,
        help_text='Return all columns from the query (for populating multiple fields)'
    )
    
    # API-specific fields
    api_url = models.URLField(
        max_length=500,
        blank=True,
        help_text='API endpoint URL'
    )
    api_method = models.CharField(
        max_length=10,
        choices=[('GET', 'GET'), ('POST', 'POST')],
        default='GET',
        help_text='HTTP method'
    )
    api_headers = models.JSONField(
        default=dict,
        blank=True,
        help_text='Additional HTTP headers as JSON'
    )
    api_body = models.JSONField(
        default=dict,
        blank=True,
        help_text='Request body for POST requests'
    )
    auth_type = models.CharField(
        max_length=20,
        choices=AuthType.choices,
        default=AuthType.NONE,
        help_text='Authentication type'
    )
    auth_config = models.JSONField(
        default=dict,
        blank=True,
        help_text='Authentication configuration (encrypted in production)'
    )
    response_path = models.CharField(
        max_length=255,
        blank=True,
        help_text='JSONPath to options array in response (e.g., "data.items")'
    )
    value_path = models.CharField(
        max_length=255,
        default='id',
        help_text='Path to value field in each item'
    )
    label_path = models.CharField(
        max_length=255,
        default='name',
        help_text='Path to label field in each item'
    )
    
    # Access control
    is_public = models.BooleanField(
        default=False,
        help_text='If true, all form designers can use this datasource'
    )
    allowed_users = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='allowed_datasources',
        help_text='Specific users who can use this datasource (if not public)'
    )
    
    # Designer preview
    preview_count = models.PositiveIntegerField(
        default=5,
        help_text='Number of sample rows to show in preview'
    )
    
    # Caching
    cache_ttl = models.PositiveIntegerField(
        default=300,
        help_text='Cache TTL in seconds (0 = no caching)'
    )
    last_cached = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Last time the cache was refreshed'
    )
    cached_data = models.JSONField(
        default=list,
        blank=True,
        help_text='Cached response data'
    )
    
    # Audit
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_datasources',
        help_text='User who created this datasource'
    )
    
    class Meta:
        db_table = 'datasources'
        verbose_name = 'Data Source'
        verbose_name_plural = 'Data Sources'
        ordering = ['display_name']
        indexes = [
            models.Index(fields=['type', 'is_active']),
            models.Index(fields=['is_public']),
        ]
    
    def __str__(self):
        return f"{self.display_name} ({self.get_type_display()})"
    
    def is_cache_valid(self):
        """Check if cached data is still valid."""
        if self.cache_ttl == 0 or not self.last_cached:
            return False
        
        from django.utils import timezone
        from datetime import timedelta
        
        expiry = self.last_cached + timedelta(seconds=self.cache_ttl)
        return timezone.now() < expiry
    
    def can_user_access(self, user) -> bool:
        """
        Check if a user can access this datasource.
        
        @param user: User instance to check.
        @return: True if user can access, False otherwise.
        """
        # Inactive datasources are not accessible
        if not self.is_active:
            return False
        
        # Admins can access everything
        if user.is_staff or user.is_superuser or user.role == 'admin':
            return True
        
        # Public datasources are accessible to all designers
        if self.is_public:
            return True
        
        # Check if user is in allowed_users
        return self.allowed_users.filter(id=user.id).exists()


class DataSourceLog(TimeStampedModel):
    """
    Log of data source fetch operations.
    
    Used for debugging and monitoring data source health.
    """
    
    datasource = models.ForeignKey(
        DataSource,
        on_delete=models.CASCADE,
        related_name='logs'
    )
    success = models.BooleanField(
        default=True,
        help_text='Whether the fetch was successful'
    )
    duration_ms = models.PositiveIntegerField(
        default=0,
        help_text='Fetch duration in milliseconds'
    )
    record_count = models.PositiveIntegerField(
        default=0,
        help_text='Number of records returned'
    )
    error_message = models.TextField(
        blank=True,
        help_text='Error message if fetch failed'
    )
    parent_value = models.CharField(
        max_length=255,
        blank=True,
        help_text='Parent value used for cascading (if any)'
    )
    
    class Meta:
        db_table = 'datasource_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['datasource', '-created_at']),
        ]
    
    def __str__(self):
        status = 'Success' if self.success else 'Failed'
        return f"{self.datasource.name} - {status} - {self.created_at}"

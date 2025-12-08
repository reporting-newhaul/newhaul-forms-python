# =============================================================================
# Form Builder - DataSource Models
# Updated: 2025-12-07
# Description: Models for dynamic data sources (DB queries and API endpoints)
# =============================================================================
"""
DataSource models for dynamic dropdown population.

Supports:
- Database queries (MySQL tables/views)
- External API endpoints with authentication
- Caching with configurable TTL
- Cascading/dependent dropdowns
"""

from django.db import models
from django.conf import settings
from apps.core.models import TimeStampedModel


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
    - Database tables/queries
    - External REST APIs
    
    Attributes:
        name: Human-readable name for the data source
        type: database or api
        owner: User who created the data source
        
    Database-specific:
        db_table: Table or view name
        db_query: Raw SQL query (alternative to table)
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
        
    Caching:
        cache_ttl: Time-to-live in seconds (0 = no cache)
        last_cached: Timestamp of last cache refresh
    """
    
    name = models.CharField(
        max_length=255,
        help_text='Name of the data source'
    )
    description = models.TextField(
        blank=True,
        help_text='Description of what this data source provides'
    )
    type = models.CharField(
        max_length=20,
        choices=DataSourceType.choices,
        default=DataSourceType.DATABASE,
        help_text='Type of data source'
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='datasources',
        help_text='Owner of this data source'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this data source is active'
    )
    
    # Database-specific fields
    db_table = models.CharField(
        max_length=255,
        blank=True,
        help_text='Database table or view name'
    )
    db_query = models.TextField(
        blank=True,
        help_text='Custom SQL query (use {parent_value} for cascading)'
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
    
    class Meta:
        db_table = 'datasources'
        ordering = ['name']
        indexes = [
            models.Index(fields=['owner', 'is_active']),
            models.Index(fields=['type']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_type_display()})"
    
    def is_cache_valid(self):
        """Check if cached data is still valid."""
        if self.cache_ttl == 0 or not self.last_cached:
            return False
        
        from django.utils import timezone
        from datetime import timedelta
        
        expiry = self.last_cached + timedelta(seconds=self.cache_ttl)
        return timezone.now() < expiry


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
    
    class Meta:
        db_table = 'datasource_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['datasource', '-created_at']),
        ]
    
    def __str__(self):
        status = 'Success' if self.success else 'Failed'
        return f"{self.datasource.name} - {status} - {self.created_at}"

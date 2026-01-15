# =============================================================================
# Form Builder - Database Action Models
# Created: 2026-01-07
# Description: Models for database write operations (INSERT/UPDATE/UPSERT/BULK)
# Features:
# - 4 operation types: INSERT, UPDATE, UPSERT, BULK_INSERT
# - Data transformations (27 types)
# - Conditional execution (15 operators)
# - Field mappings with transformation pipelines
# - Security via whitelists and prepared statements
# - Full audit logging
# =============================================================================
"""
Database Actions for writing form data to external databases.

Architecture:
1. DatabaseAction (Admin-created, global configuration)
2. FormDatabaseAction (Assignment to specific forms)
3. DatabaseActionLog (Execution history and audit trail)

Key Features:
- Reuses DatabaseConnection from DataSources
- Supports INSERT, UPDATE, UPSERT, BULK_INSERT
- 27+ data transformations
- 15+ conditional operators
- Transaction-safe with rollback
"""

from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from apps.core.models import TimeStampedModel
from apps.datasources.models import DatabaseConnection


class OperationType(models.TextChoices):
    """Database operation types."""
    INSERT = 'INSERT', 'Insert New Record'
    UPDATE = 'UPDATE', 'Update Existing Record'
    UPSERT = 'UPSERT', 'Insert or Update (Deduplication)'
    BULK_INSERT = 'BULK_INSERT', 'Bulk Insert Multiple Records'


class UpsertConflictAction(models.TextChoices):
    """UPSERT conflict resolution strategies."""
    UPDATE = 'UPDATE', 'Update existing record'
    IGNORE = 'IGNORE', 'Keep existing record unchanged'


class AvailabilityType(models.TextChoices):
    """Availability settings for database actions."""
    ALL_USERS = 'all', 'All Users'
    SPECIFIC_USERS = 'specific', 'Specific Users Only'


class ExecutionStatus(models.TextChoices):
    """Execution status for database action logs."""
    SUCCESS = 'success', 'Success'
    FAILED = 'failed', 'Failed'
    SKIPPED = 'skipped', 'Skipped (Conditions Not Met)'


class DatabaseAction(TimeStampedModel):
    """
    Global database action configuration (Admin-created).
    
    Defines a reusable database write operation that can be assigned to forms.
    Supports INSERT, UPDATE, UPSERT, and BULK INSERT operations with:
    - Data transformations (27 types)
    - Conditional execution (15 operators)
    - Security via whitelists
    - Full audit logging
    
    Attributes:
        name: Descriptive name for this action
        description: What this action does
        datasource: DatabaseConnection to use (reuses DataSource connections)
        operation_type: INSERT, UPDATE, UPSERT, or BULK_INSERT
        target_table: Database table name
        
    Field Mapping:
        field_mappings: JSON array mapping form fields to DB columns with transformations
        Example:
        [
            {
                "form_field": "email",
                "db_column": "email",
                "transformations": [
                    {"type": "trim"},
                    {"type": "lowercase"}
                ]
            }
        ]
        
    Transformations:
        transformations: JSON with transformation rules (deprecated - use field_mappings)
        
    Conditional Execution:
        execution_conditions: JSON array of conditions
        condition_logic: "AND" or "OR"
        Example:
        [
            {"form_field": "plan", "operator": "equals", "value": "premium"}
        ]
        
    UPDATE-specific:
        where_conditions: JSON array for WHERE clause
        Example:
        [
            {"db_column": "id", "operator": "equals", "form_field": "user_id"}
        ]
        
    UPSERT-specific:
        upsert_unique_keys: JSON array of columns for conflict detection
        upsert_on_conflict: "UPDATE" or "IGNORE"
        Example: ["email"] - check if email exists
        
    BULK-specific:
        bulk_field_separator: String separator (e.g., "," or "\\n")
        bulk_max_rows: Max rows to process (default 1000)
        
    Security:
        allowed_columns: JSON array of allowed column names (whitelist)
        
    Access Control:
        is_active: Whether this action is enabled
        availability: "all" or "specific"
        allowed_users: M2M to specific users (if availability = "specific")
        
    Audit:
        created_by: Admin who created this action
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """
    
    # Basic info
    name = models.CharField(
        max_length=255,
        help_text='Descriptive name for this database action'
    )
    description = models.TextField(
        blank=True,
        help_text='What this action does (shown to form designers)'
    )
    
    # Connection (reuse from DataSources)
    datasource = models.ForeignKey(
        DatabaseConnection,
        on_delete=models.PROTECT,
        related_name='database_actions',
        help_text='Database connection to use'
    )
    
    # Operation configuration
    operation_type = models.CharField(
        max_length=20,
        choices=OperationType.choices,
        default=OperationType.INSERT,
        help_text='Type of database operation'
    )
    target_table = models.CharField(
        max_length=255,
        help_text='Target database table name'
    )
    
    # Field mappings with transformations
    field_mappings = models.JSONField(
        default=list,
        blank=True,
        help_text='Array of field mappings with transformations'
    )
    
    # UPDATE-specific: WHERE clause
    where_conditions = models.JSONField(
        default=list,
        blank=True,
        help_text='WHERE conditions for UPDATE operations'
    )
    
    # UPSERT-specific: unique keys and conflict resolution
    upsert_unique_keys = models.JSONField(
        default=list,
        blank=True,
        help_text='Column names to check for conflicts (e.g., ["email"])'
    )
    upsert_on_conflict = models.CharField(
        max_length=20,
        choices=UpsertConflictAction.choices,
        default=UpsertConflictAction.UPDATE,
        help_text='What to do when conflict is detected'
    )
    
    # BULK-specific: separator and limits
    bulk_field_separator = models.CharField(
        max_length=10,
        default=',',
        blank=True,
        help_text='Separator for bulk field values (e.g., comma or newline)'
    )
    bulk_max_rows = models.PositiveIntegerField(
        default=1000,
        help_text='Maximum rows to process in bulk operation'
    )
    
    # Deprecated: Legacy transformations field (use field_mappings instead)
    transformations = models.JSONField(
        default=dict,
        blank=True,
        help_text='DEPRECATED: Use field_mappings with transformations instead'
    )
    
    # Security: column whitelist
    allowed_columns = models.JSONField(
        default=list,
        blank=True,
        help_text='Whitelist of allowed column names (security)'
    )
    
    # Access control
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this action is active'
    )
    availability = models.CharField(
        max_length=20,
        choices=AvailabilityType.choices,
        default=AvailabilityType.ALL_USERS,
        help_text='Who can use this action'
    )
    allowed_users = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='allowed_database_actions',
        help_text='Specific users who can use this action'
    )
    
    # Audit
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_database_actions',
        help_text='Admin who created this action'
    )
    
    class Meta:
        db_table = 'database_actions'
        verbose_name = 'Database Action'
        verbose_name_plural = 'Database Actions'
        ordering = ['name']
        indexes = [
            models.Index(fields=['operation_type', 'is_active']),
            models.Index(fields=['availability']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_operation_type_display()})"
    
    def clean(self):
        """Validate model data."""
        super().clean()
        
        # Validate operation-specific requirements
        if self.operation_type == OperationType.UPDATE and not self.where_conditions:
            raise ValidationError({
                'where_conditions': 'WHERE conditions are required for UPDATE operations'
            })
        
        if self.operation_type == OperationType.UPSERT and not self.upsert_unique_keys:
            raise ValidationError({
                'upsert_unique_keys': 'Unique keys are required for UPSERT operations'
            })
        
        if self.operation_type == OperationType.BULK_INSERT and not self.bulk_field_separator:
            raise ValidationError({
                'bulk_field_separator': 'Field separator is required for BULK operations'
            })
        
        # Validate field_mappings structure
        if self.field_mappings:
            if not isinstance(self.field_mappings, list):
                raise ValidationError({
                    'field_mappings': 'field_mappings must be an array'
                })
            
            for idx, mapping in enumerate(self.field_mappings):
                if 'db_column' not in mapping:
                    raise ValidationError({
                        'field_mappings': f'Mapping {idx}: db_column is required'
                    })
                
                # Must have either form_field or static_value
                if 'form_field' not in mapping and 'static_value' not in mapping:
                    raise ValidationError({
                        'field_mappings': f'Mapping {idx}: either form_field or static_value is required'
                    })
    
    def can_user_access(self, user) -> bool:
        """
        Check if a user can use this database action.
        
        @param user: User instance to check.
        @return: True if user can access, False otherwise.
        """
        # Inactive actions are not accessible
        if not self.is_active:
            return False
        
        # Admins can access everything
        if user.is_staff or user.is_superuser or getattr(user, 'role', None) == 'admin':
            return True
        
        # All users can access
        if self.availability == AvailabilityType.ALL_USERS:
            return True
        
        # Check if user is in allowed_users
        return self.allowed_users.filter(id=user.id).exists()


class FormDatabaseAction(TimeStampedModel):
    """
    Assignment of a DatabaseAction to a specific form.
    
    Links a global DatabaseAction to a form, enabling it to execute
    on form submission. Multiple actions can be assigned to one form.
    
    Attributes:
        form: The form this action is assigned to
        database_action: The DatabaseAction to execute
        is_active: Whether this assignment is active
        execution_order: Order of execution (lowest first)
        
    Form-Specific Configuration:
        field_mappings: Map form fields to database columns
        where_conditions: WHERE clause field mappings for UPDATE/UPSERT
        execution_conditions: Conditional execution rules (form-specific)
        condition_logic: AND/OR logic for multiple conditions
        
    Audit:
        assigned_by: User who assigned this action
        created_at: Assignment timestamp
    """
    
    form = models.ForeignKey(
        'forms.Form',
        on_delete=models.CASCADE,
        related_name='database_actions',
        help_text='Form this action is assigned to'
    )
    database_action = models.ForeignKey(
        DatabaseAction,
        on_delete=models.CASCADE,
        related_name='form_assignments',
        help_text='Database action to execute'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this assignment is active'
    )
    execution_order = models.PositiveIntegerField(
        default=0,
        help_text='Execution order (0 = first, higher = later)'
    )
    
    # Form-specific field mappings
    field_mappings = models.JSONField(
        default=list,
        blank=True,
        help_text='Form-specific field mappings (form_field -> db_column)'
    )
    where_conditions = models.JSONField(
        default=list,
        blank=True,
        help_text='Form-specific WHERE condition field mappings'
    )
    
    # Form-specific execution conditions
    execution_conditions = models.JSONField(
        default=list,
        blank=True,
        help_text='Form-specific conditions that must be met to execute this action'
    )
    condition_logic = models.CharField(
        max_length=10,
        choices=[('AND', 'AND'), ('OR', 'OR')],
        default='AND',
        help_text='Logic operator for multiple conditions'
    )
    
    # Audit
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_form_database_actions',
        help_text='User who assigned this action to the form'
    )
    
    class Meta:
        db_table = 'form_database_actions'
        verbose_name = 'Form Database Action'
        verbose_name_plural = 'Form Database Actions'
        ordering = ['execution_order', 'created_at']
        unique_together = [('form', 'database_action')]
        indexes = [
            models.Index(fields=['form', 'is_active']),
            models.Index(fields=['execution_order']),
        ]
    
    def __str__(self):
        return f"{self.form.title} → {self.database_action.name}"


class DatabaseActionLog(TimeStampedModel):
    """
    Execution log for database actions.
    
    Records every execution of a database action, including:
    - Status (success/failed/skipped)
    - Generated SQL
    - Rows affected
    - Errors
    - Execution time
    - Condition evaluation results
    
    Attributes:
        form_database_action: The assigned action that was executed
        form_response: The form submission that triggered this
        status: success, failed, or skipped
        
    Execution Details:
        sql_generated: The SQL statement that was executed
        rows_affected: Number of rows modified
        execution_time_ms: Duration in milliseconds
        
    Conditional Execution:
        conditions_met: Whether execution conditions were satisfied
        condition_results: JSON with detailed condition evaluation
        
    Error Handling:
        error_message: Error description (if failed)
        error_details: Full error traceback (if failed)
        
    Data:
        transformed_data: Data after transformation pipeline
        original_data: Original form data (for debugging)
    """
    
    form_database_action = models.ForeignKey(
        FormDatabaseAction,
        on_delete=models.CASCADE,
        related_name='logs',
        help_text='The form assignment that was executed'
    )
    form_response = models.ForeignKey(
        'responses.FormResponse',
        on_delete=models.CASCADE,
        related_name='database_action_logs',
        help_text='Form submission that triggered this'
    )
    
    # Execution status
    status = models.CharField(
        max_length=20,
        choices=ExecutionStatus.choices,
        default=ExecutionStatus.SUCCESS,
        help_text='Execution status'
    )
    
    # SQL and results
    sql_generated = models.TextField(
        blank=True,
        help_text='Generated SQL statement'
    )
    rows_affected = models.PositiveIntegerField(
        default=0,
        help_text='Number of rows affected'
    )
    execution_time_ms = models.PositiveIntegerField(
        default=0,
        help_text='Execution time in milliseconds'
    )
    
    # Conditional execution
    conditions_met = models.BooleanField(
        default=True,
        help_text='Whether execution conditions were met'
    )
    condition_results = models.JSONField(
        default=dict,
        blank=True,
        help_text='Detailed condition evaluation results'
    )
    
    # Error handling
    error_message = models.TextField(
        blank=True,
        help_text='Error message if execution failed'
    )
    error_details = models.TextField(
        blank=True,
        help_text='Full error traceback for debugging'
    )
    
    # Data
    transformed_data = models.JSONField(
        default=dict,
        blank=True,
        help_text='Data after transformation pipeline'
    )
    original_data = models.JSONField(
        default=dict,
        blank=True,
        help_text='Original form data for debugging'
    )
    
    class Meta:
        db_table = 'database_action_logs'
        verbose_name = 'Database Action Log'
        verbose_name_plural = 'Database Action Logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['form_database_action', '-created_at']),
            models.Index(fields=['form_response', 'status']),
            models.Index(fields=['status', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.form_database_action} - {self.status} - {self.created_at}"


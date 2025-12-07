# =============================================================================
# Form Builder - Core Base Models
# Created: 2025-12-07
# Description: Abstract base models with common fields and functionality
# =============================================================================
"""
Abstract base models providing common fields and functionality.

All application models should inherit from these base classes.
"""

from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    """
    Abstract base model that provides self-updating created_at and updated_at fields.
    
    Attributes:
        created_at: Timestamp when the record was created.
        updated_at: Timestamp when the record was last updated.
    """
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text='Timestamp when this record was created'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text='Timestamp when this record was last updated'
    )
    
    class Meta:
        abstract = True
        ordering = ['-created_at']


class SoftDeleteModel(models.Model):
    """
    Abstract base model that provides soft delete functionality.
    
    Records are marked as deleted rather than being removed from the database.
    
    Attributes:
        is_deleted: Boolean flag indicating if the record is soft-deleted.
        deleted_at: Timestamp when the record was soft-deleted.
    """
    
    is_deleted = models.BooleanField(
        default=False,
        db_index=True,
        help_text='Flag indicating if this record is soft-deleted'
    )
    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Timestamp when this record was soft-deleted'
    )
    
    class Meta:
        abstract = True
    
    def soft_delete(self):
        """
        Mark the record as deleted without removing it from the database.
        
        @return: None
        """
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=['is_deleted', 'deleted_at', 'updated_at'])
    
    def restore(self):
        """
        Restore a soft-deleted record.
        
        @return: None
        """
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=['is_deleted', 'deleted_at', 'updated_at'])


class OrderedModel(models.Model):
    """
    Abstract base model that provides ordering functionality.
    
    Attributes:
        order_index: Integer field for manual ordering of records.
    """
    
    order_index = models.PositiveIntegerField(
        default=0,
        db_index=True,
        help_text='Index for manual ordering (lower values appear first)'
    )
    
    class Meta:
        abstract = True
        ordering = ['order_index']


class BaseModel(TimeStampedModel, SoftDeleteModel):
    """
    Standard base model combining timestamps and soft delete.
    
    Use this as the default base for most models in the application.
    """
    
    class Meta:
        abstract = True
        ordering = ['-created_at']

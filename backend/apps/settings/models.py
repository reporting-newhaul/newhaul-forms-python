# =============================================================================
# Form Builder - Settings Models
# Created: 2025-12-08
# Updated: 2026-01-08
# Changes:
# - Added default_from_name and default_from_email for notification defaults (2025-12-29)
# - Imported DefaultBackgroundImage model (2026-01-08)
# Description: System settings model for application configuration
# =============================================================================
"""
System settings model.

Provides a singleton model for storing application-wide configuration.
"""

from django.db import models
from django.core.cache import cache

# Import background images model
from .background_images import DefaultBackgroundImage

__all__ = ['SystemSettings', 'DefaultBackgroundImage']


class SystemSettings(models.Model):
    """
    System-wide settings for the application.
    
    This is a singleton model - only one instance should exist.
    Settings are cached for performance.
    
    Attributes:
        allow_public_registration: Whether users can self-register.
        site_name: Name of the application instance.
        site_description: Description for the instance.
        max_file_upload_size: Maximum file upload size in MB.
        allowed_file_types: Comma-separated list of allowed file extensions.
        session_timeout: Session timeout in minutes.
        require_email_verification: Whether to require email verification.
        updated_at: Last update timestamp.
    """
    
    # Registration settings
    allow_public_registration = models.BooleanField(
        default=False,
        help_text='Allow users to create accounts via the registration page'
    )
    require_email_verification = models.BooleanField(
        default=False,
        help_text='Require email verification for new registrations'
    )
    
    # Site settings
    site_name = models.CharField(
        max_length=255,
        default='Form Builder',
        help_text='Name of the application'
    )
    site_description = models.TextField(
        blank=True,
        default='Build and manage forms',
        help_text='Description of the application'
    )
    
    # File upload settings
    max_file_upload_size = models.IntegerField(
        default=10,
        help_text='Maximum file upload size in MB'
    )
    allowed_file_types = models.CharField(
        max_length=500,
        default='jpg,jpeg,png,gif,webp,pdf,mp4,webm,mov',
        help_text='Comma-separated list of allowed file extensions'
    )
    
    # Session settings
    session_timeout = models.IntegerField(
        default=1440,
        help_text='Session timeout in minutes (default: 24 hours)'
    )
    
    # Email notification defaults
    default_from_name = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Default sender name for notification emails'
    )
    default_from_email = models.EmailField(
        max_length=255,
        blank=True,
        default='',
        help_text='Default sender email for notifications (falls back to system EMAIL_HOST_USER)'
    )
    
    # Metadata
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'system_settings'
        verbose_name = 'System Settings'
        verbose_name_plural = 'System Settings'
    
    def __str__(self):
        """Return string representation."""
        return f"System Settings (updated: {self.updated_at})"
    
    def save(self, *args, **kwargs):
        """
        Save settings and clear cache.
        
        Ensures only one instance exists (singleton pattern).
        
        @param args: Positional arguments.
        @param kwargs: Keyword arguments.
        """
        # Ensure singleton - delete any other instances
        if not self.pk and SystemSettings.objects.exists():
            # Update existing instance instead of creating new one
            existing = SystemSettings.objects.first()
            self.pk = existing.pk
        
        super().save(*args, **kwargs)
        
        # Clear cache
        cache.delete('system_settings')
    
    @classmethod
    def get_settings(cls):
        """
        Get system settings (cached).
        
        @return: SystemSettings instance.
        """
        settings = cache.get('system_settings')
        
        if settings is None:
            settings, created = cls.objects.get_or_create(pk=1)
            cache.set('system_settings', settings, 3600)  # Cache for 1 hour
        
        return settings
    
    @classmethod
    def is_public_registration_enabled(cls):
        """
        Check if public registration is enabled.
        
        @return: True if public registration is allowed.
        """
        return cls.get_settings().allow_public_registration

# =============================================================================
# Form Builder - Settings Admin
# Created: 2025-12-08
# Description: Django admin configuration for system settings
# =============================================================================
"""Django admin configuration for SystemSettings model."""

from django.contrib import admin
from .models import SystemSettings


@admin.register(SystemSettings)
class SystemSettingsAdmin(admin.ModelAdmin):
    """
    Admin configuration for SystemSettings.
    
    Provides a simplified interface for managing system settings.
    """
    
    fieldsets = (
        ('Registration Settings', {
            'fields': ('allow_public_registration', 'require_email_verification'),
        }),
        ('Site Settings', {
            'fields': ('site_name', 'site_description'),
        }),
        ('File Upload Settings', {
            'fields': ('max_file_upload_size', 'allowed_file_types'),
        }),
        ('Session Settings', {
            'fields': ('session_timeout',),
        }),
        ('Metadata', {
            'fields': ('updated_at',),
            'classes': ('collapse',),
        }),
    )
    
    readonly_fields = ['updated_at']
    
    def has_add_permission(self, request):
        """
        Disable adding new settings (singleton).
        
        @param request: The HTTP request.
        @return: False to prevent adding multiple instances.
        """
        return not SystemSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        """
        Disable deleting settings.
        
        @param request: The HTTP request.
        @param obj: The object instance.
        @return: False to prevent deletion.
        """
        return False

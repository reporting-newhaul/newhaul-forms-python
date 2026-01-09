# =============================================================================
# Form Builder - Settings Admin
# Created: 2025-12-08
# Updated: 2026-01-08
# Changes:
# - Added DefaultBackgroundImage admin (2026-01-08)
# Description: Django admin configuration for system settings
# =============================================================================
"""Django admin configuration for SystemSettings and DefaultBackgroundImage models."""

from django.contrib import admin
from django.utils.html import format_html
from .models import SystemSettings, DefaultBackgroundImage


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


@admin.register(DefaultBackgroundImage)
class DefaultBackgroundImageAdmin(admin.ModelAdmin):
    """
    Admin configuration for DefaultBackgroundImage.
    
    Allows admins to manage the default background image library.
    """
    
    list_display = ['name', 'image_preview', 'is_active', 'sort_order', 'uploaded_by', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name']
    list_editable = ['is_active', 'sort_order']
    readonly_fields = ['image_preview', 'uploaded_by', 'created_at', 'updated_at']
    ordering = ['sort_order', 'name']
    
    fieldsets = (
        ('Image Information', {
            'fields': ('name', 'image', 'image_preview'),
        }),
        ('Settings', {
            'fields': ('is_active', 'sort_order'),
        }),
        ('Metadata', {
            'fields': ('uploaded_by', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    
    def image_preview(self, obj):
        """
        Display image preview in admin.
        
        @param obj: DefaultBackgroundImage instance.
        @return: HTML image tag.
        """
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width: 200px; max-height: 150px; border-radius: 8px;" />',
                obj.preview_url
            )
        return '-'
    image_preview.short_description = 'Preview'
    
    def save_model(self, request, obj, form, change):
        """
        Save model and set uploaded_by if creating new.
        
        @param request: The HTTP request.
        @param obj: The model instance.
        @param form: The model form.
        @param change: Boolean indicating if this is an update.
        """
        if not change:  # New object
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)

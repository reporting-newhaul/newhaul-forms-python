# =============================================================================
# Form Builder - Settings Admin
# Created: 2025-12-08
# Updated: 2026-02-10
# Changes:
# - Added EmailTemplate admin (2026-02-10)
# - Added DefaultBackgroundImage admin (2026-01-08)
# Description: Django admin configuration for system settings and email templates
# =============================================================================
"""Django admin configuration for SystemSettings, DefaultBackgroundImage, and EmailTemplate models."""

from django.contrib import admin
from django.utils.html import format_html
from .models import SystemSettings, DefaultBackgroundImage, EmailTemplate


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


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    """
    Admin configuration for EmailTemplate.
    
    Provides interface for managing email templates with form assignments.
    """
    
    list_display = ['name', 'is_active', 'is_default', 'form_count', 'created_by', 'created_at']
    list_filter = ['is_active', 'is_default', 'created_at']
    search_fields = ['name']
    list_editable = ['is_active', 'is_default']
    readonly_fields = ['created_by', 'created_at', 'updated_at']
    filter_horizontal = ['forms']
    ordering = ['-is_default', 'name']
    
    fieldsets = (
        ('Template Information', {
            'fields': ('name', 'subject_prefix', 'html_content'),
        }),
        ('Settings', {
            'fields': ('is_active', 'is_default'),
        }),
        ('Form Assignments', {
            'fields': ('forms',),
            'description': 'Select which forms can use this template. Leave empty for all forms.',
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    
    def form_count(self, obj):
        """
        Display the number of forms assigned to this template.
        
        @param obj: EmailTemplate instance.
        @return: Count string.
        """
        count = obj.forms.count()
        return f'{count} form(s)' if count else 'All (global)'
    form_count.short_description = 'Forms'
    
    def save_model(self, request, obj, form, change):
        """
        Save model and set created_by if creating new.
        
        @param request: The HTTP request.
        @param obj: The model instance.
        @param form: The model form.
        @param change: Boolean indicating if this is an update.
        """
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

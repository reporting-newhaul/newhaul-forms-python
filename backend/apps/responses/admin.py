# =============================================================================
# Form Builder - Response Admin
# Created: 2025-12-07
# Description: Django admin configuration for responses
# =============================================================================
"""
Admin configuration for response models.
"""

from django.contrib import admin
from .models import FormResponse, ResponseAnswer, FileUpload


class ResponseAnswerInline(admin.TabularInline):
    """Inline for viewing answers in response detail."""
    model = ResponseAnswer
    extra = 0
    readonly_fields = ['question', 'value', 'values', 'created_at']
    can_delete = False


class FileUploadInline(admin.TabularInline):
    """Inline for viewing files in response detail."""
    model = FileUpload
    extra = 0
    readonly_fields = ['original_filename', 'file_size', 'mime_type', 'created_at']
    can_delete = False


@admin.register(FormResponse)
class FormResponseAdmin(admin.ModelAdmin):
    """Admin for form responses."""
    
    list_display = [
        'id', 'form', 'respondent', 'status', 
        'submitted_at', 'created_at'
    ]
    list_filter = ['status', 'form', 'created_at', 'submitted_at']
    search_fields = ['form__title', 'respondent__email', 'ip_address']
    readonly_fields = [
        'resume_token', 'ip_address', 'user_agent', 
        'metadata', 'created_at', 'updated_at'
    ]
    inlines = [ResponseAnswerInline, FileUploadInline]
    
    fieldsets = (
        (None, {
            'fields': ('form', 'respondent', 'status')
        }),
        ('Submission Info', {
            'fields': ('submitted_at', 'resume_token')
        }),
        ('Client Info', {
            'fields': ('ip_address', 'user_agent', 'metadata'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ResponseAnswer)
class ResponseAnswerAdmin(admin.ModelAdmin):
    """Admin for response answers."""
    
    list_display = ['id', 'response', 'question', 'value', 'created_at']
    list_filter = ['response__form', 'question__type']
    search_fields = ['value', 'question__label']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(FileUpload)
class FileUploadAdmin(admin.ModelAdmin):
    """Admin for file uploads."""
    
    list_display = [
        'id', 'original_filename', 'file_size', 
        'mime_type', 'uploaded_by', 'created_at'
    ]
    list_filter = ['mime_type', 'created_at']
    search_fields = ['original_filename', 'uploaded_by__email']
    readonly_fields = [
        'stored_filename', 'file_path', 'checksum',
        'created_at', 'updated_at'
    ]

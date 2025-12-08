# =============================================================================
# Form Builder - Logic Admin
# Updated: 2025-12-07
# Description: Django admin configuration for logic rules
# =============================================================================
"""
Logic admin configuration.
"""

from django.contrib import admin
from .models import LogicRule


@admin.register(LogicRule)
class LogicRuleAdmin(admin.ModelAdmin):
    """Admin for LogicRule model."""
    
    list_display = ['form', 'name', 'action', 'is_active', 'priority', 'created_at']
    list_filter = ['action', 'is_active', 'combinator', 'form']
    search_fields = ['name', 'form__title']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        (None, {
            'fields': ('form', 'name', 'is_active', 'priority')
        }),
        ('Conditions', {
            'fields': ('combinator', 'conditions'),
        }),
        ('Action', {
            'fields': ('action', 'target_question', 'target_section', 'action_value'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'form', 'target_question', 'target_section'
        )

# =============================================================================
# Form Builder - Forms Admin
# Created: 2025-12-07
# Description: Django admin configuration for form models
# =============================================================================
"""Django admin configuration for form models."""

from django.contrib import admin
from .models import Form, FormSection, Question, QuestionOption, FormShare, FormVersion


class FormSectionInline(admin.TabularInline):
    """Inline admin for form sections."""
    model = FormSection
    extra = 0
    ordering = ['order_index']


class QuestionInline(admin.TabularInline):
    """Inline admin for questions."""
    model = Question
    extra = 0
    ordering = ['order_index']


class QuestionOptionInline(admin.TabularInline):
    """Inline admin for question options."""
    model = QuestionOption
    extra = 0
    ordering = ['order_index']


@admin.register(Form)
class FormAdmin(admin.ModelAdmin):
    """Admin configuration for Form model."""
    
    list_display = ['title', 'owner', 'mode', 'status', 'access_type', 'created_at']
    list_filter = ['status', 'mode', 'access_type', 'created_at']
    search_fields = ['title', 'description', 'owner__username']
    readonly_fields = ['slug', 'created_at', 'updated_at']
    inlines = [FormSectionInline]
    
    fieldsets = (
        (None, {'fields': ('title', 'slug', 'description', 'owner')}),
        ('Mode & Status', {'fields': ('mode', 'status', 'access_type')}),
        ('Scheduling', {'fields': ('start_date', 'end_date', 'submission_limit')}),
        ('Theme', {'fields': ('theme_config', 'welcome_screen', 'thank_you_screen')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(FormSection)
class FormSectionAdmin(admin.ModelAdmin):
    """Admin configuration for FormSection model."""
    
    list_display = ['title', 'form', 'mode', 'order_index', 'is_visible']
    list_filter = ['mode', 'is_visible']
    search_fields = ['title', 'form__title']
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    """Admin configuration for Question model."""
    
    list_display = ['label_short', 'type', 'section', 'required', 'order_index']
    list_filter = ['type', 'required', 'is_visible']
    search_fields = ['label', 'section__title', 'section__form__title']
    inlines = [QuestionOptionInline]
    
    def label_short(self, obj):
        """Return truncated label."""
        return obj.label[:50] + '...' if len(obj.label) > 50 else obj.label
    label_short.short_description = 'Label'


@admin.register(QuestionOption)
class QuestionOptionAdmin(admin.ModelAdmin):
    """Admin configuration for QuestionOption model."""
    
    list_display = ['label', 'value', 'question', 'order_index']
    search_fields = ['label', 'value', 'question__label']


@admin.register(FormShare)
class FormShareAdmin(admin.ModelAdmin):
    """Admin configuration for FormShare model."""
    
    list_display = ['form', 'user', 'permission', 'created_at']
    list_filter = ['permission', 'created_at']
    search_fields = ['form__title', 'user__username']


@admin.register(FormVersion)
class FormVersionAdmin(admin.ModelAdmin):
    """Admin configuration for FormVersion model."""
    
    list_display = ['form', 'version_number', 'created_by', 'description', 'created_at']
    list_filter = ['created_at']
    search_fields = ['form__title', 'description']
    readonly_fields = ['form', 'version_number', 'snapshot', 'created_at']

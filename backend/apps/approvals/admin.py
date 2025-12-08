# =============================================================================
# Form Builder - Approval Admin
# Updated: 2025-12-07
# Description: Django admin configuration for approval workflows
# =============================================================================
"""
Approval admin configuration.
"""

from django.contrib import admin
from .models import ApprovalWorkflow, ApprovalStep, ApprovalRequest, StepAction


class ApprovalStepInline(admin.TabularInline):
    model = ApprovalStep
    extra = 0
    ordering = ['order']


@admin.register(ApprovalWorkflow)
class ApprovalWorkflowAdmin(admin.ModelAdmin):
    list_display = ['form', 'name', 'is_active', 'step_count', 'created_at']
    list_filter = ['is_active']
    search_fields = ['form__title', 'name']
    inlines = [ApprovalStepInline]
    readonly_fields = ['created_at', 'updated_at']


@admin.register(ApprovalStep)
class ApprovalStepAdmin(admin.ModelAdmin):
    list_display = ['workflow', 'order', 'name', 'approver_type', 'timeout_hours']
    list_filter = ['approver_type', 'can_reject']
    search_fields = ['name', 'workflow__form__title']
    ordering = ['workflow', 'order']


class StepActionInline(admin.TabularInline):
    model = StepAction
    extra = 0
    readonly_fields = ['step', 'approver', 'status', 'comment', 'acted_at']
    can_delete = False


@admin.register(ApprovalRequest)
class ApprovalRequestAdmin(admin.ModelAdmin):
    list_display = ['id', 'workflow', 'current_step', 'status', 'started_at', 'completed_at']
    list_filter = ['status']
    search_fields = ['workflow__form__title']
    inlines = [StepActionInline]
    readonly_fields = ['response', 'workflow', 'started_at', 'completed_at', 'created_at', 'updated_at']


@admin.register(StepAction)
class StepActionAdmin(admin.ModelAdmin):
    list_display = ['approval_request', 'step', 'approver', 'status', 'acted_at']
    list_filter = ['status']
    readonly_fields = ['approval_request', 'step', 'created_at', 'updated_at']

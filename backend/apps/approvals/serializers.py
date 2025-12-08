# =============================================================================
# Form Builder - Approval Serializers
# Updated: 2025-12-07
# Description: Serializers for approval workflow management
# =============================================================================
"""
Serializers for approval workflows, steps, and requests.
"""

from rest_framework import serializers
from apps.users.serializers import UserMinimalSerializer
from .models import (
    ApprovalWorkflow, ApprovalStep, ApprovalRequest, StepAction,
    ApprovalStatus, ApproverType
)


class ApprovalStepSerializer(serializers.ModelSerializer):
    """Serializer for approval steps."""
    
    approver_type_display = serializers.CharField(source='get_approver_type_display', read_only=True)
    approver_count = serializers.SerializerMethodField()
    
    class Meta:
        model = ApprovalStep
        fields = [
            'id', 'order', 'name', 'description',
            'approver_type', 'approver_type_display',
            'approvers', 'role', 'approver_count',
            'timeout_hours', 'can_reject', 'rejection_returns_to',
            'require_comment', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_approver_count(self, obj):
        return obj.get_approvers().count()


class ApprovalStepCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating approval steps."""
    
    class Meta:
        model = ApprovalStep
        fields = [
            'order', 'name', 'description',
            'approver_type', 'approvers', 'role',
            'timeout_hours', 'can_reject', 'rejection_returns_to',
            'require_comment'
        ]
    
    def validate(self, data):
        """Validate approver configuration."""
        approver_type = data.get('approver_type', ApproverType.USER)
        
        if approver_type == ApproverType.USER:
            if not data.get('approvers'):
                raise serializers.ValidationError({
                    'approvers': 'At least one approver is required for user-based approval'
                })
        
        elif approver_type == ApproverType.ROLE:
            if not data.get('role'):
                raise serializers.ValidationError({
                    'role': 'Role is required for role-based approval'
                })
        
        return data


class ApprovalWorkflowSerializer(serializers.ModelSerializer):
    """Serializer for approval workflows."""
    
    steps = ApprovalStepSerializer(many=True, read_only=True)
    step_count = serializers.IntegerField(read_only=True)
    form_title = serializers.CharField(source='form.title', read_only=True)
    
    class Meta:
        model = ApprovalWorkflow
        fields = [
            'id', 'form', 'form_title', 'name', 'is_active',
            'require_all_steps', 'allow_self_approval',
            'notify_on_submit', 'notify_on_complete',
            'step_count', 'steps',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'form', 'created_at', 'updated_at']


class ApprovalWorkflowCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating workflows."""
    
    steps = ApprovalStepCreateSerializer(many=True, required=False)
    
    class Meta:
        model = ApprovalWorkflow
        fields = [
            'name', 'is_active', 'require_all_steps',
            'allow_self_approval', 'notify_on_submit',
            'notify_on_complete', 'steps'
        ]
    
    def create(self, validated_data):
        steps_data = validated_data.pop('steps', [])
        workflow = ApprovalWorkflow.objects.create(**validated_data)
        
        for i, step_data in enumerate(steps_data, 1):
            step_data['order'] = i
            ApprovalStep.objects.create(workflow=workflow, **step_data)
        
        return workflow
    
    def update(self, instance, validated_data):
        steps_data = validated_data.pop('steps', None)
        
        # Update workflow fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update steps if provided
        if steps_data is not None:
            # Delete existing steps and recreate
            instance.steps.all().delete()
            for i, step_data in enumerate(steps_data, 1):
                step_data['order'] = i
                ApprovalStep.objects.create(workflow=instance, **step_data)
        
        return instance


class StepActionSerializer(serializers.ModelSerializer):
    """Serializer for step actions."""
    
    approver = UserMinimalSerializer(read_only=True)
    step_name = serializers.CharField(source='step.name', read_only=True)
    step_order = serializers.IntegerField(source='step.order', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = StepAction
        fields = [
            'id', 'step', 'step_name', 'step_order',
            'approver', 'status', 'status_display',
            'comment', 'acted_at', 'created_at'
        ]


class ApprovalRequestSerializer(serializers.ModelSerializer):
    """Serializer for approval requests."""
    
    workflow_name = serializers.CharField(source='workflow.name', read_only=True)
    form_title = serializers.CharField(source='workflow.form.title', read_only=True)
    current_step_name = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    step_actions = StepActionSerializer(many=True, read_only=True)
    final_approver = UserMinimalSerializer(read_only=True)
    respondent = UserMinimalSerializer(source='response.respondent', read_only=True)
    
    class Meta:
        model = ApprovalRequest
        fields = [
            'id', 'response', 'workflow', 'workflow_name', 'form_title',
            'current_step', 'current_step_name',
            'status', 'status_display',
            'started_at', 'completed_at',
            'final_approver', 'final_comment',
            'respondent', 'step_actions',
            'created_at', 'updated_at'
        ]
    
    def get_current_step_name(self, obj):
        step = obj.current_step_obj
        return step.name if step else None


class ApprovalRequestListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing approval requests."""
    
    form_title = serializers.CharField(source='workflow.form.title', read_only=True)
    current_step_name = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    respondent_email = serializers.CharField(source='response.respondent.email', read_only=True)
    
    class Meta:
        model = ApprovalRequest
        fields = [
            'id', 'response', 'form_title',
            'current_step', 'current_step_name',
            'status', 'status_display',
            'started_at', 'respondent_email'
        ]
    
    def get_current_step_name(self, obj):
        step = obj.current_step_obj
        return step.name if step else None


class ApproveRejectSerializer(serializers.Serializer):
    """Serializer for approve/reject actions."""
    
    comment = serializers.CharField(required=False, allow_blank=True, default='')
    
    def validate(self, data):
        step_action = self.context.get('step_action')
        if step_action and step_action.step.require_comment and not data.get('comment'):
            raise serializers.ValidationError({
                'comment': 'Comment is required for this step'
            })
        return data

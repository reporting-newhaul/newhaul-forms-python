# =============================================================================
# Form Builder - Logic Serializers
# Updated: 2025-12-07
# Description: Serializers for logic rule CRUD
# =============================================================================
"""
Logic serializers for API endpoints.
"""

from rest_framework import serializers
from .models import LogicRule, LogicOperator, LogicAction, LogicCombinator


class ConditionSerializer(serializers.Serializer):
    """Serializer for a single condition in a logic rule."""
    
    question_id = serializers.IntegerField(help_text='ID of the question to check')
    operator = serializers.ChoiceField(
        choices=[(op.value, op.label) for op in LogicOperator],
        help_text='Comparison operator'
    )
    value = serializers.JSONField(
        required=False,
        allow_null=True,
        help_text='Value to compare against'
    )


class LogicRuleSerializer(serializers.ModelSerializer):
    """Full serializer for logic rule details."""
    
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    combinator_display = serializers.CharField(source='get_combinator_display', read_only=True)
    target_question_label = serializers.CharField(
        source='target_question.label', 
        read_only=True,
        allow_null=True
    )
    target_section_title = serializers.CharField(
        source='target_section.title',
        read_only=True,
        allow_null=True
    )
    
    class Meta:
        model = LogicRule
        fields = [
            'id', 'name', 'is_active', 'priority',
            'combinator', 'combinator_display', 'conditions',
            'action', 'action_display',
            'target_question', 'target_question_label',
            'target_section', 'target_section_title',
            'action_value',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class LogicRuleCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating logic rules."""
    
    conditions = serializers.JSONField(
        help_text='Array of condition objects'
    )
    
    class Meta:
        model = LogicRule
        fields = [
            'name', 'is_active', 'priority',
            'combinator', 'conditions',
            'action', 'target_question', 'target_section',
            'action_value'
        ]
    
    def validate_conditions(self, value):
        """Validate conditions array structure."""
        if not isinstance(value, list):
            raise serializers.ValidationError('Conditions must be a list')
        
        valid_operators = [op.value for op in LogicOperator]
        
        for i, condition in enumerate(value):
            if not isinstance(condition, dict):
                raise serializers.ValidationError(f'Condition {i} must be an object')
            
            if 'question_id' not in condition:
                raise serializers.ValidationError(f'Condition {i} missing question_id')
            
            if 'operator' not in condition:
                raise serializers.ValidationError(f'Condition {i} missing operator')
            
            if condition['operator'] not in valid_operators:
                raise serializers.ValidationError(
                    f'Condition {i} has invalid operator: {condition["operator"]}'
                )
        
        return value
    
    def validate(self, data):
        """Validate action has appropriate target."""
        action = data.get('action')
        target_question = data.get('target_question')
        target_section = data.get('target_section')
        
        # Actions that need a question target
        question_actions = [
            LogicAction.SHOW, LogicAction.HIDE,
            LogicAction.REQUIRE, LogicAction.UNREQUIRE,
            LogicAction.SKIP, LogicAction.SET_VALUE
        ]
        
        if action in [a.value for a in question_actions]:
            if not target_question:
                raise serializers.ValidationError({
                    'target_question': f'A target question is required for {action} action'
                })
        
        if action == LogicAction.JUMP_TO:
            if not target_section:
                raise serializers.ValidationError({
                    'target_section': 'A target section is required for jump_to action'
                })
        
        return data


class LogicRuleListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing rules."""
    
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    condition_count = serializers.SerializerMethodField()
    
    class Meta:
        model = LogicRule
        fields = [
            'id', 'name', 'is_active', 'priority',
            'action', 'action_display', 'condition_count'
        ]
    
    def get_condition_count(self, obj):
        return len(obj.conditions) if obj.conditions else 0


class LogicEvaluateSerializer(serializers.Serializer):
    """Serializer for logic evaluation request."""
    
    answers = serializers.DictField(
        child=serializers.JSONField(),
        help_text='Dict mapping question_id to answer value'
    )


class LogicResultSerializer(serializers.Serializer):
    """Serializer for logic evaluation result."""
    
    hidden_questions = serializers.ListField(child=serializers.IntegerField())
    shown_questions = serializers.ListField(child=serializers.IntegerField())
    required_questions = serializers.ListField(child=serializers.IntegerField())
    optional_questions = serializers.ListField(child=serializers.IntegerField())
    skip_questions = serializers.ListField(child=serializers.IntegerField())
    jump_to_section = serializers.IntegerField(allow_null=True)
    set_values = serializers.DictField()

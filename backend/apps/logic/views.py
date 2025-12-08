# =============================================================================
# Form Builder - Logic Views
# Updated: 2025-12-07
# Description: API views for logic rule management
# =============================================================================
"""
Logic API views.

Endpoints:
- GET    /api/forms/{form_id}/rules/           - List form's logic rules
- POST   /api/forms/{form_id}/rules/           - Create logic rule
- GET    /api/forms/{form_id}/rules/{id}/      - Get rule details
- PUT    /api/forms/{form_id}/rules/{id}/      - Update rule
- DELETE /api/forms/{form_id}/rules/{id}/      - Delete rule
- POST   /api/forms/{form_id}/rules/evaluate/  - Evaluate rules with answers
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import get_object_or_404
from django.db.models import Max

from apps.core.mixins import SuccessResponseMixin
from apps.core.permissions import IsDesigner
from apps.forms.models import Form
from .models import LogicRule, evaluate_rules_for_form
from .serializers import (
    LogicRuleSerializer,
    LogicRuleCreateSerializer,
    LogicRuleListSerializer,
    LogicEvaluateSerializer,
    LogicResultSerializer
)


class LogicRuleViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for LogicRule management.
    
    Nested under forms: /api/forms/{form_id}/rules/
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    
    def get_queryset(self):
        """Return rules for the specified form."""
        form_pk = self.kwargs.get('form_pk')
        if form_pk:
            return LogicRule.objects.filter(form_id=form_pk).select_related(
                'target_question', 'target_section'
            )
        return LogicRule.objects.none()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'list':
            return LogicRuleListSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return LogicRuleCreateSerializer
        if self.action == 'evaluate':
            return LogicEvaluateSerializer
        return LogicRuleSerializer
    
    def list(self, request, form_pk=None):
        """List all logic rules for a form."""
        queryset = self.get_queryset().order_by('priority')
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request, form_pk=None):
        """Create a new logic rule."""
        form = get_object_or_404(Form, pk=form_pk)
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Auto-assign priority if not provided
        if 'priority' not in serializer.validated_data:
            max_priority = form.logic_rules.aggregate(
                max_priority=Max('priority')
            )['max_priority']
            serializer.validated_data['priority'] = (max_priority or 0) + 1
        
        rule = serializer.save(form=form)
        
        return self.created_response(
            data=LogicRuleSerializer(rule).data,
            message='Logic rule created successfully.'
        )
    
    def retrieve(self, request, pk=None, form_pk=None):
        """Get logic rule details."""
        rule = self.get_object()
        serializer = LogicRuleSerializer(rule)
        return self.success_response(data=serializer.data)
    
    def update(self, request, pk=None, form_pk=None, partial=False):
        """Update a logic rule."""
        rule = self.get_object()
        serializer = self.get_serializer(rule, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=LogicRuleSerializer(rule).data,
            message='Logic rule updated successfully.'
        )
    
    def destroy(self, request, pk=None, form_pk=None):
        """Delete a logic rule."""
        rule = self.get_object()
        rule.delete()
        return self.no_content_response()
    
    @action(detail=False, methods=['post'])
    def evaluate(self, request, form_pk=None):
        """
        Evaluate all logic rules for a form with given answers.
        
        Used by frontend for real-time logic evaluation.
        """
        form = get_object_or_404(Form, pk=form_pk)
        
        serializer = LogicEvaluateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        answers = serializer.validated_data['answers']
        result = evaluate_rules_for_form(form, answers)
        
        return self.success_response(data=result)
    
    @action(detail=False, methods=['post'])
    def reorder(self, request, form_pk=None):
        """
        Reorder logic rules.
        
        Request body: { "rule_ids": [3, 1, 2] }
        """
        rule_ids = request.data.get('rule_ids', [])
        
        if not rule_ids:
            return self.error_response(
                message='rule_ids is required',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        for priority, rule_id in enumerate(rule_ids):
            LogicRule.objects.filter(
                id=rule_id,
                form_id=form_pk
            ).update(priority=priority)
        
        return self.success_response(message='Rules reordered successfully.')
    
    @action(detail=True, methods=['post'])
    def duplicate(self, request, pk=None, form_pk=None):
        """
        Duplicate a logic rule.
        """
        rule = self.get_object()
        
        # Create copy
        new_rule = LogicRule.objects.create(
            form=rule.form,
            name=f"{rule.name} (Copy)" if rule.name else "Copy",
            is_active=rule.is_active,
            priority=rule.priority + 1,
            combinator=rule.combinator,
            conditions=rule.conditions,
            action=rule.action,
            target_question=rule.target_question,
            target_section=rule.target_section,
            action_value=rule.action_value
        )
        
        return self.created_response(
            data=LogicRuleSerializer(new_rule).data,
            message='Logic rule duplicated successfully.'
        )


from rest_framework.views import APIView

class PublicLogicEvaluateView(SuccessResponseMixin, APIView):
    """
    Public endpoint for evaluating logic rules.
    
    Used by public form renderer for real-time logic evaluation.
    """
    
    permission_classes = [AllowAny]
    
    def post(self, request, form_id):
        """Evaluate logic rules for a published form."""
        form = get_object_or_404(Form, pk=form_id, status='published')
        
        answers = request.data.get('answers', {})
        result = evaluate_rules_for_form(form, answers)
        
        return self.success_response(data=result)

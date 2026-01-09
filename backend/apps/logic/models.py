# =============================================================================
# Form Builder - Logic Models
# Updated: 2025-12-27
# Changes:
# - Added SHOW_SECTION and HIDE_SECTION logic actions for section visibility
# - evaluate_rules_for_form now returns hidden_sections and shown_sections
# - Changed JUMP_TO action from "Jump to Section" to "Jump to Question"
# - evaluate_rules_for_form now returns jump_to_question instead of jump_to_section
# Description: Models for conditional logic rules (show/hide, require, jump)
# =============================================================================
"""
Logic models for form conditional behavior.

Supports:
- Show/hide questions based on other answers
- Conditionally require fields
- Jump to specific sections
- Skip questions based on conditions
"""

from django.db import models
from apps.core.models import TimeStampedModel


class LogicOperator(models.TextChoices):
    """Comparison operators for conditions."""
    EQUALS = 'equals', 'Equals'
    NOT_EQUALS = 'not_equals', 'Not Equals'
    CONTAINS = 'contains', 'Contains'
    NOT_CONTAINS = 'not_contains', 'Does Not Contain'
    GREATER_THAN = 'greater_than', 'Greater Than'
    LESS_THAN = 'less_than', 'Less Than'
    GREATER_OR_EQUAL = 'greater_or_equal', 'Greater Than or Equal'
    LESS_OR_EQUAL = 'less_or_equal', 'Less Than or Equal'
    IS_EMPTY = 'is_empty', 'Is Empty'
    IS_NOT_EMPTY = 'is_not_empty', 'Is Not Empty'
    STARTS_WITH = 'starts_with', 'Starts With'
    ENDS_WITH = 'ends_with', 'Ends With'
    IN_LIST = 'in_list', 'In List'
    NOT_IN_LIST = 'not_in_list', 'Not In List'


class LogicAction(models.TextChoices):
    """Actions to perform when conditions are met."""
    SHOW = 'show', 'Show Question'
    HIDE = 'hide', 'Hide Question'
    SHOW_SECTION = 'show_section', 'Show Section'
    HIDE_SECTION = 'hide_section', 'Hide Section'
    REQUIRE = 'require', 'Make Required'
    UNREQUIRE = 'unrequire', 'Make Optional'
    JUMP_TO = 'jump_to', 'Jump to Question'
    SKIP = 'skip', 'Skip Question'
    SET_VALUE = 'set_value', 'Set Value'


class LogicCombinator(models.TextChoices):
    """How to combine multiple conditions."""
    AND = 'and', 'All conditions must be true (AND)'
    OR = 'or', 'Any condition must be true (OR)'


class LogicRule(TimeStampedModel):
    """
    A conditional logic rule for a form.
    
    Rules consist of:
    - One or more conditions (stored as JSON)
    - An action to perform when conditions are met
    - A target (question or section) for the action
    
    Attributes:
        form: The form this rule belongs to
        name: Human-readable name for the rule
        is_active: Whether the rule is enabled
        priority: Order of rule evaluation (lower = first)
        combinator: How to combine multiple conditions (AND/OR)
        conditions: JSON array of condition objects
        action: What to do when conditions are met
        target_question: Question affected by the action
        target_section: Section affected by the action (for jump_to)
        action_value: Additional value for the action (e.g., value to set)
    
    Condition JSON structure:
    [
        {
            "question_id": 123,
            "operator": "equals",
            "value": "Yes"
        },
        {
            "question_id": 456,
            "operator": "greater_than",
            "value": 18
        }
    ]
    """
    
    form = models.ForeignKey(
        'forms.Form',
        on_delete=models.CASCADE,
        related_name='logic_rules',
        help_text='Form this rule belongs to'
    )
    name = models.CharField(
        max_length=255,
        blank=True,
        help_text='Name/description of this rule'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this rule is enabled'
    )
    priority = models.PositiveIntegerField(
        default=0,
        help_text='Evaluation order (lower = first)'
    )
    
    # Conditions
    combinator = models.CharField(
        max_length=10,
        choices=LogicCombinator.choices,
        default=LogicCombinator.AND,
        help_text='How to combine multiple conditions'
    )
    conditions = models.JSONField(
        default=list,
        help_text='Array of condition objects'
    )
    
    # Action
    action = models.CharField(
        max_length=20,
        choices=LogicAction.choices,
        help_text='Action to perform when conditions are met'
    )
    target_question = models.ForeignKey(
        'forms.Question',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='logic_rules_targeted',
        help_text='Question affected by this rule'
    )
    target_section = models.ForeignKey(
        'forms.FormSection',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='logic_rules_targeted',
        help_text='Section to jump to (for jump_to action)'
    )
    action_value = models.JSONField(
        default=dict,
        blank=True,
        help_text='Additional value for the action'
    )
    
    class Meta:
        db_table = 'logic_rules'
        ordering = ['form', 'priority']
        indexes = [
            models.Index(fields=['form', 'is_active']),
            models.Index(fields=['target_question']),
        ]
    
    def __str__(self):
        return f"{self.form.title} - {self.name or self.get_action_display()}"
    
    def evaluate(self, answers: dict) -> bool:
        """
        Evaluate whether this rule's conditions are met.
        
        Args:
            answers: Dict mapping question_id to answer value
            
        Returns:
            True if conditions are met, False otherwise
        """
        if not self.conditions:
            return True
        
        results = []
        for condition in self.conditions:
            question_id = condition.get('question_id')
            operator = condition.get('operator')
            expected_value = condition.get('value')
            
            actual_value = answers.get(question_id) or answers.get(str(question_id))
            
            result = self._evaluate_condition(actual_value, operator, expected_value)
            results.append(result)
        
        if self.combinator == LogicCombinator.AND:
            return all(results)
        else:  # OR
            return any(results)
    
    def _evaluate_condition(self, actual, operator: str, expected) -> bool:
        """
        Evaluate a single condition.
        
        Args:
            actual: Actual answer value
            operator: Comparison operator
            expected: Expected value to compare against
            
        Returns:
            True if condition is met
        """
        # Handle empty checks first
        if operator == LogicOperator.IS_EMPTY:
            return actual is None or actual == '' or (isinstance(actual, list) and len(actual) == 0)
        
        if operator == LogicOperator.IS_NOT_EMPTY:
            return actual is not None and actual != '' and not (isinstance(actual, list) and len(actual) == 0)
        
        # Normalize values for comparison
        actual_str = str(actual).lower() if actual is not None else ''
        expected_str = str(expected).lower() if expected is not None else ''
        
        # String comparisons
        if operator == LogicOperator.EQUALS:
            return actual_str == expected_str
        
        if operator == LogicOperator.NOT_EQUALS:
            return actual_str != expected_str
        
        if operator == LogicOperator.CONTAINS:
            return expected_str in actual_str
        
        if operator == LogicOperator.NOT_CONTAINS:
            return expected_str not in actual_str
        
        if operator == LogicOperator.STARTS_WITH:
            return actual_str.startswith(expected_str)
        
        if operator == LogicOperator.ENDS_WITH:
            return actual_str.endswith(expected_str)
        
        # Numeric comparisons
        try:
            actual_num = float(actual) if actual else 0
            expected_num = float(expected) if expected else 0
            
            if operator == LogicOperator.GREATER_THAN:
                return actual_num > expected_num
            
            if operator == LogicOperator.LESS_THAN:
                return actual_num < expected_num
            
            if operator == LogicOperator.GREATER_OR_EQUAL:
                return actual_num >= expected_num
            
            if operator == LogicOperator.LESS_OR_EQUAL:
                return actual_num <= expected_num
                
        except (ValueError, TypeError):
            pass
        
        # List comparisons
        if operator == LogicOperator.IN_LIST:
            expected_list = expected if isinstance(expected, list) else [expected]
            expected_list_lower = [str(v).lower() for v in expected_list]
            
            if isinstance(actual, list):
                actual_list_lower = [str(v).lower() for v in actual]
                return any(v in expected_list_lower for v in actual_list_lower)
            return actual_str in expected_list_lower
        
        if operator == LogicOperator.NOT_IN_LIST:
            expected_list = expected if isinstance(expected, list) else [expected]
            expected_list_lower = [str(v).lower() for v in expected_list]
            
            if isinstance(actual, list):
                actual_list_lower = [str(v).lower() for v in actual]
                return not any(v in expected_list_lower for v in actual_list_lower)
            return actual_str not in expected_list_lower
        
        return False


def evaluate_rules_for_form(form, answers: dict) -> dict:
    """
    Evaluate all logic rules for a form.
    
    Args:
        form: Form instance
        answers: Dict mapping question_id to answer value
        
    Returns:
        Dict with:
            - hidden_questions: List of question IDs to hide
            - required_questions: List of question IDs that became required
            - jump_to_question: Question ID to jump to (or None)
    """
    result = {
        'hidden_questions': [],
        'shown_questions': [],
        'hidden_sections': [],
        'shown_sections': [],
        'required_questions': [],
        'optional_questions': [],
        'skip_questions': [],
        'jump_to_question': None,
        'set_values': {}
    }
    
    rules = LogicRule.objects.filter(
        form=form,
        is_active=True
    ).select_related('target_question', 'target_section').order_by('priority')
    
    for rule in rules:
        if rule.evaluate(answers):
            if rule.action == LogicAction.HIDE and rule.target_question:
                result['hidden_questions'].append(rule.target_question.id)
            
            elif rule.action == LogicAction.SHOW and rule.target_question:
                result['shown_questions'].append(rule.target_question.id)
            
            elif rule.action == LogicAction.HIDE_SECTION and rule.target_section:
                result['hidden_sections'].append(rule.target_section.id)
            
            elif rule.action == LogicAction.SHOW_SECTION and rule.target_section:
                result['shown_sections'].append(rule.target_section.id)
            
            elif rule.action == LogicAction.REQUIRE and rule.target_question:
                result['required_questions'].append(rule.target_question.id)
            
            elif rule.action == LogicAction.UNREQUIRE and rule.target_question:
                result['optional_questions'].append(rule.target_question.id)
            
            elif rule.action == LogicAction.SKIP and rule.target_question:
                result['skip_questions'].append(rule.target_question.id)
            
            elif rule.action == LogicAction.JUMP_TO and rule.target_question:
                result['jump_to_question'] = rule.target_question.id
            
            elif rule.action == LogicAction.SET_VALUE and rule.target_question:
                result['set_values'][rule.target_question.id] = rule.action_value.get('value')
    
    return result

# =============================================================================
# Form Builder - Conditional Execution Engine
# Created: 2026-01-07
# Description: Condition evaluation for database actions (15+ operators)
# =============================================================================
"""
Conditional execution engine for database actions.

Supports 15+ operators across categories:
- Equality (equals, not_equals)
- String operations (contains, starts_with, ends_with)
- Empty checks (is_empty, is_not_empty)
- Numeric comparisons (greater_than, less_than, etc.)
- List operations (in_list, not_in_list)
- Advanced (regex_match)

Logic operators: AND, OR

Usage:
    from apps.database_actions.conditions import evaluate_condition, evaluate_conditions
    
    # Single condition
    result = evaluate_condition(
        {"form_field": "age", "operator": "greater_than", "value": 18},
        {"age": 25}
    )
    
    # Multiple conditions with AND/OR
    result = evaluate_conditions(
        [
            {"form_field": "plan", "operator": "equals", "value": "premium"},
            {"form_field": "age", "operator": "greater_or_equal", "value": 18}
        ],
        {"plan": "premium", "age": 25},
        logic="AND"
    )
"""

import re
from typing import Any, Dict, List, Optional


class ConditionError(Exception):
    """Raised when condition evaluation fails."""
    pass


# =============================================================================
# CONDITION OPERATORS
# =============================================================================

def operator_equals(field_value: Any, condition_value: Any) -> bool:
    """
    Check if values are equal (case-insensitive for strings).
    
    @param field_value: Value from form data.
    @param condition_value: Value to compare against.
    @return: True if equal.
    """
    # Handle None
    if field_value is None:
        return condition_value is None
    
    # Case-insensitive string comparison
    if isinstance(field_value, str) and isinstance(condition_value, str):
        return field_value.lower() == condition_value.lower()
    
    return field_value == condition_value


def operator_not_equals(field_value: Any, condition_value: Any) -> bool:
    """
    Check if values are not equal.
    
    @param field_value: Value from form data.
    @param condition_value: Value to compare against.
    @return: True if not equal.
    """
    return not operator_equals(field_value, condition_value)


def operator_contains(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field value contains substring (case-insensitive).
    
    @param field_value: Value from form data.
    @param condition_value: Substring to search for.
    @return: True if contains.
    """
    if field_value is None:
        return False
    
    field_str = str(field_value).lower()
    search_str = str(condition_value).lower()
    return search_str in field_str


def operator_not_contains(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field value does not contain substring.
    
    @param field_value: Value from form data.
    @param condition_value: Substring to search for.
    @return: True if does not contain.
    """
    return not operator_contains(field_value, condition_value)


def operator_starts_with(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field value starts with prefix (case-insensitive).
    
    @param field_value: Value from form data.
    @param condition_value: Prefix to check.
    @return: True if starts with.
    """
    if field_value is None:
        return False
    
    field_str = str(field_value).lower()
    prefix = str(condition_value).lower()
    return field_str.startswith(prefix)


def operator_ends_with(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field value ends with suffix (case-insensitive).
    
    @param field_value: Value from form data.
    @param condition_value: Suffix to check.
    @return: True if ends with.
    """
    if field_value is None:
        return False
    
    field_str = str(field_value).lower()
    suffix = str(condition_value).lower()
    return field_str.endswith(suffix)


def operator_is_empty(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field is empty (None, empty string, or empty list).
    
    @param field_value: Value from form data.
    @param condition_value: Unused (for consistency).
    @return: True if empty.
    """
    if field_value is None:
        return True
    
    if isinstance(field_value, str) and field_value.strip() == '':
        return True
    
    if isinstance(field_value, (list, dict)) and len(field_value) == 0:
        return True
    
    return False


def operator_is_not_empty(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field has a value.
    
    @param field_value: Value from form data.
    @param condition_value: Unused (for consistency).
    @return: True if not empty.
    """
    return not operator_is_empty(field_value, condition_value)


def operator_greater_than(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field value is greater than condition value (numeric).
    
    @param field_value: Value from form data.
    @param condition_value: Value to compare against.
    @return: True if greater than.
    @raises ConditionError: If values are not numeric.
    """
    try:
        field_num = float(field_value) if field_value is not None else 0
        condition_num = float(condition_value)
        return field_num > condition_num
    except (ValueError, TypeError) as e:
        raise ConditionError(f"greater_than requires numeric values: {e}")


def operator_less_than(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field value is less than condition value (numeric).
    
    @param field_value: Value from form data.
    @param condition_value: Value to compare against.
    @return: True if less than.
    @raises ConditionError: If values are not numeric.
    """
    try:
        field_num = float(field_value) if field_value is not None else 0
        condition_num = float(condition_value)
        return field_num < condition_num
    except (ValueError, TypeError) as e:
        raise ConditionError(f"less_than requires numeric values: {e}")


def operator_greater_or_equal(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field value is greater than or equal to condition value.
    
    @param field_value: Value from form data.
    @param condition_value: Value to compare against.
    @return: True if greater than or equal.
    @raises ConditionError: If values are not numeric.
    """
    try:
        field_num = float(field_value) if field_value is not None else 0
        condition_num = float(condition_value)
        return field_num >= condition_num
    except (ValueError, TypeError) as e:
        raise ConditionError(f"greater_or_equal requires numeric values: {e}")


def operator_less_or_equal(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field value is less than or equal to condition value.
    
    @param field_value: Value from form data.
    @param condition_value: Value to compare against.
    @return: True if less than or equal.
    @raises ConditionError: If values are not numeric.
    """
    try:
        field_num = float(field_value) if field_value is not None else 0
        condition_num = float(condition_value)
        return field_num <= condition_num
    except (ValueError, TypeError) as e:
        raise ConditionError(f"less_or_equal requires numeric values: {e}")


def operator_in_list(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field value is in a list of values (case-insensitive).
    
    @param field_value: Value from form data.
    @param condition_value: List of values to check against.
    @return: True if in list.
    """
    if not isinstance(condition_value, list):
        condition_value = [condition_value]
    
    # Case-insensitive comparison for strings
    if isinstance(field_value, str):
        field_lower = field_value.lower()
        return any(
            field_lower == str(v).lower()
            for v in condition_value
        )
    
    return field_value in condition_value


def operator_not_in_list(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field value is not in a list of values.
    
    @param field_value: Value from form data.
    @param condition_value: List of values to check against.
    @return: True if not in list.
    """
    return not operator_in_list(field_value, condition_value)


def operator_regex_match(field_value: Any, condition_value: Any) -> bool:
    """
    Check if field value matches regex pattern.
    
    @param field_value: Value from form data.
    @param condition_value: Regex pattern.
    @return: True if matches.
    @raises ConditionError: If regex pattern is invalid.
    """
    if field_value is None:
        return False
    
    try:
        pattern = str(condition_value)
        text = str(field_value)
        return bool(re.search(pattern, text, re.IGNORECASE))
    except re.error as e:
        raise ConditionError(f"Invalid regex pattern '{condition_value}': {e}")


# =============================================================================
# OPERATOR REGISTRY
# =============================================================================

OPERATORS = {
    # Equality
    'equals': operator_equals,
    'not_equals': operator_not_equals,
    
    # String operations
    'contains': operator_contains,
    'not_contains': operator_not_contains,
    'starts_with': operator_starts_with,
    'ends_with': operator_ends_with,
    
    # Empty checks
    'is_empty': operator_is_empty,
    'is_not_empty': operator_is_not_empty,
    
    # Numeric comparisons
    'greater_than': operator_greater_than,
    'less_than': operator_less_than,
    'greater_or_equal': operator_greater_or_equal,
    'less_or_equal': operator_less_or_equal,
    
    # List operations
    'in_list': operator_in_list,
    'not_in_list': operator_not_in_list,
    
    # Advanced
    'regex_match': operator_regex_match,
}


# =============================================================================
# CONDITION EVALUATION
# =============================================================================

def evaluate_condition(condition: Dict, form_data: Dict) -> Dict:
    """
    Evaluate a single condition against form data.
    
    @param condition: Condition config with 'form_field', 'operator', 'value'.
    @param form_data: Form submission data.
    @return: Dict with 'result' (bool), 'condition', 'field_value', 'reason'.
    @raises ConditionError: If condition is invalid.
    """
    # Validate condition structure
    if 'form_field' not in condition:
        raise ConditionError("Condition must have 'form_field'")
    
    if 'operator' not in condition:
        raise ConditionError("Condition must have 'operator'")
    
    form_field = condition['form_field']
    operator = condition['operator']
    condition_value = condition.get('value')
    
    # Validate operator
    if operator not in OPERATORS:
        raise ConditionError(f"Unknown operator: {operator}")
    
    # Get field value from form data
    field_value = form_data.get(form_field)
    
    # Get operator function
    operator_func = OPERATORS[operator]
    
    # Evaluate condition
    try:
        result = operator_func(field_value, condition_value)
        
        return {
            'result': result,
            'condition': condition,
            'field_value': field_value,
            'reason': _get_evaluation_reason(
                form_field, operator, field_value, condition_value, result
            )
        }
    except ConditionError:
        raise
    except Exception as e:
        raise ConditionError(f"Error evaluating condition: {e}")


def evaluate_conditions(
    conditions: List[Dict],
    form_data: Dict,
    logic: str = 'AND'
) -> Dict:
    """
    Evaluate multiple conditions with AND/OR logic.
    
    @param conditions: List of condition configs.
    @param form_data: Form submission data.
    @param logic: 'AND' or 'OR' (default 'AND').
    @return: Dict with 'result' (bool), 'logic', 'conditions', 'reason'.
    @raises ConditionError: If conditions are invalid.
    """
    # Empty conditions = always execute
    if not conditions:
        return {
            'result': True,
            'logic': logic,
            'conditions': [],
            'reason': 'No conditions specified (always execute)'
        }
    
    # Validate logic
    logic = logic.upper()
    if logic not in ('AND', 'OR'):
        raise ConditionError(f"Invalid logic operator: {logic} (must be AND or OR)")
    
    # Evaluate each condition
    results = []
    for idx, condition in enumerate(conditions):
        try:
            result = evaluate_condition(condition, form_data)
            results.append(result)
        except ConditionError as e:
            raise ConditionError(f"Condition {idx + 1}/{len(conditions)}: {e}")
    
    # Apply logic operator
    if logic == 'AND':
        overall_result = all(r['result'] for r in results)
        reason = 'All conditions met' if overall_result else 'One or more conditions failed'
    else:  # OR
        overall_result = any(r['result'] for r in results)
        reason = 'At least one condition met' if overall_result else 'All conditions failed'
    
    return {
        'result': overall_result,
        'logic': logic,
        'conditions': results,
        'reason': reason
    }


def _get_evaluation_reason(
    form_field: str,
    operator: str,
    field_value: Any,
    condition_value: Any,
    result: bool
) -> str:
    """
    Generate human-readable reason for condition evaluation.
    
    @param form_field: Field name.
    @param operator: Operator used.
    @param field_value: Actual field value.
    @param condition_value: Expected value.
    @param result: Evaluation result.
    @return: Human-readable reason string.
    """
    field_repr = repr(field_value) if field_value is not None else 'empty'
    condition_repr = repr(condition_value)
    
    if result:
        return f"'{form_field}' {operator} {condition_repr} ✓ (value: {field_repr})"
    else:
        return f"'{form_field}' {operator} {condition_repr} ✗ (value: {field_repr})"


def get_available_operators() -> List[Dict]:
    """
    Get list of all available operators.
    
    @return: List of operator metadata dicts.
    """
    return [
        # Equality
        {'operator': 'equals', 'category': 'equality', 'description': 'Equals (==)', 'requires_value': True},
        {'operator': 'not_equals', 'category': 'equality', 'description': 'Not equals (!=)', 'requires_value': True},
        
        # String operations
        {'operator': 'contains', 'category': 'string', 'description': 'Contains substring', 'requires_value': True},
        {'operator': 'not_contains', 'category': 'string', 'description': 'Does not contain', 'requires_value': True},
        {'operator': 'starts_with', 'category': 'string', 'description': 'Starts with', 'requires_value': True},
        {'operator': 'ends_with', 'category': 'string', 'description': 'Ends with', 'requires_value': True},
        
        # Empty checks
        {'operator': 'is_empty', 'category': 'empty', 'description': 'Is empty', 'requires_value': False},
        {'operator': 'is_not_empty', 'category': 'empty', 'description': 'Is not empty', 'requires_value': False},
        
        # Numeric comparisons
        {'operator': 'greater_than', 'category': 'numeric', 'description': 'Greater than (>)', 'requires_value': True},
        {'operator': 'less_than', 'category': 'numeric', 'description': 'Less than (<)', 'requires_value': True},
        {'operator': 'greater_or_equal', 'category': 'numeric', 'description': 'Greater or equal (>=)', 'requires_value': True},
        {'operator': 'less_or_equal', 'category': 'numeric', 'description': 'Less or equal (<=)', 'requires_value': True},
        
        # List operations
        {'operator': 'in_list', 'category': 'list', 'description': 'In list', 'requires_value': True, 'value_type': 'array'},
        {'operator': 'not_in_list', 'category': 'list', 'description': 'Not in list', 'requires_value': True, 'value_type': 'array'},
        
        # Advanced
        {'operator': 'regex_match', 'category': 'advanced', 'description': 'Matches regex pattern', 'requires_value': True},
    ]


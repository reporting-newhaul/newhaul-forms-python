# Branching Logic
<!-- Updated: 2026-01-11 -->

Conditional rules to control form behavior based on user answers.

---

## Actions

| Action | Description |
|--------|-------------|
| `show` | Show question when conditions met |
| `hide` | Hide question when conditions met |
| `show_section` | Show section when conditions met |
| `hide_section` | Hide section when conditions met |
| `require` | Make question required |
| `unrequire` | Make question optional |
| `jump_to` | Jump to specific question |
| `skip` | Skip question |
| `set_value` | Auto-fill field with value |

---

## Operators

| Operator | Description |
|----------|-------------|
| `equals` | Exact match (case-insensitive) |
| `not_equals` | Not equal |
| `contains` | Contains substring |
| `not_contains` | Does not contain |
| `greater_than` | Numeric > |
| `less_than` | Numeric < |
| `greater_or_equal` | Numeric >= |
| `less_or_equal` | Numeric <= |
| `is_empty` | Field is empty |
| `is_not_empty` | Field has value |
| `starts_with` | Starts with string |
| `ends_with` | Ends with string |
| `in_list` | Value in list |
| `not_in_list` | Value not in list |

---

## Combinators

| Type | Description |
|------|-------------|
| `and` | ALL conditions must be true |
| `or` | ANY condition must be true |

---

## Configuration

**Location:** Form Builder → Logic tab (per question)

### Rule Structure

```json
{
  "name": "Show follow-up if Yes",
  "is_active": true,
  "priority": 1,
  "combinator": "and",
  "conditions": [
    {
      "question_id": 5,
      "operator": "equals",
      "value": "Yes"
    }
  ],
  "action": "show",
  "target_question": 10
}
```

---

## Examples

### Show Question Based on Answer

```json
{
  "conditions": [{"question_id": 1, "operator": "equals", "value": "Other"}],
  "action": "show",
  "target_question": 2
}
```
→ Shows "Please specify" field when "Other" selected.

### Make Required Conditionally

```json
{
  "conditions": [{"question_id": 3, "operator": "equals", "value": "Business"}],
  "action": "require",
  "target_question": 4
}
```
→ Company Name required when Account Type = "Business".

### Jump Based on Selection

```json
{
  "conditions": [{"question_id": 5, "operator": "equals", "value": "No"}],
  "action": "jump_to",
  "target_question": 15
}
```
→ Skip to question 15 if user selects "No".

### Auto-fill From Another Field

```json
{
  "conditions": [{"question_id": 10, "operator": "is_not_empty", "value": ""}],
  "action": "set_value",
  "target_question": 11,
  "action_value": {"value": "{field:10}"}
}
```
→ Copy billing address to shipping address.

### Multiple Conditions (AND)

```json
{
  "combinator": "and",
  "conditions": [
    {"question_id": 1, "operator": "equals", "value": "Premium"},
    {"question_id": 2, "operator": "greater_than", "value": "1000"}
  ],
  "action": "show",
  "target_question": 5
}
```
→ Show VIP benefits when Plan = "Premium" AND Amount > 1000.

---

## Processing

### Client-Side (Instant)
- Rules evaluated in browser as user types
- Immediate show/hide feedback
- No server roundtrip

### Server-Side (Validation)
- Rules re-evaluated on submission
- Hidden fields not validated
- Security layer

---

## API

```
GET  /api/forms/{id}/logic-rules/     # List rules
POST /api/forms/{id}/logic-rules/     # Create rule
PUT  /api/forms/{id}/logic-rules/{id}/ # Update rule
DELETE /api/forms/{id}/logic-rules/{id}/ # Delete rule
```

---

## Evaluation Function

```python
from apps.logic.models import evaluate_rules_for_form

result = evaluate_rules_for_form(form, answers)
# Returns:
# {
#   'hidden_questions': [5, 10],
#   'shown_questions': [12],
#   'hidden_sections': [2],
#   'required_questions': [8],
#   'optional_questions': [],
#   'skip_questions': [6],
#   'jump_to_question': 15,
#   'set_values': {11: "copied value"}
# }
```

---

## Files

```
backend/apps/logic/
├── models.py       # LogicRule, operators, actions
├── serializers.py  # API serializers
├── views.py        # LogicRuleViewSet
└── urls.py         # URL routing
```

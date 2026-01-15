# Conditional Execution UI Guide
**Date:** 2026-01-15  
**Feature:** Configure execution conditions for webhooks and database actions

---

## Overview

Both **Webhooks** and **Database Actions** can now be configured with **execution conditions** through the admin UI. This allows you to control when these actions trigger based on form field values.

---

## Database Actions - Execution Conditions UI

### Location

**Admin Panel** → `/data-management/database-actions/`

### How to Configure

1. **Create/Edit Database Action**
   - Click "Add Database Action" or "Edit" on existing action
   
2. **Configure Basic Info**
   - Name, Description, Connection, Operation Type, Target Table
   - Configure Field Mappings (which columns to populate)
   
3. **Add Execution Conditions** (NEW Section)
   - Located before the "Status" checkbox
   - Click "+ Add Condition" to add conditions
   
4. **Configure Each Condition**
   - **Form Field**: The name of the form field to check (e.g., `plan`, `status`, `age`)
   - **Operator**: Choose from 15 operators:
     - `equals`, `not_equals`
     - `contains`, `not_contains`, `starts_with`, `ends_with`
     - `is_empty`, `is_not_empty`
     - `greater_than`, `less_than`, `greater_or_equal`, `less_or_equal`
     - `in_list`, `not_in_list`
     - `regex_match`
   - **Value**: The value to compare against (not needed for `is_empty`/`is_not_empty`)

5. **Choose Condition Logic** (for multiple conditions)
   - **AND**: All conditions must be true
   - **OR**: Any condition must be true

6. **Save Action**

### Example Configurations

#### Example 1: Premium Users Only

```
Condition 1:
- Form Field: plan
- Operator: equals
- Value: premium

Condition Logic: AND (not shown since only 1 condition)
```

**Result:** Action only executes when `plan` field equals "premium"

#### Example 2: Age Verification with Consent

```
Condition 1:
- Form Field: age
- Operator: greater_or_equal
- Value: 18

Condition 2:
- Form Field: consent
- Operator: equals
- Value: yes

Condition Logic: AND
```

**Result:** Action only executes when age ≥ 18 AND consent = "yes"

#### Example 3: Multiple Plan Types

```
Condition 1:
- Form Field: plan
- Operator: equals
- Value: premium

Condition 2:
- Form Field: plan
- Operator: equals
- Value: enterprise

Condition Logic: OR
```

**Result:** Action executes when plan = "premium" OR plan = "enterprise"

---

## Field Names in Conditions

### How Form Field Names Work

Form field names are automatically slugified from question labels:

| Question Label | Form Field Name | Usage in Condition |
|----------------|----------------|-------------------|
| "Plan Selection" | `plan_selection` | `plan_selection` |
| "Email Address" | `email_address` | `email_address` |
| "Age (years)" | `age_years` | `age_years` |
| "User ID" | `user_id` | `user_id` |

**Rules:**
- Convert to lowercase
- Replace spaces/special chars with underscores
- Remove leading/trailing underscores

**Tip:** Check the form builder to see the actual field names used in your form.

---

## UI Features

### Visual Indicators

**Execution Conditions Section:**
- **Blue background**: Indicates conditional execution configured
- **Gray background**: No conditions (always executes)

### Empty State

When no conditions are configured:
```
"No conditions configured. This action will always execute when the form is submitted."
```

### Condition Logic Visibility

- **1 condition**: Logic dropdown hidden (not needed)
- **2+ conditions**: Logic dropdown shows (AND/OR)

### Operator Behavior

**Operators that don't need a value:**
- `is_empty`
- `is_not_empty`

When selected, the "Value" field is automatically hidden.

---

## API Integration

### Backend API Endpoints

**List Actions** (includes conditions):
```http
GET /api/database-actions/
```

**Response:**
```json
{
  "data": [
    {
      "id": 1,
      "name": "Premium CRM Sync",
      "operation_type": "INSERT",
      "target_table": "contacts",
      "execution_conditions": [
        {
          "form_field": "plan",
          "operator": "equals",
          "value": "premium"
        }
      ],
      "condition_logic": "AND",
      ...
    }
  ]
}
```

**Create/Update Action:**
```http
POST /api/database-actions/
Content-Type: application/json

{
  "name": "Conditional CRM Sync",
  "datasource": 1,
  "operation_type": "INSERT",
  "target_table": "contacts",
  "execution_conditions": [
    {
      "form_field": "plan",
      "operator": "equals",
      "value": "premium"
    }
  ],
  "condition_logic": "AND",
  "field_mappings": [...]
}
```

---

## Webhooks - Execution Conditions

### Status

🚧 **UI In Progress** (Backend ready, UI to be added)

The webhook model already supports:
- `execution_conditions` (JSON array)
- `condition_logic` (AND/OR)

### Planned UI Location

**Form Builder** → Webhooks Tab → Add/Edit Webhook Modal

Will include the same condition builder as database actions.

---

## Testing Conditions

### Test Endpoint

Database actions include a test endpoint to preview SQL without executing:

```http
POST /api/database-actions/{id}/test/
Content-Type: application/json

{
  "form_data": {
    "plan": "premium",
    "email": "test@example.com",
    "age": 25
  }
}
```

**Response (conditions met):**
```json
{
  "success": true,
  "conditions_met": true,
  "condition_results": {
    "result": true,
    "logic": "AND",
    "conditions": [
      {
        "result": true,
        "condition": {"form_field": "plan", "operator": "equals", "value": "premium"},
        "field_value": "premium",
        "reason": "'plan' equals 'premium' ✓ (value: 'premium')"
      }
    ],
    "reason": "All conditions met"
  },
  "sql_preview": "INSERT INTO `contacts` (`email`, `name`) VALUES ('test@example.com', 'John Doe')"
}
```

**Response (conditions not met):**
```json
{
  "success": true,
  "skipped": true,
  "conditions_met": false,
  "condition_results": {
    "result": false,
    "logic": "AND",
    "conditions": [
      {
        "result": false,
        "condition": {"form_field": "plan", "operator": "equals", "value": "premium"},
        "field_value": "basic",
        "reason": "'plan' equals 'premium' ✗ (value: 'basic')"
      }
    ],
    "reason": "One or more conditions failed"
  },
  "message": "Action would be skipped: conditions not met"
}
```

---

## Execution Logs

When a database action or webhook is skipped due to conditions, it's logged:

**DatabaseActionLog:**
- `status`: "skipped"
- `conditions_met`: false
- `condition_results`: Full evaluation details
- `error_message`: "Conditions not met"

**View in UI:**
- Form Builder → Database Actions → View Logs
- Filter by status = "skipped"

---

## Backward Compatibility

✅ **100% Compatible**

- Existing actions without conditions continue to work
- Empty `execution_conditions` array = always execute
- No migration needed for existing records (defaults apply)

---

## Best Practices

### 1. Use Descriptive Field Names

❌ **Bad:**
```
Form Field: f1
```

✅ **Good:**
```
Form Field: subscription_plan
```

### 2. Test Conditions Before Going Live

Use the test endpoint to verify:
- Conditions evaluate correctly
- SQL generates as expected
- Edge cases handled

### 3. Document Complex Logic

For actions with 3+ conditions or mixed AND/OR:
- Add clear description in the "Description" field
- Example: "Executes for premium/enterprise users over 18 with consent"

### 4. Consider Performance

- Simple conditions (equals, is_empty) are fastest
- Regex conditions have slight overhead
- Condition evaluation happens before SQL generation (fast)

### 5. Use OR for Multiple Values

Instead of:
```
Field: plan, Operator: in_list, Value: ["premium", "enterprise"]
```

You can use:
```
Condition 1: plan equals "premium"
Condition 2: plan equals "enterprise"
Logic: OR
```

Both work, choose based on readability.

---

## Troubleshooting

### Condition Not Working

**Check:**
1. Field name matches exactly (case-sensitive in conditions)
2. Value type matches (string "18" vs number 18)
3. Operator is appropriate for data type
4. Test endpoint shows expected field value

### Action Always Skipped

**Check:**
1. Conditions are correct (not inverted)
2. Form field is actually populated in submission
3. Field name slugification matches expectations
4. Test with sample data first

### Multiple Conditions Confusing

**Solution:**
- Use AND for requirements that must ALL be true
- Use OR for requirements where ANY can be true
- Break complex logic into multiple simpler actions

---

## Summary

✅ **Database Actions** - Execution conditions fully implemented in UI  
🚧 **Webhooks** - Backend ready, UI in progress  
📋 **Operators** - 15+ operators available  
🔀 **Logic** - AND/OR for multiple conditions  
📊 **Testing** - Built-in test endpoint with detailed results  
📝 **Logging** - Full audit trail with condition evaluation details  

**Status:** Ready for use in v1.23+

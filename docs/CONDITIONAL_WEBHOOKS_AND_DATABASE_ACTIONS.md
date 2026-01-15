# Conditional Webhooks & Database Actions
**Date:** 2026-01-15  
**Feature:** Execute webhooks and database actions only when specific conditions are met

---

## Overview

Both **Webhooks** and **Database Actions** now support **conditional execution** - they only trigger when form field values match specified conditions.

---

## Feature Status

### ✅ Database Actions (Already Implemented)
- **Status:** Fully functional since v1.17
- **Fields:** `execution_conditions`, `condition_logic`
- **Location:** `backend/apps/database_actions/models.py`
- **Operators:** 15+ (equals, contains, greater_than, etc.)
- **Logic:** AND/OR for multiple conditions

### ✅ Webhooks (NEW - v1.23)
- **Status:** Just implemented (2026-01-15)
- **Fields:** `execution_conditions`, `condition_logic` (new)
- **Location:** `backend/apps/webhooks/models.py`
- **Operators:** Same 15+ operators as database actions
- **Logic:** AND/OR for multiple conditions
- **Migration:** `0003_add_webhook_conditions.py`

---

## Configuration

### Common Structure

Both features use identical condition configuration:

```json
{
  "execution_conditions": [
    {
      "form_field": "plan",
      "operator": "equals",
      "value": "premium"
    }
  ],
  "condition_logic": "AND"
}
```

### Always Execute (Default)

Leave conditions empty to always execute:

```json
{
  "execution_conditions": [],
  "condition_logic": "AND"
}
```

---

## Available Operators

| Operator | Description | Example |
|----------|-------------|---------|
| **equals** | Exact match (case-insensitive) | `plan equals "premium"` |
| **not_equals** | Not equal | `status not_equals "cancelled"` |
| **contains** | Substring match | `email contains "@company.com"` |
| **not_contains** | Does not contain | `notes not_contains "spam"` |
| **starts_with** | Prefix match | `code starts_with "PRE"` |
| **ends_with** | Suffix match | `email ends_with ".edu"` |
| **is_empty** | Field is empty/null | `optional_field is_empty` |
| **is_not_empty** | Field has value | `required_field is_not_empty` |
| **greater_than** | Numeric comparison | `age greater_than 18` |
| **less_than** | Numeric comparison | `quantity less_than 10` |
| **greater_or_equal** | Numeric comparison | `total greater_or_equal 100` |
| **less_or_equal** | Numeric comparison | `discount less_or_equal 50` |
| **in_list** | Value in array | `plan in_list ["premium", "enterprise"]` |
| **not_in_list** | Value not in array | `status not_in_list ["blocked", "banned"]` |
| **regex_match** | Regex pattern | `phone regex_match "^\+1"` |

---

## Logic Operators

### AND (All conditions must pass)

```json
{
  "execution_conditions": [
    {"form_field": "plan", "operator": "equals", "value": "premium"},
    {"form_field": "age", "operator": "greater_or_equal", "value": 18},
    {"form_field": "consent", "operator": "equals", "value": "yes"}
  ],
  "condition_logic": "AND"
}
```

**Result:** Execute only if ALL three conditions are true.

### OR (Any condition must pass)

```json
{
  "execution_conditions": [
    {"form_field": "plan", "operator": "equals", "value": "premium"},
    {"form_field": "plan", "operator": "equals", "value": "enterprise"},
    {"form_field": "vip", "operator": "equals", "value": "yes"}
  ],
  "condition_logic": "OR"
}
```

**Result:** Execute if ANY one condition is true.

---

## Use Cases

### Database Actions

| Scenario | Condition | Benefit |
|----------|-----------|---------|
| **Premium users only** | `plan equals "premium"` | Only insert premium customers into CRM |
| **Age verification** | `age greater_or_equal 18` | Only process adult registrations |
| **Required consent** | `consent equals "yes"` | Only store data with explicit consent |
| **Valid emails** | `email contains "@"` | Skip invalid email addresses |
| **High-value orders** | `total greater_than 1000` | Only log large transactions |

### Webhooks

| Scenario | Condition | Benefit |
|----------|-----------|---------|
| **Notify for premium** | `plan equals "premium"` | Separate webhook for premium signups |
| **Email domain filter** | `email ends_with "@company.com"` | Internal notifications only |
| **Priority alerts** | `priority equals "high"` | Urgent notifications to Slack |
| **Payment verification** | `payment_status equals "paid"` | Only send invoices for paid orders |
| **Regional routing** | `country in_list ["US", "CA"]` | Region-specific integrations |

---

## Examples

### Example 1: Premium Plan Database Insert

**Scenario:** Only insert into CRM when user selects premium plan

```json
{
  "name": "Premium CRM Sync",
  "datasource": 1,
  "operation_type": "INSERT",
  "target_table": "crm_contacts",
  "execution_conditions": [
    {
      "form_field": "plan",
      "operator": "equals",
      "value": "premium"
    }
  ],
  "condition_logic": "AND",
  "field_mappings": [
    {"form_field": "email", "db_column": "email"},
    {"form_field": "name", "db_column": "full_name"}
  ]
}
```

**Behavior:**
- User selects "basic" plan → Database action **skipped**
- User selects "premium" plan → Data **inserted** into CRM

---

### Example 2: Email Domain Webhook

**Scenario:** Send internal notification only for company emails

```json
{
  "name": "Internal Notification",
  "url": "https://slack.company.com/webhook",
  "events": ["submission"],
  "execution_conditions": [
    {
      "form_field": "email",
      "operator": "ends_with",
      "value": "@company.com"
    }
  ],
  "condition_logic": "AND"
}
```

**Behavior:**
- Email is `john@company.com` → Webhook **triggered**
- Email is `john@gmail.com` → Webhook **skipped**

---

### Example 3: Multiple Conditions (AND)

**Scenario:** Only process orders over $100 with valid payment

```json
{
  "name": "High-Value Order Processing",
  "url": "https://api.payments.com/process",
  "events": ["submission"],
  "execution_conditions": [
    {
      "form_field": "total",
      "operator": "greater_than",
      "value": 100
    },
    {
      "form_field": "payment_status",
      "operator": "equals",
      "value": "completed"
    }
  ],
  "condition_logic": "AND"
}
```

**Behavior:**
- Total = $150, Payment = "completed" → Webhook **triggered** ✅
- Total = $150, Payment = "pending" → Webhook **skipped** ❌
- Total = $50, Payment = "completed" → Webhook **skipped** ❌

---

### Example 4: Multiple Conditions (OR)

**Scenario:** Notify for premium OR enterprise plans

```json
{
  "name": "High-Tier Notification",
  "url": "https://notifications.com/webhook",
  "events": ["submission"],
  "execution_conditions": [
    {"form_field": "plan", "operator": "equals", "value": "premium"},
    {"form_field": "plan", "operator": "equals", "value": "enterprise"}
  ],
  "condition_logic": "OR"
}
```

**Behavior:**
- Plan = "premium" → Webhook **triggered** ✅
- Plan = "enterprise" → Webhook **triggered** ✅
- Plan = "basic" → Webhook **skipped** ❌

---

## API Configuration

### Database Actions

```http
POST /api/admin/database-actions/
Content-Type: application/json

{
  "name": "Conditional CRM Sync",
  "datasource": 1,
  "operation_type": "INSERT",
  "target_table": "contacts",
  "execution_conditions": [
    {"form_field": "consent", "operator": "equals", "value": "yes"}
  ],
  "condition_logic": "AND",
  "field_mappings": [...]
}
```

### Webhooks

```http
POST /api/forms/{form_id}/webhooks/
Content-Type: application/json

{
  "name": "Conditional Notification",
  "url": "https://api.example.com/webhook",
  "events": ["submission"],
  "execution_conditions": [
    {"form_field": "priority", "operator": "equals", "value": "high"}
  ],
  "condition_logic": "AND"
}
```

---

## Execution Flow

### 1. Form Submission
User submits form with data:
```json
{
  "plan": "premium",
  "email": "john@example.com",
  "age": 25
}
```

### 2. Condition Evaluation

**For each webhook/database action:**
1. Check if event matches
2. Evaluate execution conditions:
   - Extract form field values
   - Apply operators
   - Combine with AND/OR logic
3. If conditions pass → Execute
4. If conditions fail → Skip (logged)

### 3. Logging

**Success:**
```
✅ Webhook triggered: Premium Plan Notification
✅ Database action executed: CRM Sync
```

**Skipped:**
```
⏭️ Webhook skipped: conditions not met (plan = "basic")
⏭️ Database action skipped: conditions not met
```

---

## Technical Implementation

### Files Modified

```
backend/apps/webhooks/
├── models.py                          # Added execution_conditions, condition_logic
├── serializers.py                      # Added fields to serializers
└── migrations/
    └── 0003_add_webhook_conditions.py # Database migration

docs/
├── WEBHOOKS.md                         # Updated documentation
└── CONDITIONAL_WEBHOOKS_AND_DATABASE_ACTIONS.md  # This file
```

### Database Schema

**Webhooks Table (NEW columns):**
```sql
ALTER TABLE webhooks 
ADD COLUMN execution_conditions JSON DEFAULT '[]',
ADD COLUMN condition_logic VARCHAR(10) DEFAULT 'AND';
```

### Condition Evaluation

Both features use the same condition evaluator:

```python
from apps.database_actions.conditions import evaluate_conditions

conditions_result = evaluate_conditions(
    execution_conditions,
    form_data,
    condition_logic
)

if conditions_result['result']:
    # Execute webhook/database action
else:
    # Skip and log
```

---

## Migration Instructions

### 1. Run Migration

```bash
cd backend
python manage.py migrate webhooks
```

### 2. Test Conditions

```bash
# Database Actions - already working
# Test endpoint: POST /api/admin/database-actions/{id}/test/

# Webhooks - test with sample data
POST /api/forms/{form_id}/webhooks/{id}/test/
{
  "payload": {
    "answers": {
      "plan": "premium",
      "email": "test@example.com"
    }
  }
}
```

### 3. Update Existing Configs

Existing webhooks/actions without conditions will continue to work (always execute).

To add conditions:

```http
PATCH /api/forms/{form_id}/webhooks/{id}/
{
  "execution_conditions": [
    {"form_field": "plan", "operator": "equals", "value": "premium"}
  ],
  "condition_logic": "AND"
}
```

---

## Backward Compatibility

✅ **100% backward compatible**

- Existing webhooks/actions work unchanged
- Empty `execution_conditions` = always execute
- No breaking changes to API

---

## Next Steps

1. **Run migration** (`python manage.py migrate`)
2. **Update UI** (add condition builder to webhook/database action forms)
3. **Test conditions** (use test endpoints)
4. **Documentation** (update admin docs)
5. **Deploy** (v1.23)

---

## Summary

- ✅ **Database Actions:** Already support conditions
- ✅ **Webhooks:** Now support conditions (NEW)
- 🎯 **Consistent:** Same operators, same logic
- 🚀 **Powerful:** 15+ operators, AND/OR logic
- 📝 **Logged:** Condition results recorded
- 🔒 **Safe:** Backward compatible

**Status:** Ready for deployment in v1.23

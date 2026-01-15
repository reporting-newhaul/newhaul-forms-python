# Conditional Execution UI - Implementation Complete

**Date:** 2026-01-15  
**Version:** v1.22+

## Overview

Added comprehensive UI for conditional execution of database actions and webhooks in the form builder.

---

## Features Implemented

### 1. **Database Action Conditions (Form-Specific)**

**Location:** Form Builder → Webhooks Modal → Database Actions Tab → Edit Mapping

**Functionality:**
- ✅ Conditions are stored at the **FormDatabaseAction** level (per-form assignment)
- ✅ Each form can have different conditions for the same database action
- ✅ 15+ operators supported (equals, not_equals, contains, greater_than, etc.)
- ✅ AND/OR logic for combining multiple conditions
- ✅ Form field dropdown populated from current form
- ✅ Add/remove conditions dynamically
- ✅ Empty state: "No conditions set - action will always execute"

**Backend Support:**
- `FormDatabaseAction.execution_conditions` (JSONField)
- `FormDatabaseAction.condition_logic` (CharField: AND/OR)
- Evaluation in `execute_database_actions()` function

---

### 2. **Webhook Conditions (Per-Webhook)**

**Location:** Form Builder → Webhooks Modal → Configuration Tab → Edit Webhook

**Functionality:**
- ✅ Conditions are stored at the **Webhook** level (per-webhook)
- ✅ Webhooks are already form-specific via ForeignKey
- ✅ Same 15+ operators as database actions
- ✅ AND/OR logic for combining multiple conditions
- ✅ Form field dropdown populated from current form
- ✅ Add/remove conditions dynamically
- ✅ Empty state: "No conditions set - webhook will always trigger"

**Backend Support:**
- `Webhook.execution_conditions` (JSONField)
- `Webhook.condition_logic` (CharField: AND/OR)
- Evaluation in `trigger_webhooks()` function

---

## Supported Operators

Both database actions and webhooks support:

1. `equals` - Exact match
2. `not_equals` - Not equal
3. `contains` - Contains substring
4. `not_contains` - Does not contain substring
5. `starts_with` - Starts with prefix
6. `ends_with` - Ends with suffix
7. `greater_than` - Numeric comparison
8. `less_than` - Numeric comparison
9. `greater_than_or_equal` - Numeric comparison
10. `less_than_or_equal` - Numeric comparison
11. `is_empty` - Field is empty/null
12. `is_not_empty` - Field has value
13. `in_list` - Value in comma-separated list
14. `not_in_list` - Value not in list
15. `regex_match` - Regular expression match

---

## Architecture

### **Database Actions Flow**

```
Global DatabaseAction (reusable config)
   ↓
FormDatabaseAction (form-specific assignment)
   ├── field_mappings (which form fields map to DB columns)
   ├── where_conditions (for UPDATE/UPSERT operations)
   └── execution_conditions ← Controls IF action runs
```

### **Webhooks Flow**

```
Webhook (form-specific via FK)
   ├── url, events, secret
   └── execution_conditions ← Controls IF webhook triggers
```

---

## UI Components

### **Shared UI Pattern**

Both features use identical UI:

1. **Condition Builder:**
   - 3-column grid: Form Field | Operator | Value
   - Dropdowns auto-populate with form fields
   - Remove button for each condition

2. **Logic Selector:**
   - Appears when 2+ conditions exist
   - Radio buttons: "All conditions must match (AND)" / "Any condition can match (OR)"

3. **Empty State:**
   - Clear message that action/webhook will always run if no conditions

4. **Visual Design:**
   - Database actions: Blue background (`bg-blue-50`, `border-blue-200`)
   - Webhooks: Blue background (consistent styling)

---

## Files Modified

### **Frontend (UI):**
- `backend/templates/forms/builder.html`
  - Added execution conditions UI to database action mapping modal (lines 5123+)
  - Added execution conditions UI to webhook edit form (lines 4793+)
  - Updated `addWebhook()` to initialize conditions
  - Updated `editWebhook()` to load existing conditions
  - Updated `saveDatabaseActionMapping()` to save conditions

### **Backend (Already Complete):**
- `backend/apps/database_actions/models.py` - FormDatabaseAction fields
- `backend/apps/webhooks/models.py` - Webhook fields
- `backend/apps/responses/views.py` - Database action evaluation
- `backend/apps/webhooks/models.py` - Webhook trigger evaluation
- Migrations created for both models

---

## Testing

### **Database Action Conditions:**

1. Go to form builder
2. Click "Webhooks" button → "Database Actions" tab
3. Assign a database action (or edit existing)
4. Scroll to "Execution Conditions" section
5. Click "+ Add Condition"
6. Select form field, operator, and value
7. Add multiple conditions and test AND/OR logic
8. Save and submit a form to verify conditions work

### **Webhook Conditions:**

1. Go to form builder
2. Click "Webhooks" button → "Configuration" tab
3. Add or edit a webhook
4. Scroll to "Execution Conditions" section
5. Click "+ Add Condition"
6. Select form field, operator, and value
7. Add multiple conditions and test AND/OR logic
8. Save and submit a form to verify webhook triggers correctly

---

## Example Use Cases

### **Database Action:**
Only insert into CRM if `lead_status = "qualified"`:
```json
{
  "execution_conditions": [
    {"form_field": "lead_status", "operator": "equals", "value": "qualified"}
  ],
  "condition_logic": "AND"
}
```

### **Webhook:**
Only trigger Slack notification if `priority = "high"` AND `department = "sales"`:
```json
{
  "execution_conditions": [
    {"form_field": "priority", "operator": "equals", "value": "high"},
    {"form_field": "department", "operator": "equals", "value": "sales"}
  ],
  "condition_logic": "AND"
}
```

---

## Migration Status

✅ All migrations applied:
- `database_actions.0003_move_conditions_to_form_assignment`
- `webhooks.0003_add_webhook_conditions`

---

## Next Steps (Optional Enhancements)

1. Add condition templates/presets for common scenarios
2. Add visual condition builder with drag-and-drop
3. Add test button to preview condition evaluation
4. Add audit log for condition evaluation results
5. Add condition groups (nested AND/OR logic)

---

## Related Documentation

- `docs/DATABASE_ACTIONS.md` - Full database actions guide
- `docs/WEBHOOKS.md` - Full webhooks guide
- `docs/CONDITIONAL_WEBHOOKS_AND_DATABASE_ACTIONS.md` - Conditional execution backend
- `docs/FORM_SPECIFIC_CONDITIONS_FIX.md` - Migration from global to form-specific conditions

---

**Status:** ✅ **COMPLETE**  
**Ready for deployment in:** v1.22+

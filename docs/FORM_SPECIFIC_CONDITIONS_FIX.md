# Form-Specific Conditions Fix
**Date:** 2026-01-15  
**Issue:** Execution conditions were on global DatabaseAction instead of form-specific FormDatabaseAction

---

## Problem

Execution conditions were initially implemented on the **DatabaseAction** model (global configuration). This was incorrect because:
1. Each form has different fields
2. The same database action might be used on multiple forms with different conditions
3. Conditions must be **form-specific**, not action-specific

---

## Solution

Moved `execution_conditions` and `condition_logic` from **DatabaseAction** to **FormDatabaseAction**.

---

## Changes Made

### 1. Models (`backend/apps/database_actions/models.py`)

**REMOVED from DatabaseAction:**
```python
# These fields should NOT be here
execution_conditions = models.JSONField(...)
condition_logic = models.CharField(...)
```

**ADDED to FormDatabaseAction:**
```python
# Form-specific execution conditions
execution_conditions = models.JSONField(
    default=list,
    blank=True,
    help_text='Form-specific conditions that must be met to execute this action'
)
condition_logic = models.CharField(
    max_length=10,
    choices=[('AND', 'AND'), ('OR', 'OR')],
    default='AND',
    help_text='Logic operator for multiple conditions'
)
```

### 2. Execution Logic (`backend/apps/responses/views.py`)

Updated `execute_database_actions()` to check conditions from **assignment** (FormDatabaseAction) instead of action (DatabaseAction):

```python
# Check execution conditions (form-specific)
if assignment.execution_conditions:
    from apps.database_actions.conditions import evaluate_conditions, ConditionError
    try:
        conditions_result = evaluate_conditions(
            assignment.execution_conditions,  # ← Form-specific
            form_data,
            assignment.condition_logic        # ← Form-specific
        )
        
        if not conditions_result['result']:
            # Log as skipped
            DatabaseActionLog.objects.create(
                form_database_action=assignment,
                form_response=form_response,
                status='skipped',
                conditions_met=False,
                condition_results=conditions_result,
                ...
            )
            continue
    except ConditionError as e:
        # Log error
        ...
```

### 3. Serializers (`backend/apps/database_actions/serializers.py`)

**Removed from DatabaseAction serializers:**
- `DatabaseActionListSerializer`
- `DatabaseActionDetailSerializer`
- `DatabaseActionCreateSerializer`

**Added to FormDatabaseAction serializer:**
```python
class FormDatabaseActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FormDatabaseAction
        fields = [
            ...,
            'execution_conditions',  # ← Added
            'condition_logic',       # ← Added
            ...
        ]
```

### 4. Migration

Created `0003_move_conditions_to_form_assignment.py`:
- Adds `execution_conditions` to FormDatabaseAction
- Adds `condition_logic` to FormDatabaseAction
- (Removes from DatabaseAction if previously added)

### 5. Admin UI Template

Removed execution_conditions section from `/data-management/database-actions/` admin page.

**Reason:** Conditions should NOT be configured at global action level.

---

## Where to Add Conditions UI

### Location: Form Builder

**Path:** `/forms/{slug}/builder` → Database Actions Tab → Edit Assignment

### Current UI Flow

1. **Form Builder** →  "Database Actions" tab
2. Click "Assign Action" → Select a database action
3. **Field Mapping Modal** opens → Map form fields to DB columns

### Where to Add Conditions

**In the Field Mapping Modal** (when editing a FormDatabaseAction assignment):

```
┌─────────────────────────────────────────────────┐
│ Configure Database Action: [Action Name]        │
├─────────────────────────────────────────────────┤
│                                                  │
│ Field Mappings                                   │
│ ┌──────────────────────────────────────────┐   │
│ │ Form Field     → Database Column          │   │
│ │ [email      ] → [email]                   │   │
│ │ [name       ] → [full_name]               │   │
│ └──────────────────────────────────────────┘   │
│                                                  │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━│
│                                                  │
│ **EXECUTION CONDITIONS (NEW SECTION)**          │
│                                                  │
│ ┌─ Execution Conditions (Optional) ──+ Add ─┐  │
│ │                                             │  │
│ │ Only execute this action when:             │  │
│ │                                             │  │
│ │ ┌────────────────────────────────────────┐│  │
│ │ │ Form Field  │ Operator │ Value         ││  │
│ │ │ [plan     ] │ [equals] │ [premium]     ││  │
│ │ └────────────────────────────────────────┘│  │
│ │                                             │  │
│ │ Condition Logic: [AND ▼]                   │  │
│ │                                             │  │
│ │ Empty = Always execute                     │  │
│ └─────────────────────────────────────────────┘  │
│                                                  │
│ [Cancel]                        [Save Mapping]  │
└─────────────────────────────────────────────────┘
```

### Template Location

**File:** `backend/templates/forms/builder.html`

**Section:** Database Actions mapping modal

**Look for:** `showDatabaseActionMapping` modal

**Add after:** Field mappings configuration

---

## Implementation Guide for UI

### Step 1: Find the Mapping Modal

Search for: `openDatabaseActionMapping` in `builder.html`

### Step 2: Add Execution Conditions State

In the Alpine.js data:

```javascript
// Add to data() function
execution_conditions: [],
condition_logic: 'AND',
```

### Step 3: Add UI Section

After the field mappings section, add:

```html
<!-- Execution Conditions -->
<div class="mb-6">
    <div class="flex items-center justify-between mb-3">
        <div>
            <label class="block text-sm font-medium text-gray-700">Execution Conditions (Optional)</label>
            <p class="text-xs text-gray-500 mt-1">Only execute when these conditions are met. Leave empty to always execute.</p>
        </div>
        <button type="button" @click="addExecutionCondition()" 
                class="text-sm text-primary-600 hover:text-primary-700 font-medium">
            + Add Condition
        </button>
    </div>
    
    <!-- Condition Logic (show if 2+ conditions) -->
    <div x-show="execution_conditions.length > 1" class="mb-3">
        <select x-model="condition_logic" class="px-3 py-2 border rounded-lg text-sm">
            <option value="AND">AND - All conditions must be true</option>
            <option value="OR">OR - Any condition must be true</option>
        </select>
    </div>
    
    <!-- Conditions List -->
    <div class="space-y-3">
        <template x-for="(condition, index) in execution_conditions" :key="index">
            <div class="flex items-start gap-3 p-3 bg-blue-50 rounded-lg">
                <div class="flex-1 grid grid-cols-3 gap-3">
                    <select x-model="execution_conditions[index].form_field" 
                            class="px-3 py-2 border rounded-lg text-sm">
                        <option value="">Select field...</option>
                        <template x-for="field in currentMappingFormFields" :key="field.value">
                            <option :value="field.value" x-text="field.label"></option>
                        </template>
                    </select>
                    
                    <select x-model="execution_conditions[index].operator" 
                            class="px-3 py-2 border rounded-lg text-sm">
                        <option value="equals">Equals</option>
                        <option value="not_equals">Not Equals</option>
                        <option value="contains">Contains</option>
                        <option value="greater_than">Greater Than</option>
                        <option value="less_than">Less Than</option>
                        <option value="is_empty">Is Empty</option>
                        <option value="is_not_empty">Is Not Empty</option>
                        <!-- Add all 15 operators -->
                    </select>
                    
                    <input type="text" 
                           x-model="execution_conditions[index].value"
                           x-show="!['is_empty', 'is_not_empty'].includes(execution_conditions[index].operator)"
                           placeholder="Value"
                           class="px-3 py-2 border rounded-lg text-sm">
                </div>
                <button @click="execution_conditions.splice(index, 1)" 
                        class="p-2 text-gray-400 hover:text-red-600">
                    ✕
                </button>
            </div>
        </template>
        
        <div x-show="execution_conditions.length === 0" 
             class="text-sm text-gray-500 text-center py-4 border-2 border-dashed rounded-lg">
            No conditions. This action will always execute.
        </div>
    </div>
</div>
```

### Step 4: Add Helper Functions

```javascript
addExecutionCondition() {
    this.execution_conditions.push({
        form_field: '',
        operator: 'equals',
        value: ''
    });
},
```

### Step 5: Load/Save Conditions

In `openDatabaseActionMapping()`:
```javascript
// Load existing conditions from assignment
this.execution_conditions = JSON.parse(JSON.stringify(assignment.execution_conditions || []));
this.condition_logic = assignment.condition_logic || 'AND';
```

In `saveDatabaseActionMapping()`:
```javascript
// Include in save payload
const payload = {
    ...
    execution_conditions: this.execution_conditions,
    condition_logic: this.condition_logic
};
```

---

## API Endpoints

### Get Form Database Actions (with conditions)

```http
GET /api/forms/{form_id}/database-actions/
```

**Response:**
```json
{
  "data": [
    {
      "id": 1,
      "database_action": 5,
      "database_action_name": "CRM Sync",
      "field_mappings": [...],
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

### Update Form Database Action (with conditions)

```http
PATCH /api/forms/{form_id}/database-actions/{id}/
Content-Type: application/json

{
  "field_mappings": [...],
  "execution_conditions": [
    {"form_field": "plan", "operator": "equals", "value": "premium"}
  ],
  "condition_logic": "AND"
}
```

---

## Testing

### 1. Run Migration

```bash
cd backend
python manage.py migrate database_actions
```

### 2. Test API

```bash
# Get form database actions (should include execution_conditions)
curl -H "Authorization: Bearer TOKEN" \
  https://forms.newhaul.com.au/api/forms/21/database-actions/

# Update with conditions
curl -X PATCH \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"execution_conditions": [{"form_field": "plan", "operator": "equals", "value": "premium"}], "condition_logic": "AND"}' \
  https://forms.newhaul.com.au/api/forms/21/database-actions/1/
```

### 3. Test Execution

Submit form with different values and check logs:
- Conditions met → status: "success"
- Conditions not met → status: "skipped"

---

## Webhooks (Same Pattern)

The same pattern needs to be applied to webhooks:
- Move `execution_conditions` from `Webhook` to per-form webhook assignment
- OR: Keep on `Webhook` model but make them form-specific by checking against form fields

**Note:** Webhooks are already per-form (FK to Form), so conditions can stay on Webhook model. However, the UI should make it clear that field names must match the specific form's fields.

---

## Summary

✅ **Models Updated** - Conditions now on FormDatabaseAction  
✅ **Execution Logic** - Checks assignment.execution_conditions  
✅ **Serializers** - FormDatabaseAction includes conditions  
✅ **Migration** - Created  
✅ **Admin UI** - Removed (shouldn't be global)  
🚧 **Form Builder UI** - Needs to be added  

**Next Step:** Add conditions UI to form builder database action mapping modal.

# Cascading Dropdown Bug Fix - 2026-01-09

## Problem Summary

You reported two issues with cascading dropdowns on Form 12:
1. The "Filter by Question" dropdown selection was not saving
2. Cascading functionality was not working

## Root Causes Identified

### Bug #1: `parent_question_id` Being Cleared on Page Load

When you reloaded the form builder page, the `onDatasourceSelected()` function was inadvertently clearing the `parent_question_id` field even though the datasource hadn't actually changed.

**The Issue:**
- When a question with a configured datasource was loaded, the datasource selector would trigger its `@change` event
- The `onDatasourceSelected()` function had logic to clear `parent_question_id` when datasource changes
- However, it couldn't distinguish between "initial load" and "actual change"
- Result: Every time you opened the form builder, it cleared your saved `parent_question_id`

**Location:** `backend/templates/forms/builder.html` lines 5516-5534

### Bug #2: Datasource ID Inconsistency

The datasource ID was being stored in TWO places with different values:
- Model field: `Question.datasource_id = 2` 
- Config field: `Question.config.datasource_id = 7`

**The Issue:**
- The datasource selector in the UI was bound only to `config.datasource_id`
- The save logic prioritized the model field over the config field
- This created confusion about which datasource was actually in use
- For your Q710, it had datasource_id=2 in the model but datasource_id=7 in config

### Bug #3: Type Mismatch in "Filter by Question" Dropdown (Found during fix verification)

The `parent_question_id` was stored as a **string** `"709"` in the database, but the dropdown options used **number** `709` for values.

**The Issue:**
- Alpine.js `x-model` uses strict equality (`===`) for matching selected options
- String `"709"` !== Number `709`, so the option didn't appear selected
- The dropdown appeared blank even though a parent was configured

## What Was Fixed

### Fix #1: Smart Detection of Datasource Changes

Updated `onDatasourceSelected()` to distinguish between initial load and actual changes:

```javascript
// Now checks if this is first call (initial load) vs actual change
const isInitialLoad = this._lastDatasourceId === undefined;
const hasActuallyChanged = !isInitialLoad && this._lastDatasourceId !== currentDatasourceId;

// Only clear parent_question_id if datasource actually changed (not on initial load)
if (hasActuallyChanged && this.selectedQuestion?.config) {
    console.log('🔄 [Builder] Clearing parent_question_id due to datasource change');
    this.selectedQuestion.config.parent_question_id = null;
}
```

**Result:** Your `parent_question_id` setting now persists when you reload the page!

### Fix #2: Datasource ID Synchronization

Added three synchronization points:

**1. When datasource is selected:**
```javascript
// Sync model-level datasource_id with config value for consistency
if (this.selectedQuestion) {
    this.selectedQuestion.datasource_id = currentDatasourceId || null;
}
```

**2. When question is opened for editing:**
```javascript
// In selectQuestion() - Sync datasource_id fields
if (question.config.datasource_id && question.datasource_id !== question.config.datasource_id) {
    console.log(`🔧 [Builder] Syncing datasource_id: model=${question.datasource_id} -> config=${question.config.datasource_id}`);
    question.datasource_id = question.config.datasource_id;
}
```

**3. Added x-init to datasource selector:**
```html
<select x-model.number="selectedQuestion.config.datasource_id" 
        x-init="if (selectedQuestion?.config?.datasource_id) { _lastDatasourceId = selectedQuestion.config.datasource_id; }"
        @change="selectedQuestion.datasource_id = selectedQuestion.config.datasource_id; onDatasourceSelected(); saveForm()">
```

### Fix #3: Type Normalization for "Filter by Question" Dropdown

Added two mechanisms to handle type mismatches:

**1. Auto-convert string IDs to numbers on load:**
```javascript
x-init="
    // Normalize parent_question_id type: convert string numbers to actual numbers
    if (selectedQuestion?.config?.parent_question_id && typeof selectedQuestion.config.parent_question_id === 'string') {
        const numId = parseInt(selectedQuestion.config.parent_question_id);
        if (!isNaN(numId) && String(numId) === selectedQuestion.config.parent_question_id) {
            selectedQuestion.config.parent_question_id = numId;
        }
    }
"
```

**2. Explicit :selected binding with loose equality:**
```html
<option :value="q.id || q._tempId" 
        :selected="selectedQuestion.config.parent_question_id == (q.id || q._tempId)"
        x-text="q.label || 'Untitled Question'">
</option>
```

The loose equality (`==`) allows type coercion as a fallback if normalization fails.

### Fix #4: Database Cleanup

Fixed your existing Q710 to have consistent values:

**Datasource ID:**
- **Before:** model=2, config=7 (mismatch!)
- **After:** model=7, config=7 (consistent!)

**Parent Question ID:**
- **Before:** `"709"` (string)
- **After:** `709` (number)

**Result:** Dropdown now correctly shows "Q709: Employee Name" as selected! ✅

## Current State of Form 12

### Question 709 (Parent Question)
- **Type:** dropdown_dynamic
- **Label:** Employee Name
- **Datasource:** #6 "employees" (returns employee ID as value)
- **Parent:** None (this is the parent)

### Question 710 (Child/Cascading Question)  
- **Type:** dropdown_dynamic
- **Label:** New Dynamic Dropdown
- **Datasource:** #7 "employee_number" (has `parent_column='emp_id'`)
- **Parent:** Q709 ✅ **Now properly saved!**

## How It Works Now

1. **Designer Experience (Form Builder):**
   - Select datasource #7 (employee_number) for Q710
   - The "Filter by Question" section appears (because datasource has `parent_column`)
   - Select Q709 as the parent question
   - Save - your selection persists!
   - Reload page - your selection is still there! ✅

2. **End User Experience (Public Form):**
   - User sees Q709 "Employee Name" dropdown
   - User selects an employee (e.g., ID "123")
   - Q710 "New Dynamic Dropdown" automatically fetches options with:
     ```
     GET /api/public/datasources/7/options/?parent_value=123
     ```
   - Backend executes:
     ```sql
     SELECT emp_no AS value, emp_no AS label 
     FROM v_employee_join 
     WHERE emp_id = '123'
     ```
   - Q710 dropdown populates with filtered results

## Testing Recommendations

1. **Test in Builder:**
   - Open form 12 in builder
   - Click Q710 to edit
   - Verify "Filter by Question" shows "Q709: Employee Name" selected
   - Change it to different value, save, reload - should persist
   - Check browser console for sync messages: `🔧 [Builder] Syncing datasource_id...`

2. **Test on Public Form:**
   - Open form 12 as a public form
   - Select an employee in Q709
   - Verify Q710 automatically loads filtered options
   - Check browser console for: `🔗 [Cascading Q710] Parent value changed...`

3. **Verify Database Schema Match:**
   - Ensure `v_employee_join.emp_id` corresponds to `employees.id`
   - Verify datasource #7's `parent_column='emp_id'` is correct
   - Check that both datasources use the same database connection

## Files Modified

- `backend/templates/forms/builder.html`
  - Updated `onDatasourceSelected()` function (lines ~5516-5543) - smart change detection
  - Updated datasource selector with x-init (lines ~1400-1409) - prevent false triggers
  - Updated `selectQuestion()` function (lines ~6061-6080) - datasource_id sync
  - Updated "Filter by Question" dropdown (lines ~1466-1491) - type normalization & :selected binding

## Database Changes

- Updated `Question` ID 710:
  - Set `datasource_id = 7` (was 2) - synced with config
  - Set `parent_question_id = 709` as number (was "709" as string) - fixed type mismatch

---

## Issue #2: Cascading Returns 0 Results (2026-01-09)

### Problem

Cascading was triggering correctly, but the child dropdown (Q710) was returning 0 results when parent value changed.

**Console logs showed:**
```
🔗 [Cascading Q710] Parent value changed: "undefined" → "823"
🌐 [Dynamic Dropdown Q710] Fetching from: /api/public/datasources/7/options/?parent_value=823
📥 [Dynamic Dropdown Q710] Response data: Object
✅ [Dynamic Dropdown Q710] Loaded 0 options
```

### Root Cause: Column Mismatch

The parent and child datasources were using **different column types**:

**Parent (Datasource 6 - employees table):**
- Query: `SELECT id AS value, ...`
- Returns: `id = 823` (numeric primary key)

**Child (Datasource 7 - v_employee_join view):**
- Parent column: `emp_id`
- Expects: `emp_id = 'R000654'` (string employee identifier)

When user selected employee, parent returned `823`, child queried for `emp_id = 823`, found nothing.

**Database structure:**
```
employees table:
  - id: 823 (primary key)
  - emp_id: 'R000654' (employee identifier)
  - first_name: 'Abi Waqas'
  
v_employee_join view:
  - emp_id: 'R000654' (matches employees.emp_id, NOT employees.id!)
  - emp_no: '000654'
```

### Fix Applied

Updated Datasource 6 query to return `emp_id` instead of `id`:

**Before:**
```sql
SELECT id AS `value`, CONCAT(first_name, ' ', surname) AS label 
FROM employees 
WHERE regrettable_loss IS NULL 
ORDER BY label
```

**After:**
```sql
SELECT emp_id AS `value`, CONCAT(first_name, ' ', surname) AS label 
FROM employees 
WHERE regrettable_loss IS NULL 
ORDER BY label
```

### Result

Now when user selects an employee:
1. Parent returns: `emp_id = 'R000654'`
2. Child queries: `/api/public/datasources/7/options/?parent_value=R000654`
3. Backend executes: `SELECT ... FROM v_employee_join WHERE emp_id = 'R000654'`
4. **Returns matching results!** ✅

---

**Status:** ✅ FIXED - Cascading dropdowns now save and work properly with correct data!

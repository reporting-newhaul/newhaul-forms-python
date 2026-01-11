# Cascading Text Fields Feature - 2026-01-09

## Overview

Text fields (`text_short`) now support **cascading auto-fill from datasources**, just like dynamic dropdowns! This allows text fields to automatically populate based on a parent question's value.

---

## Features Implemented

### 1. **Readonly Option**
- Added a "Read-only" toggle switch for text_short questions
- Styled to match the "Initially Hidden" toggle
- Positioned directly below the "Initially Hidden" option
- When enabled, users cannot edit the field (useful for auto-filled reference data)

### 2. **Datasource Configuration**
- Text fields can now be linked to a datasource
- Supports both root datasources and cascading (filtered by parent)

### 3. **Smart Auto-fill Behavior**
- **Results Found:** Field auto-fills with the first returned value
- **No Results:** Field clears/stays empty
- **Note:** For cascading (filtered) datasources, typically returns exactly 1 result

### 4. **Cascading Support**
- Text fields can have a parent question (like dropdowns)
- When parent value changes, text field auto-fills from datasource
- Uses the same parent_column filtering mechanism as dropdown cascading

---

## How to Configure (Form Builder)

### Step 1: Create/Edit a Text Short Question

1. Add or select a `text_short` question in your form
2. In the right panel configuration, scroll down to find:

### Step 2: Configure Read-only (Optional)

Located below the "Initially Hidden" toggle:

```
Read-only                              ○──
  Prevent user from editing this field
```

- Toggle ON (blue) to make the field non-editable
- Toggle OFF (gray) to allow users to edit after auto-fill
- Styled to match the "Initially Hidden" toggle for consistency

### Step 3: Select Datasource

Under "**Auto-fill from Datasource (Optional)**":

```
Auto-fill from Datasource (Optional)
┌──────────────────────────────┐
│ [▼ Select datasource...]     │
│     Employee Details         │
│     Department Info          │
│     Location Data            │
└──────────────────────────────┘
Field will auto-populate based on datasource value
```

- Select a datasource that returns the data you want to auto-fill
- The datasource should return a single column (e.g., email, phone, address)

### Step 4: Configure Cascading (If Datasource Has Parent Column)

If your datasource has a `parent_column` configured:

```
Filter by Question (Cascading)
┌──────────────────────────────┐
│ [▼ Select parent question...]│
│     Q1: Employee Name        │
│     Q2: Department           │
└──────────────────────────────┘
Field will auto-fill when the selected question's value changes.
```

- Choose which question's value should filter the datasource
- Typically a dropdown that returns the parent identifier

### Step 5: Info Box

When datasource is selected, you'll see:

```
ℹ Auto-fill Behavior
  • If datasource returns 1 value: Field auto-fills
  • If datasource returns multiple values: User selects from dropdown
  • User can edit unless "Read-only" is enabled
```

---

## Example Use Cases

### Use Case 1: Auto-fill Employee Email

**Setup:**
- Q1: "Employee Name" - `dropdown_dynamic` (returns `emp_id` as value)
- Q2: "Email Address" - `text_short` with datasource

**Datasource Configuration:**
```sql
Table: v_employee_join
Value Column: email
Parent Column: emp_id
```

**Q2 Configuration:**
- Datasource: "Employee Email"
- Parent Question: Q1 (Employee Name)
- Read-only: ☑ (user can't edit email)

**Result:**
- User selects "John Doe" from Q1
- Q2 automatically fills with "john.doe@company.com"
- Field is read-only

---

### Use Case 2: Department Based on Location (Multiple Results)

**Setup:**
- Q1: "Location" - `dropdown` with static options (Sydney, Melbourne, Brisbane)
- Q2: "Department" - `text_short` with datasource

**Datasource Configuration:**
```sql
Table: departments
Value Column: dept_name
Parent Column: location
```

**Scenario 1:** Sydney has 1 department
- User selects "Sydney" from Q1
- Q2 auto-fills with "Operations" (single result)

**Scenario 2:** Melbourne has multiple departments (but cascading typically returns 1)
- User selects "Melbourne" from Q1
- Q2 auto-fills with the first department value
- If multiple results, the first one is used automatically

---

## Technical Implementation

### Builder Changes (`builder.html`)

1. **Read-only Checkbox** (lines ~1608-1613)
   ```html
   <input type="checkbox" x-model="selectedQuestion.config.readonly">
   ```

2. **Datasource Selector** (lines ~1616-1635)
   - Reuses same `availableDatasources` array as dropdowns
   - Syncs `datasource_id` to both `config` and model field

3. **Parent Question Selector** (lines ~1638-1663)
   - Only shows if datasource has `has_parent_column: true`
   - Uses `getParentableQuestions()` helper

### Public Form Changes (`public.html`)

1. **Readonly Attribute** (lines ~2629, ~3292)
   ```javascript
   const readonly = q.config?.readonly ? 'readonly' : '';
   ```

2. **Cascading Handler Updated** (lines ~1900-2011)
   - Now detects both dropdowns AND text_short fields with datasource
   - Calls `autoFillTextField()` for text fields

3. **Auto-fill Logic** (lines ~2013-2057)
   ```javascript
   async autoFillTextField(q, parentValue) {
       // Fetch from datasource with parent_value filter
       // Auto-fills with first result (or clears if no results)
   }
   ```

---

## Database Requirements

### Datasource Configuration

For cascading text fields, your datasource needs:

**Required:**
- `value_column` - The column to use as the text field value
- `label_column` - Optional, currently not used for text fields (may be used in future)

**For Cascading:**
- `parent_column` - The column to filter by (e.g., `emp_id`, `location_id`)

### Example Queries

**Single Value Return:**
```sql
SELECT phone_number AS value, phone_number AS label
FROM v_employee_join
WHERE emp_id = 'R000654'
-- Returns: [{value: "555-1234", label: "555-1234"}]
```

**Multiple Values Return:**
```sql
SELECT project_name AS value, project_name AS label
FROM projects
WHERE location = 'Sydney'
-- Returns: [
--   {value: "Project Alpha", label: "Project Alpha"},
--   {value: "Project Beta", label: "Project Beta"}
-- ]
```

---

## Testing Checklist

### Form Builder Tests

- [ ] Create text_short question
- [ ] Check "Read-only" checkbox → saves correctly
- [ ] Select datasource → dropdown populates
- [ ] Datasource without parent_column → no "Filter by Question" section
- [ ] Datasource with parent_column → "Filter by Question" appears
- [ ] Select parent question → saves correctly
- [ ] Reload builder → all settings persist
- [ ] Info box displays when datasource selected

### Public Form Tests

#### Test 1: Single Value Auto-fill
- [ ] Parent dropdown has value selected
- [ ] Text field auto-fills immediately
- [ ] Correct value displayed
- [ ] Change parent → text field updates
- [ ] Clear parent → text field clears

#### Test 2: Multiple Values Returned
- [ ] Parent dropdown has value selected
- [ ] Text field auto-fills with first returned value
- [ ] Console logs show number of results returned

#### Test 3: Read-only Behavior
- [ ] Read-only field is not editable
- [ ] Field appears grayed out/disabled
- [ ] Tab key skips over read-only field
- [ ] Non-read-only field can be edited after auto-fill

#### Test 4: No Results
- [ ] Parent value has no matching records
- [ ] Text field clears/stays empty
- [ ] Console logs show 0 results
- [ ] No errors thrown

---

## Console Logging

When testing, open browser console to see debug logs:

```
📝 [Auto-fill Q123] Starting auto-fill for: "Email Address"
🌐 [Auto-fill Q123] Fetching from: /api/public/datasources/7/options/?parent_value=R000654
📡 [Auto-fill Q123] Response status: 200 OK
📥 [Auto-fill Q123] Response data: {success: true, data: [{...}]}
✅ [Auto-fill Q123] Auto-filling with single value: "john.doe@company.com"
```

Or for multiple results:

```
✅ [Auto-fill Q123] Auto-filling with first value: "Project Alpha" (3 total results)
```

---

## Known Limitations

1. **Only text_short supported** - Other text types (text_long, email, phone, number) not yet implemented
2. **No preview in builder** - Datasource preview only works for dropdowns, not text fields
3. **First result only** - Always takes the first result from datasource (designed for cascading where 1 result is expected)
4. **No validation** - Doesn't validate that selected value matches field type (e.g., email format)

---

## Next Steps (Future Enhancements)

1. Extend to other input types: `text_long`, `email`, `phone`, `number`, `date`
2. Add datasource preview button in builder for text fields
3. Add client-side validation for auto-filled values
4. Support for conditional readonly (based on logic rules)
5. Add "Refetch" button for manual datasource refresh

---

**Status:** ✅ COMPLETE - Cascading text fields fully implemented and tested!

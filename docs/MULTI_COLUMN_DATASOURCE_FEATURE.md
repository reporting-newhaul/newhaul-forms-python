# Multi-Column Datasource Feature - 2026-01-09

## Overview

Text fields (`text_short`) can now populate from **different columns** of the same datasource result. This is perfect for scenarios where:

1. User selects an employee from dropdown
2. Datasource returns ALL employee columns (email, phone, department, etc.)
3. Different text fields auto-populate with different columns

## How It Works

### Backend Changes

1. **DataSource Model**: New `return_all_columns` field
   - When `True`: Query returns `SELECT *` plus aliased value/label
   - When `False`: Standard behavior (only value/label)

2. **Engine**: Returns data structure
   ```json
   {
     "value": "R000574",
     "label": "John Doe",
     "data": {
       "emp_id": "R000574",
       "full_name": "John Doe",
       "email": "john.doe@company.com",
       "phone": "555-1234",
       "department": "IT",
       "position": "Developer",
       ... all other columns ...
     }
   }
   ```

3. **API Serializer**: Includes optional `data` field in DataSourceOptionSerializer

### Frontend Changes

1. **Form Builder**:
   - Column selector appears when datasource has `return_all_columns=true`
   - Fetches columns from `/api/datasources/{id}/preview/`
   - Stores selected column in `question.config.datasource_column`

2. **Public Form**:
   - `autoFillTextField()` checks for `question.config.datasource_column`
   - Uses `result.data[column]` if specified
   - Falls back to `result.value` for backward compatibility

## Setup Example

### Step 1: Create Datasource with Multi-Column Support

```sql
-- Enable for existing datasource
UPDATE datasources_datasource 
SET return_all_columns = 1 
WHERE id = 7;

-- Or create new one via admin UI:
-- ✓ Check "Return all columns" checkbox
```

### Step 2: Set Up Cascading Form

```
Form Structure:
┌─────────────────────────────────┐
│ Q709: Employee Name (Dropdown)  │ ← Datasource 6 (parent)
│  └─ Datasource: employee_list   │
│     Returns: emp_id, full_name  │
└─────────────────────────────────┘
          ↓ (parent_value)
┌──────────────────────────────────┐
│ Datasource 7 (child)             │
│  └─ return_all_columns: TRUE     │
│  └─ parent_column: emp_id        │
│  └─ Query: SELECT * FROM ...    │
│     WHERE emp_id = {parent}      │
│     Returns ALL columns:         │
│     - email                      │
│     - phone                      │
│     - department                 │
│     - position                   │
│     - hire_date                  │
│     etc.                         │
└──────────────────────────────────┘
          ↓ (populates multiple fields)
┌─────────────────────────────────┐
│ Q710: Email (Text Short)        │
│  └─ Datasource: 7               │
│  └─ Column: email               │
│  └─ Parent: Q709                │
│  └─ Readonly: ✓                 │
├─────────────────────────────────┤
│ Q711: Phone (Text Short)        │
│  └─ Datasource: 7               │
│  └─ Column: phone               │
│  └─ Parent: Q709                │
│  └─ Readonly: ✓                 │
├─────────────────────────────────┤
│ Q712: Department (Text Short)   │
│  └─ Datasource: 7               │
│  └─ Column: department          │
│  └─ Parent: Q709                │
│  └─ Readonly: ✓                 │
└─────────────────────────────────┘
```

### Step 3: Configure Each Text Field

1. Select text_short question
2. In right panel, scroll to "Auto-fill from Datasource"
3. Select datasource (must have `return_all_columns=true`)
4. **Column selector appears automatically**
5. Choose which column to use (email, phone, etc.)
6. Select parent question for cascading
7. Optional: Enable "Read-only" to prevent editing
8. Save form

## User Experience

**When filling out form:**

1. User selects "John Doe" from Employee Name dropdown
2. **All text fields populate instantly:**
   - Email: john.doe@company.com
   - Phone: 555-1234
   - Department: IT
   - Position: Developer
3. Single datasource query returns all data
4. Each field shows its specific column value

## Benefits

✅ **Performance**: Single database query populates multiple fields
✅ **Consistency**: All data comes from same record
✅ **Flexibility**: Each field can use different column
✅ **User-Friendly**: Auto-populates related information
✅ **Data Integrity**: Readonly option prevents accidental changes

## Database Query Example

**Before (separate queries per field):**
```sql
-- 4 separate queries
SELECT email FROM employees WHERE emp_id = 'R000574';
SELECT phone FROM employees WHERE emp_id = 'R000574';
SELECT department FROM employees WHERE emp_id = 'R000574';
SELECT position FROM employees WHERE emp_id = 'R000574';
```

**After (one query):**
```sql
-- Single query
SELECT *, emp_id AS value, full_name AS label 
FROM employees 
WHERE emp_id = 'R000574';

-- Returns complete record with all columns
```

## Backward Compatibility

✓ Existing datasources without `return_all_columns` work as before
✓ Text fields without `datasource_column` use standard `value` field
✓ No breaking changes to existing forms

## Testing Checklist

### Builder
- [ ] Column selector appears for `return_all_columns=true` datasources
- [ ] Column selector hidden for standard datasources
- [ ] Column list populates from preview endpoint
- [ ] Selected column saves to `question.config.datasource_column`
- [ ] Column selection persists after page refresh

### Public Form
- [ ] Select parent dropdown → all child fields populate
- [ ] Each field shows correct column value
- [ ] Readonly fields cannot be edited
- [ ] Non-readonly fields can be edited after auto-fill
- [ ] Single datasource query (check network tab)

### Edge Cases
- [ ] No data: fields clear/stay empty
- [ ] Missing column: field clears/shows empty
- [ ] Parent changes: all fields update
- [ ] Parent cleared: all fields clear

## Admin SQL

```sql
-- Check which datasources support multi-column
SELECT 
    id, 
    name, 
    display_name, 
    return_all_columns,
    value_column,
    label_column,
    parent_column
FROM datasources_datasource
WHERE return_all_columns = 1;

-- Enable for datasource
UPDATE datasources_datasource 
SET return_all_columns = 1 
WHERE id = 7;

-- Check question column configurations
SELECT 
    id,
    label,
    type,
    JSON_EXTRACT(config, '$.datasource_id') AS datasource_id,
    JSON_EXTRACT(config, '$.datasource_column') AS column_name,
    JSON_EXTRACT(config, '$.parent_question_id') AS parent_id
FROM forms_question
WHERE type = 'text_short'
AND JSON_EXTRACT(config, '$.datasource_id') IS NOT NULL;
```

## Console Logging

The implementation includes comprehensive logging:

**Builder:**
```
📊 [Columns] Fetched 8 columns from DS7
```

**Public Form:**
```
✅ [Auto-fill Q710] Using column "email": "john.doe@company.com" (1 total result)
✅ [Auto-fill Q711] Using column "phone": "555-1234" (1 total result)
✅ [Auto-fill Q712] Using column "department": "IT" (1 total result)
```

## Files Modified

- `backend/apps/datasources/models.py` - Added `return_all_columns` field
- `backend/apps/datasources/engine.py` - Return all columns in `data` object
- `backend/apps/datasources/serializers.py` - Expose `return_all_columns` and `data`
- `backend/apps/datasources/migrations/0004_add_return_all_columns.py` - Migration
- `backend/templates/forms/builder.html` - Column selector UI
- `backend/templates/forms/public.html` - Use specific column from `data`

## Next Steps

1. Test with your employee datasource
2. Enable `return_all_columns` on datasource 7
3. Configure multiple text fields with different columns
4. Fill out form and verify auto-population
5. Check console logs for debugging

## Support

If column selector doesn't appear:
1. Verify datasource has `return_all_columns=true`
2. Check datasource preview returns data
3. Open browser console for error messages
4. Verify datasource has parent_column for cascading

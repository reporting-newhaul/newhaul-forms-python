# Database Actions
<!-- Updated: 2026-01-15 -->

Write form submission data to external databases with transformations and conditional logic.

---

## Overview

| Feature | Details |
|---------|---------|
| **Operations** | INSERT, UPDATE, UPSERT, BULK INSERT |
| **Transformations** | 27 types (trim, format_phone, hash, etc.) |
| **Conditions** | 15 operators with AND/OR logic |
| **Security** | Parameterized queries, SQL injection prevention |

---

## Admin UI

**URL:** `/data-management/database-actions/`

- Create/edit database actions
- Configure field mappings
- Test with dry-run (SQL preview)
- View execution logs

---

## API Endpoints

### Admin API
```
GET    /api/admin/database-actions/           # List all
POST   /api/admin/database-actions/           # Create
GET    /api/admin/database-actions/{id}/      # Details
PUT    /api/admin/database-actions/{id}/      # Update
DELETE /api/admin/database-actions/{id}/      # Delete
POST   /api/admin/database-actions/{id}/test/ # Dry-run test
```

### Form Builder API
```
GET    /api/forms/{id}/database-actions/              # List assignments
POST   /api/forms/{id}/database-actions/              # Assign action
DELETE /api/forms/{id}/database-actions/{id}/         # Remove
GET    /api/forms/{id}/database-actions/available/    # Available actions
GET    /api/forms/{id}/database-actions/{id}/logs/    # Execution logs
```

---

## Data Transformations

| Category | Types |
|----------|-------|
| **String** | trim, lowercase, uppercase, capitalize, title_case, slug, remove_spaces, alphanumeric_only, strip_html, truncate |
| **Phone** | remove_non_numeric, format_phone, add_country_code |
| **Email/URL** | validate_email, ensure_protocol, remove_protocol, extract_domain |
| **Date** | format_date, parse_date, add_days |
| **JSON** | json_encode, json_extract |
| **Custom** | replace, prefix, suffix, regex_replace, hash |

---

## Condition Operators

| Category | Operators |
|----------|-----------|
| **Equality** | equals, not_equals |
| **String** | contains, not_contains, starts_with, ends_with |
| **Empty** | is_empty, is_not_empty |
| **Numeric** | greater_than, less_than, greater_or_equal, less_or_equal |
| **Lists** | in_list, not_in_list |
| **Advanced** | regex_match |
| **Logic** | AND, OR combinators |

---

## Configuration Example

```json
{
  "name": "Contact Form → CRM",
  "datasource": 1,
  "operation_type": "INSERT",
  "target_table": "crm_contacts",
  
  "execution_conditions": [
    {"form_field": "consent", "operator": "equals", "value": "yes"}
  ],
  "condition_logic": "AND",
  
  "field_mappings": [
    {
      "form_field": "email",
      "db_column": "email",
      "transformations": [
        {"type": "trim"},
        {"type": "lowercase"},
        {"type": "validate_email"}
      ]
    },
    {
      "form_field": "phone",
      "db_column": "phone_number",
      "transformations": [
        {"type": "remove_non_numeric"},
        {"type": "format_phone", "format": "+1-###-###-####"}
      ]
    },
    {
      "static_value": "CURRENT_TIMESTAMP",
      "db_column": "created_at",
      "is_function": true
    }
  ]
}
```

**Result:**
```
Input:     "  JOHN@EXAMPLE.COM  ", "(555) 123-4567"
Transform: "john@example.com", "+1-555-123-4567"
SQL:       INSERT INTO crm_contacts (email, phone_number, created_at)
           VALUES ('john@example.com', '+1-555-123-4567', CURRENT_TIMESTAMP)
```

---

## Empty Value Handling

**Added:** 2026-01-15

Database actions now automatically skip empty values to prevent type errors (e.g., inserting `""` into INT columns).

### Default Behavior

By default, empty values are **automatically skipped**:
- `None` values
- Empty strings (`""`)
- Whitespace-only strings (`"   "`)

This prevents MySQL errors like:
```
Incorrect integer value: '' for column `role_id` (INT)
```

### Configuration

Control this behavior per field mapping with `skip_if_empty`:

```json
{
  "field_mappings": [
    {
      "form_field": "role_name",
      "db_column": "role_id",
      "skip_if_empty": true   // Default: true (skip empty values)
    },
    {
      "form_field": "notes",
      "db_column": "notes",
      "skip_if_empty": false  // Force include even if empty (for TEXT columns)
    }
  ]
}
```

### Use Cases

**When to use `skip_if_empty: true` (default):**
- INT, BIGINT, DECIMAL columns (required for numeric types)
- DATE, DATETIME, TIMESTAMP columns
- Foreign key columns (e.g., `role_id`, `user_id`)
- Conditionally hidden fields that may not be populated

**When to use `skip_if_empty: false`:**
- TEXT, VARCHAR columns where empty string is valid
- When you explicitly want to insert `NULL` or `""` for all submissions

### Example: Conditionally Hidden Field

**Problem:** Role field is conditionally hidden, submits `""` when hidden.

**Solution:** Automatic empty value skipping (no configuration needed).

```json
{
  "form_field": "role_name",
  "db_column": "role_id",
  // skip_if_empty defaults to true - empty values automatically skipped
}
```

**Behavior:**
- If `role_name` has value: Inserts the value
- If `role_name` is empty: Skips field (doesn't include in INSERT)
- Database uses default value or NULL (based on column definition)

---

## Files

```
backend/apps/database_actions/
├── models.py           # DatabaseAction, FormDatabaseAction, DatabaseActionLog
├── transformations.py  # 27 transformation types
├── conditions.py       # 15 condition operators
├── sql_builder.py      # INSERT/UPDATE/UPSERT/BULK builders
├── serializers.py      # API serializers
├── views.py            # ViewSets
└── admin.py            # Django admin
```

---

## Execution Flow

1. Form submitted
2. Check conditions (AND/OR logic)
3. If conditions pass:
   - Map form fields to DB columns
   - Filter out empty values (skip_if_empty)
   - Apply transformations in order
   - Build SQL statement (parameterized, secure)
   - Execute query
   - Log result (success/failure, rows affected, timing)

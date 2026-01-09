# Database Actions v1.0 - Complete Specification
**Date:** 2026-01-07  
**Status:** ✅ **DESIGN COMPLETE - READY FOR IMPLEMENTATION**

---

## 🎯 v1.0 Complete Feature Set

### 6 Major Capabilities

1. **INSERT Operations** - Add single records
2. **UPDATE Operations** - Modify existing records with WHERE clauses
3. **UPSERT Operations** - Insert or update (MySQL & PostgreSQL)
4. **BULK INSERT Operations** - Mass import (up to 1000 rows)
5. **Data Transformations** - 20+ transformation types
6. **Conditional Execution** - Smart execution based on form data

---

## 🔄 Data Transformations

### 20+ Built-in Transformations

#### String Operations (10)
1. `trim` - Remove whitespace
2. `lowercase` - to lowercase
3. `uppercase` - TO UPPERCASE
4. `capitalize` - Capitalize Each Word
5. `title_case` - Smart Title Case
6. `slug` - url-safe-slug
7. `remove_spaces` - removeallspaces
8. `alphanumeric_only` - abc123
9. `strip_html` - Remove <tags>
10. `truncate` - Limit length...

#### Phone & Numbers (3)
11. `remove_non_numeric` - Extract digits
12. `format_phone` - +1-555-123-4567
13. `add_country_code` - Add prefix

#### Email & URL (4)
14. `validate_email` - Validate & normalize
15. `ensure_protocol` - Add https://
16. `remove_protocol` - Remove http://
17. `extract_domain` - Get domain

#### Date & Time (3)
18. `format_date` - Change format
19. `parse_date` - Parse to ISO
20. `add_days` - Date arithmetic

#### JSON (2)
21. `json_encode` - To JSON string
22. `json_extract` - Extract value

#### Custom (5)
23. `replace` - Find/replace
24. `prefix` - Add before
25. `suffix` - Add after
26. `regex_replace` - Advanced patterns
27. `hash` - MD5/SHA256

### Transformation Pipeline

Execute **in order**:
```
Input → Transform 1 → Transform 2 → Transform 3 → Output
```

### Example
```json
{
  "form_field": "email",
  "transformations": [
    {"type": "trim"},
    {"type": "lowercase"},
    {"type": "validate_email"}
  ]
}
```

Input: `"  JOHN@EXAMPLE.COM  "`  
Output: `"john@example.com"`

---

## 🎯 Conditional Execution

### 15+ Operators

#### Equality (2)
1. `equals` - Exact match
2. `not_equals` - Not equal

#### String Operations (4)
3. `contains` - Contains substring
4. `not_contains` - Doesn't contain
5. `starts_with` - Begins with
6. `ends_with` - Terminates with

#### Empty Checks (2)
7. `is_empty` - No value
8. `is_not_empty` - Has value

#### Numeric (4)
9. `greater_than` - >
10. `less_than` - <
11. `greater_or_equal` - >=
12. `less_or_equal` - <=

#### List Operations (2)
13. `in_list` - In array
14. `not_in_list` - Not in array

#### Advanced (1)
15. `regex_match` - Pattern matching

### Logic Operators
- **AND** - All conditions must be true
- **OR** - Any condition can be true

### Example
```json
{
  "execution_conditions": [
    {"form_field": "plan", "operator": "equals", "value": "premium"},
    {"form_field": "age", "operator": "greater_or_equal", "value": 18}
  ],
  "condition_logic": "AND"
}
```

Executes only if: plan = premium **AND** age >= 18

---

## 📊 v1.0 Feature Matrix

| Feature | Capability | Count |
|---------|-----------|-------|
| **Operation Types** | INSERT, UPDATE, UPSERT, BULK | 4 |
| **Databases** | MySQL, PostgreSQL | 2 |
| **Transformations** | String, Phone, Email, Date, etc. | 27 |
| **Condition Operators** | Equals, Contains, Greater, etc. | 15 |
| **Logic Operators** | AND, OR | 2 |
| **Security Layers** | Whitelists, Prepared Statements, etc. | 5 |

---

## 🎨 Real-World Use Cases

### 1. Premium User Onboarding
```
Conditions: plan = "premium" AND payment = "completed"
Operations: UPSERT user_profiles
Transformations: 
  - email: trim, lowercase, validate
  - username: lowercase, alphanumeric_only
  - phone: format_phone
```

### 2. Email List Import
```
Operation: BULK INSERT subscribers
Transformations:
  - emails: trim, lowercase, validate_email (each)
Max Rows: 1000
```

### 3. Regional Customer Routing
```
Conditions: country IN ["US", "CA", "MX"]
Operation: INSERT north_america_customers
Transformations:
  - phone: add_country_code(+1)
  - address: uppercase
```

### 4. Contact Normalization
```
Operation: UPSERT contacts (on email)
Transformations:
  - email: trim, lowercase
  - name: capitalize
  - company: uppercase
  - website: ensure_protocol
  - bio: strip_html, truncate(500)
```

### 5. Age-Restricted Registration
```
Conditions: age >= 18 AND email_verified = "yes"
Operation: INSERT users
Transformations:
  - username: lowercase, remove_spaces
  - password: hash(SHA256)
```

---

## 🛡️ Security Features

### 5-Layer Security

1. **Admin Control** - Only admins create actions
2. **Table Whitelist** - Explicitly allowed tables only
3. **Column Whitelist** - Per-action column permissions
4. **Prepared Statements** - SQL injection prevention
5. **Field Validation** - Form fields must exist

### Transformation Security
- **No code execution** - Only predefined transformations
- **Safe patterns** - Regex patterns validated
- **Length limits** - Prevent memory issues
- **Type validation** - Ensure correct data types

### Condition Security
- **No SQL in conditions** - Evaluated in application layer
- **Type-safe comparisons** - Prevent type juggling
- **Injection-proof** - Values parameterized

---

## 📝 Configuration Examples

### Minimal INSERT
```json
{
  "operation_type": "INSERT",
  "target_table": "contacts",
  "field_mappings": [
    {"form_field": "email", "db_column": "email"}
  ]
}
```

### Full-Featured UPSERT with Everything
```json
{
  "name": "Sync Verified Premium Users",
  "operation_type": "UPSERT",
  "target_table": "user_profiles",
  "upsert_unique_keys": ["email"],
  "upsert_on_conflict": "UPDATE",
  
  "execution_conditions": [
    {"form_field": "email_verified", "operator": "equals", "value": "yes"},
    {"form_field": "plan", "operator": "in_list", "value": ["premium", "enterprise"]},
    {"form_field": "age", "operator": "greater_or_equal", "value": 18}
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
      "form_field": "username",
      "db_column": "username",
      "transformations": [
        {"type": "lowercase"},
        {"type": "remove_spaces"},
        {"type": "alphanumeric_only"}
      ]
    },
    {
      "form_field": "bio",
      "db_column": "bio",
      "transformations": [
        {"type": "strip_html"},
        {"type": "trim"},
        {"type": "truncate", "max_length": 500}
      ]
    },
    {
      "form_field": "phone",
      "db_column": "phone",
      "transformations": [
        {"type": "remove_non_numeric"},
        {"type": "format_phone", "format": "+1-###-###-####"}
      ]
    },
    {
      "static_value": "CURRENT_TIMESTAMP",
      "db_column": "updated_at",
      "is_function": true
    }
  ],
  
  "allowed_columns": [
    "email", "username", "bio", "phone", "updated_at"
  ]
}
```

---

## ⚙️ Implementation Requirements

### Backend Components

1. **Models** (3 models)
   - DatabaseAction (global configuration)
   - FormDatabaseAction (form assignment)
   - DatabaseActionLog (execution history)

2. **Engines** (4 engines)
   - Transformation Engine (27 transformations)
   - Condition Engine (15 operators + AND/OR)
   - SQL Builder (4 operation types)
   - Execution Engine (transaction management)

3. **APIs** (2 API sets)
   - Admin API (create/edit actions)
   - Form Builder API (assign actions)

### Frontend Components

1. **Admin UI** (Data Management section)
   - Action list view
   - Action editor with:
     - Operation type selector
     - Field mapping builder
     - Transformation configurator
     - Condition builder
     - Test/dry-run tool
     - SQL preview

2. **Form Builder UI** (Webhooks modal)
   - Database Actions tab
   - Available actions dropdown
   - Assignment configuration
   - Execution history (combined with webhooks)

---

## ✅ v1.0 Completion Checklist

### Design Phase ✅
- [x] Architecture design
- [x] Model schema
- [x] API endpoints
- [x] UI mockups
- [x] Security model
- [x] Transformation specs
- [x] Condition specs
- [x] Use cases
- [x] Examples

### Implementation Phase (Pending)
- [ ] Backend models
- [ ] Transformation engine
- [ ] Condition engine
- [ ] SQL builders (4 types)
- [ ] Admin API
- [ ] Form Builder API
- [ ] Admin UI
- [ ] Webhooks modal integration
- [ ] Unit tests
- [ ] Integration tests
- [ ] Security tests
- [ ] Documentation

---

## 📊 Estimated Implementation Time

**Total: 8-12 hours**

| Component | Time |
|-----------|------|
| Models & Migrations | 2h |
| SQL Builders | 2h |
| Transformation Engine | 2h |
| Condition Engine | 1h |
| Admin API | 1.5h |
| Form Builder API | 1h |
| Admin UI | 2h |
| Webhooks Integration | 1.5h |
| Testing & Docs | 2h |

---

## 🎉 Why This is Powerful

### Complete Solution
- ✅ All CRUD operations (CREATE, UPDATE, UPSERT)
- ✅ Bulk operations (1000 rows)
- ✅ Data quality (27 transformations)
- ✅ Business logic (conditional execution)
- ✅ Multi-database (MySQL, PostgreSQL)

### Enterprise-Ready
- ✅ Security first (5 layers)
- ✅ Audit trail (full logging)
- ✅ Reusability (global actions)
- ✅ Availability control (like DataSources)
- ✅ Transaction safe (rollback on error)

### Developer-Friendly
- ✅ No SQL knowledge required (for users)
- ✅ Visual configuration (admin UI)
- ✅ Test before deploy (dry-run)
- ✅ SQL preview (transparency)
- ✅ Clear error messages

### User-Friendly
- ✅ Simple assignment (dropdown selection)
- ✅ Conditional logic (smart execution)
- ✅ Data validation (automatic)
- ✅ Execution history (visibility)
- ✅ Combined logs (webhooks + actions)

---

## 📚 Documentation

### Design Documents
1. **DATABASE_ACTIONS_DESIGN.md** - Complete technical specification
2. **DATABASE_ACTIONS_ARCHITECTURE_SUMMARY.md** - Architecture overview
3. **DATABASE_ACTIONS_V1_FEATURES.md** - Feature highlights
4. **DATABASE_ACTIONS_V1_COMPLETE_SPEC.md** - This document

### Key Sections
- Models & Schema
- Transformation Reference
- Condition Operators
- SQL Generation Logic
- Security Model
- API Endpoints
- UI Mockups
- Use Cases & Examples

---

## 🚀 Ready for Implementation

**Design Status:** ✅ **100% COMPLETE**

All components fully designed:
- ✅ 3 Database models
- ✅ 27 Transformation functions
- ✅ 15 Condition operators
- ✅ 4 SQL builders
- ✅ 2 API sets
- ✅ 2 UI sections
- ✅ 5 Security layers
- ✅ Full documentation

**Next Step:** Begin Phase 1 - Backend Models

---

**Let's build this powerful feature! 🎉**


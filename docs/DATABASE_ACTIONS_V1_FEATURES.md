# Database Actions v1.0 - Complete Feature Set
**Date:** 2026-01-07  
**Status:** ✅ **DESIGN COMPLETE - READY FOR IMPLEMENTATION**

---

## 🎯 v1.0 Core Capabilities

### Operation Types (4)
1. **INSERT** - Add new records
2. **UPDATE** - Modify existing records
3. **UPSERT** - Insert or update (deduplication)
4. **BULK INSERT** - Mass data import

### Advanced Features (2)
5. **Data Transformations** - Clean and format data (20+ transformations)
6. **Conditional Execution** - Execute only when conditions met

---

## 🎯 v1.0 Operation Types

### 1. **INSERT** - Add New Records
```sql
INSERT INTO customers (name, email, phone) 
VALUES ('John Doe', 'john@example.com', '555-1234')
```
- ✅ Single row insertion
- ✅ Static values supported
- ✅ Function values (NOW(), UUID(), etc.)
- ✅ Fails if duplicate key

### 2. **UPDATE** - Modify Existing Records
```sql
UPDATE orders 
SET status = 'shipped', tracking_no = 'ABC123', updated_at = NOW()
WHERE order_id = '12345' AND customer_email = 'john@example.com'
```
- ✅ Multiple SET clauses
- ✅ Complex WHERE conditions (AND/OR)
- ✅ Multiple operators (=, !=, <, >, LIKE, IN)
- ✅ Updates 0+ rows (not an error)

### 3. **UPSERT** - Insert or Update (NEW in v1.0!)
```sql
-- MySQL
INSERT INTO users (email, name, phone) 
VALUES ('john@example.com', 'John Doe', '555-1234')
ON DUPLICATE KEY UPDATE 
  name = VALUES(name), 
  phone = VALUES(phone), 
  updated_at = NOW()

-- PostgreSQL
INSERT INTO users (email, name, phone) 
VALUES ('john@example.com', 'John Doe', '555-1234')
ON CONFLICT (email) 
DO UPDATE SET 
  name = EXCLUDED.name, 
  phone = EXCLUDED.phone, 
  updated_at = NOW()
```
- ✅ Prevents duplicates
- ✅ Multi-column unique keys
- ✅ MySQL & PostgreSQL support
- ✅ Conflict resolution: UPDATE or IGNORE
- ✅ Perfect for data synchronization

### 4. **BULK INSERT** - Mass Data Import (NEW in v1.0!)
```sql
INSERT INTO subscribers (email, list, subscribed_at) VALUES
  ('john@example.com', 'newsletter', NOW()),
  ('jane@example.com', 'newsletter', NOW()),
  ('bob@example.com', 'newsletter', NOW()),
  ('alice@example.com', 'newsletter', NOW())
  -- ... up to 1000 rows
```
- ✅ Multiple rows from single field
- ✅ Configurable separators (newline, comma, semicolon)
- ✅ Safety limits (max 1000 rows)
- ✅ Empty value filtering
- ✅ All-or-nothing transaction

---

## 🔑 Key Features

### Security (5 Layers)
1. **Admin Control** - Only admins create actions
2. **Table Whitelist** - Only specified tables accessible
3. **Column Whitelist** - Per-action column permissions
4. **Prepared Statements** - SQL injection prevention
5. **Field Validation** - Form fields must exist

### Flexibility
- ✅ Static values (hardcoded)
- ✅ Form field values (dynamic)
- ✅ SQL functions (NOW(), UUID(), CONCAT())
- ✅ Conditional execution (trigger events)
- ✅ Error handling strategies (STOP/CONTINUE/ROLLBACK)

### Observability
- ✅ Full execution logging
- ✅ SQL statement capture
- ✅ Error messages
- ✅ Execution timing
- ✅ Rows affected count
- ✅ Combined webhook + DB action history

### Usability
- ✅ Admin creates once, users reuse
- ✅ Availability control (like DataSources)
- ✅ Visual field mapping builder
- ✅ Test/dry-run mode
- ✅ SQL preview
- ✅ Integrated with Webhooks modal

---

## 🎨 UPSERT Use Cases

### 1. User Profile Synchronization
**Problem:** Form submissions create duplicate user records  
**Solution:** UPSERT on email address
```json
{
  "operation_type": "UPSERT",
  "upsert_unique_keys": ["email"],
  "upsert_on_conflict": "UPDATE"
}
```
**Result:** First submission creates user, subsequent submissions update

### 2. Product Catalog Updates
**Problem:** Product data comes from multiple sources  
**Solution:** UPSERT on SKU
```json
{
  "operation_type": "UPSERT",
  "upsert_unique_keys": ["sku"],
  "upsert_on_conflict": "UPDATE"
}
```
**Result:** Product info always up-to-date

### 3. Inventory Tracking
**Problem:** Stock levels need updating per warehouse  
**Solution:** UPSERT on (product_id, warehouse_id)
```json
{
  "operation_type": "UPSERT",
  "upsert_unique_keys": ["product_id", "warehouse_id"],
  "upsert_on_conflict": "UPDATE"
}
```
**Result:** Accurate multi-location inventory

### 4. Event Registrations
**Problem:** Users need to update their registration  
**Solution:** UPSERT on (event_id, email)
```json
{
  "operation_type": "UPSERT",
  "upsert_unique_keys": ["event_id", "email"],
  "upsert_on_conflict": "UPDATE"
}
```
**Result:** Re-registration updates details

### 5. Customer Contact Deduplication
**Problem:** Multiple contact forms create duplicate leads  
**Solution:** UPSERT on email, prefer latest data
```json
{
  "operation_type": "UPSERT",
  "upsert_unique_keys": ["email"],
  "upsert_on_conflict": "UPDATE"
}
```
**Result:** Single customer record, always current

---

## 📦 BULK INSERT Use Cases

### 1. Email List Import
**Form Field:** Textarea with emails (one per line)
```
john@example.com
jane@example.com
bob@example.com
```
**Configuration:**
```json
{
  "operation_type": "BULK_INSERT",
  "bulk_field_separator": "\n",
  "field_mappings": [
    {"form_field": "email_list", "db_column": "email", "is_bulk": true},
    {"static_value": "newsletter", "db_column": "list_type"},
    {"static_value": "NOW()", "db_column": "subscribed_at", "is_function": true}
  ]
}
```
**Result:** 3 subscriber records created instantly

### 2. Bulk User Registration
**Form Field:** CSV with user data
```
john@example.com,John,Doe
jane@example.com,Jane,Smith
```
**Configuration:** Split by newline, then parse CSV per row  
**Result:** Multiple user accounts created

### 3. Tag/Category Assignment
**Form Field:** Comma-separated tags
```
javascript,react,nodejs,typescript
```
**Configuration:**
```json
{
  "bulk_field_separator": ",",
  "field_mappings": [
    {"form_field": "tags", "db_column": "tag_name", "is_bulk": true},
    {"form_field": "post_id", "db_column": "post_id"}
  ]
}
```
**Result:** 4 tag associations created

### 4. Batch Product Upload
**Form Field:** SKU list (newline-separated)
```
SKU001
SKU002
SKU003
```
**Result:** Inventory records initialized for all SKUs

### 5. Bulk Coupon Generation
**Form Field:** Coupon codes (one per line)
```
SAVE10
WELCOME2024
FREESHIP
```
**Result:** Multiple coupon records created

---

## 🛡️ Bulk Operation Safety

### Row Limits
- **Default:** 1000 rows maximum
- **Configurable:** Admin can set per-action
- **Purpose:** Prevent abuse, timeout protection

### Validation
- ✅ Empty rows filtered out
- ✅ Whitespace trimmed
- ✅ Duplicate detection (optional)
- ✅ Format validation (email, URL, etc.)

### Transaction Safety
- ✅ All-or-nothing insert
- ✅ Rollback on any error
- ✅ Error shows which row failed
- ✅ Logs actual values used

### Performance
- ✅ Single SQL statement (not loop)
- ✅ Prepared statement (compiled once)
- ✅ Batch execution
- ✅ Optimized for speed

---

## 🎯 Configuration Options

### UPSERT Configuration
```json
{
  "upsert_unique_keys": ["email"],           // One or more columns
  "upsert_on_conflict": "UPDATE",            // or "IGNORE"
  "field_mappings": [
    {"form_field": "name", "db_column": "full_name"},
    {"form_field": "email", "db_column": "email"}  // Must be in unique_keys
  ]
}
```

### Bulk INSERT Configuration
```json
{
  "bulk_field_separator": "\n",              // or ",", ";", "|", custom
  "max_bulk_rows": 1000,                     // Safety limit
  "field_mappings": [
    {
      "form_field": "email_list",
      "db_column": "email",
      "is_bulk": true,                       // This field contains multiple values
      "split_by": "\n"
    },
    {
      "static_value": "newsletter",          // Same for all rows
      "db_column": "list_type"
    }
  ]
}
```

---

## 🔄 Data Transformations (v1.0)

### Purpose
Clean, format, and standardize data before inserting into database.

### 20+ Built-in Transformations

#### String Operations
- `trim` - Remove whitespace
- `lowercase` - Convert to lowercase
- `uppercase` - Convert to UPPERCASE
- `capitalize` - Capitalize Each Word
- `slug` - Create URL-safe slug
- `alphanumeric_only` - Remove special characters
- `strip_html` - Remove HTML tags
- `truncate` - Limit length

#### Phone & Number
- `remove_non_numeric` - Keep only digits
- `format_phone` - Format: +1-555-123-4567
- `add_country_code` - Add country prefix

#### Email & URL
- `validate_email` - Validate and normalize
- `ensure_protocol` - Add https:// if missing
- `extract_domain` - Get domain from URL/email

#### Date & Time
- `format_date` - Convert formats
- `parse_date` - Parse to ISO format

#### Custom
- `replace` - Find and replace text
- `prefix` - Add text before
- `suffix` - Add text after
- `regex_replace` - Advanced patterns
- `hash` - Hash for security (MD5/SHA256)

### Transformation Pipeline

Transformations execute **in order**:

```json
{
  "form_field": "email",
  "transformations": [
    {"type": "trim"},        // Step 1
    {"type": "lowercase"},   // Step 2
    {"type": "validate_email"} // Step 3
  ]
}
```

**Example:**
```
Input:  "  JOHN.DOE@EXAMPLE.COM  "
Step 1: "JOHN.DOE@EXAMPLE.COM" (trim)
Step 2: "john.doe@example.com" (lowercase)
Step 3: "john.doe@example.com" (validate)
Output: "john.doe@example.com"
```

### Real-World Examples

#### 1. Email Normalization
```json
{
  "form_field": "email",
  "transformations": [
    {"type": "trim"},
    {"type": "lowercase"}
  ]
}
```
Prevents duplicates: `"USER@EXAMPLE.COM"` and `"user@example.com"` become same

#### 2. Phone Formatting
```json
{
  "form_field": "phone",
  "transformations": [
    {"type": "remove_non_numeric"},
    {"type": "format_phone", "format": "+1-###-###-####"}
  ]
}
```
Converts: `"(555) 123-4567"` → `"+1-555-123-4567"`

#### 3. Username Cleanup
```json
{
  "form_field": "username",
  "transformations": [
    {"type": "lowercase"},
    {"type": "remove_spaces"},
    {"type": "alphanumeric_only"}
  ]
}
```
Converts: `"John Doe 123!"` → `"johndoe123"`

#### 4. Company Name Standardization
```json
{
  "form_field": "company",
  "transformations": [
    {"type": "trim"},
    {"type": "uppercase"}
  ]
}
```
Converts: `"  acme corp  "` → `"ACME CORP"`

#### 5. Bio Sanitization
```json
{
  "form_field": "bio",
  "transformations": [
    {"type": "strip_html"},
    {"type": "trim"},
    {"type": "truncate", "max_length": 500}
  ]
}
```
Converts: `"<b>My bio...</b>"` → `"My bio..."` (safe & limited)

---

## 🎯 Conditional Execution (v1.0)

### Purpose
Execute database action only when specific conditions are met.

### 15+ Condition Operators

| Operator | Description | Example |
|----------|-------------|---------|
| `equals` | Exact match | `status == "approved"` |
| `not_equals` | Not equal | `status != "pending"` |
| `contains` | String contains | `email contains "@gmail"` |
| `not_contains` | Doesn't contain | `name not contains "test"` |
| `starts_with` | String starts | `phone starts "+1"` |
| `ends_with` | String ends | `email ends ".edu"` |
| `is_empty` | Field empty | `notes is_empty` |
| `is_not_empty` | Field filled | `company is_not_empty` |
| `greater_than` | Numeric > | `age > 18` |
| `less_than` | Numeric < | `quantity < 100` |
| `greater_or_equal` | Numeric >= | `price >= 10` |
| `less_or_equal` | Numeric <= | `discount <= 50` |
| `in_list` | In array | `country in ["US","CA"]` |
| `not_in_list` | Not in array | `status not_in ["expired"]` |
| `regex_match` | Regex pattern | Advanced matching |

### Condition Logic

**AND Logic** (all must be true):
```json
{
  "execution_conditions": [
    {"form_field": "subscription", "operator": "equals", "value": "premium"},
    {"form_field": "payment_status", "operator": "equals", "value": "paid"}
  ],
  "condition_logic": "AND"
}
```
Executes only if: subscription = premium **AND** payment_status = paid

**OR Logic** (any can be true):
```json
{
  "execution_conditions": [
    {"form_field": "country", "operator": "equals", "value": "US"},
    {"form_field": "country", "operator": "equals", "value": "CA"}
  ],
  "condition_logic": "OR"
}
```
Executes if: country = US **OR** country = CA

### Real-World Examples

#### 1. Premium Features Only
```json
{
  "name": "Create Premium Account",
  "execution_conditions": [
    {"form_field": "plan", "operator": "equals", "value": "premium"}
  ],
  "operation_type": "INSERT",
  "target_table": "premium_accounts"
}
```
Only creates record for premium subscribers

#### 2. Age Verification
```json
{
  "execution_conditions": [
    {"form_field": "age", "operator": "greater_or_equal", "value": 18}
  ]
}
```
Only processes adult registrations

#### 3. Regional Routing
```json
{
  "execution_conditions": [
    {"form_field": "country", "operator": "in_list", "value": ["US", "CA", "MX"]}
  ],
  "target_table": "north_america_customers"
}
```
Routes to regional database

#### 4. Data Quality Check
```json
{
  "execution_conditions": [
    {"form_field": "email", "operator": "is_not_empty"},
    {"form_field": "name", "operator": "is_not_empty"},
    {"form_field": "phone", "operator": "is_not_empty"}
  ],
  "condition_logic": "AND"
}
```
Only processes complete submissions

#### 5. Status-Based Updates
```json
{
  "execution_conditions": [
    {"form_field": "new_status", "operator": "equals", "value": "approved"}
  ],
  "operation_type": "UPDATE"
}
```
Only updates when status changes to approved

#### 6. Email Domain Filtering
```json
{
  "execution_conditions": [
    {"form_field": "email", "operator": "ends_with", "value": "@company.com"}
  ]
}
```
Only processes company employees

### Skipped Executions

When conditions **not met**:
- ✅ Action is **skipped** (not executed)
- ✅ Logged with status: **SKIPPED**
- ✅ Reason recorded: "Conditions not met"
- ✅ **Not an error** - expected behavior

**Log Example:**
```json
{
  "status": "SKIPPED",
  "reason": "Condition not met: subscription != premium",
  "conditions_evaluated": true,
  "execution_time": 0
}
```

---

## 🎨 Combined Features Example

### Use Case: Premium User Profile Sync

**Requirements:**
- Only process verified emails
- Only for premium users
- Normalize all data
- Update if exists, insert if new

**Configuration:**
```json
{
  "name": "Sync Premium User Profiles",
  "operation_type": "UPSERT",
  "target_table": "user_profiles",
  "upsert_unique_keys": ["email"],
  "upsert_on_conflict": "UPDATE",
  
  "execution_conditions": [
    {"form_field": "email_verified", "operator": "equals", "value": "yes"},
    {"form_field": "subscription", "operator": "equals", "value": "premium"}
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
        {"type": "format_phone"}
      ]
    }
  ]
}
```

**What Happens:**
1. **Check conditions:** email_verified = yes AND subscription = premium
2. **If false:** Skip execution, log as SKIPPED
3. **If true:** Apply transformations to all fields
4. **Execute UPSERT:** Insert if email doesn't exist, update if it does
5. **Log result:** SUCCESS with rows affected

---

## 📊 Operation Comparison Matrix

| Feature | INSERT | UPDATE | UPSERT | BULK INSERT |
|---------|--------|--------|--------|-------------|
| **Rows Affected** | 1 | 0-many | 1 | 1-1000 |
| **Duplicates** | Fails | N/A | Updates | Fails |
| **WHERE Clause** | No | Yes | No | No |
| **Unique Keys** | No | No | Yes | No |
| **Multi-row** | No | No | No | Yes |
| **Transformations** | Yes | Yes | Yes | Yes |
| **Conditional** | Yes | Yes | Yes | Yes |
| **Use When** | New records | Modify existing | Sync/dedup | Mass import |
| **Form Fields** | 1:1 | 1:1 | 1:1 | 1:many |
| **Complexity** | Low | Medium | Medium | High |

---

## 🚀 Implementation Phases

### Phase 1: Backend Foundation
- [x] Design complete
- [ ] Create models with UPSERT & bulk fields
- [ ] Write SQL builders (all 4 types)
- [ ] Add security validations
- [ ] Write unit tests

### Phase 2: Admin Interface
- [ ] Database Actions admin page
- [ ] Operation type selector
- [ ] UPSERT unique key selector
- [ ] Bulk field configuration
- [ ] Field mapping builder
- [ ] Test/dry-run functionality

### Phase 3: Form Builder Integration
- [ ] Add Database Actions tab to Webhooks modal
- [ ] Assignment interface
- [ ] Execution history (combined)

### Phase 4: Execution Engine
- [ ] Hook into form submission
- [ ] Execute in order
- [ ] Transaction management
- [ ] Logging

### Phase 5: Testing
- [ ] Test INSERT
- [ ] Test UPDATE
- [ ] Test UPSERT (MySQL & PostgreSQL)
- [ ] Test BULK INSERT
- [ ] Security tests
- [ ] Performance tests

---

## ✅ v1.0 Deliverables

When implementation is complete, users will be able to:

### Admins
- ✅ Create Database Actions in Data Management
- ✅ Choose from 4 operation types (INSERT/UPDATE/UPSERT/BULK)
- ✅ Configure UPSERT unique keys & conflict resolution
- ✅ Configure bulk field separators & row limits
- ✅ Apply 20+ data transformations per field
- ✅ Set up conditional execution rules
- ✅ Combine multiple conditions with AND/OR logic
- ✅ Test actions with dry-run (see transformed values)
- ✅ Preview generated SQL statements
- ✅ Control availability (all users or specific users)

### Users
- ✅ Assign available actions to forms
- ✅ Configure trigger events
- ✅ Set execution order
- ✅ View execution history
- ✅ See combined webhook + DB action logs
- ✅ Retry failed executions

### System
- ✅ Automatic execution on form submission
- ✅ Transaction safety
- ✅ Full audit trail
- ✅ Error handling
- ✅ Security validation

---

## 🎉 Why v1.0 is Powerful

**Complete CRUD Operations:**
- CREATE: INSERT & BULK INSERT
- READ: (Handled by DataSources)
- UPDATE: UPDATE
- UPSERT: CREATE or UPDATE

**Data Quality & Intelligence:**
- 20+ transformations (clean, format, validate)
- Conditional execution (smart routing)
- Pipeline processing (multi-step transformations)
- Data normalization (prevent duplicates)
- Automatic validation

**Real-World Ready:**
- Handles duplicates gracefully (UPSERT)
- Supports mass imports (BULK - 1000 rows)
- Prevents SQL injection (prepared statements)
- Tracks everything (logging)
- Safe by design (whitelists)

**Enterprise Features:**
- Multi-database support (MySQL, PostgreSQL)
- Transaction management (rollback on error)
- Availability control (like DataSources)
- Reusable components (DRY principle)
- Full audit trail
- Conditional logic (business rules)
- Data transformation (ETL capabilities)

---

## 📚 Documentation

Full documentation available in:
- `DATABASE_ACTIONS_DESIGN.md` - Complete technical spec
- `DATABASE_ACTIONS_ARCHITECTURE_SUMMARY.md` - Architecture overview

---

**Status:** ✅ Ready for implementation  
**Estimated Time:** 8-12 hours for full v1.0 (with transformations + conditions)  
**Priority:** High (powerful automation feature)

### Time Breakdown
- Backend Models: 2 hours
- SQL Builders (4 types): 2 hours
- Transformation Engine: 2 hours
- Conditional Execution: 1 hour
- Admin API: 1.5 hours
- Form Builder API: 1 hour
- Admin UI: 2 hours
- Webhooks Modal Integration: 1.5 hours
- Testing & Documentation: 2 hours

---

**Let's build this! 🚀**


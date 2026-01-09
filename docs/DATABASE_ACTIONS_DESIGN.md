# Database Actions - Design Document
**Date:** 2026-01-07  
**Feature:** Write form submission data back to external databases  
**Status:** 🎨 **DESIGN PHASE**

---

## 🎯 Overview

**Database Actions** allow form submissions to automatically INSERT or UPDATE records in external databases. This is the "write" counterpart to DataSources (which "read" data).

### Architecture Model

**Two-Level System:**

1. **Admin Level** (`/data-management/database-actions/`)
   - Admins create and configure Database Actions
   - Define SQL operations (INSERT/UPDATE/UPSERT)
   - Set availability (all users or specific users)
   - Similar to how DataSources are managed

2. **Form Level** (Webhooks modal → Database Actions tab)
   - Designers assign available actions to their forms
   - Configure trigger events and execution order
   - Enable/disable per form
   - View execution history

**Benefits:**
- ✅ Centralized management by admins
- ✅ Reusable actions across multiple forms
- ✅ Security controlled at admin level
- ✅ No new buttons in form builder (uses Webhooks modal)
- ✅ Consistent with DataSources pattern

### Use Cases
1. **CRM Integration** - Update customer records when form submitted
2. **Inventory Management** - Decrement stock levels on order forms
3. **User Registration** - Insert new users into legacy systems
4. **Status Updates** - Mark tickets as resolved, update order statuses
5. **Cross-system Sync** - Keep multiple databases in sync

---

## 🏗️ Architecture

### Models Structure

```
DatabaseAction (Global - Admin Created)
├── id (PK)
├── name (descriptive name)
├── description (what this action does)
├── datasource (FK to DataSource) - reuse connection
├── operation_type (INSERT | UPDATE | UPSERT | BULK_INSERT)
├── target_table (table name)
├── field_mappings (JSON) - form field → db column with transformations
├── where_conditions (JSON) - for UPDATE operations
├── upsert_unique_keys (JSON) - columns for UPSERT conflict detection
├── upsert_on_conflict (UPDATE | IGNORE) - UPSERT conflict resolution
├── bulk_field_separator (string) - for BULK_INSERT (e.g., comma, newline)
├── execution_conditions (JSON) - conditional execution rules
├── transformations (JSON) - data transformation rules per field
├── allowed_columns (JSON) - whitelist
├── is_active (globally enable/disable)
├── availability (ALL_USERS | SPECIFIC_USERS)
├── allowed_users (M2M to User) - if SPECIFIC_USERS
├── created_by (FK to User - admin)
├── created_at
└── updated_at

FormDatabaseAction (Assignment to Forms)
├── id (PK)
├── form (FK to Form)
├── database_action (FK to DatabaseAction)
├── trigger_event (submission | update | approval)
├── execute_order (integer) - multiple actions ordering
├── is_active (enable/disable for this form)
├── on_error (STOP | CONTINUE | ROLLBACK_ALL)
├── created_at
└── updated_at

DatabaseActionLog (Execution History)
├── id (PK)
├── form_action (FK to FormDatabaseAction)
├── response (FK to FormResponse)
├── operation (INSERT | UPDATE | UPSERT)
├── status (SUCCESS | FAILED | SKIPPED)
├── rows_affected (integer)
├── sql_statement (text) - the actual SQL executed
├── parameters (JSON) - actual values used
├── error_message (text)
├── execution_time_ms (integer)
└── created_at
```

---

## 🗺️ Navigation Structure

### Admin Users
```
Data Management (Admin Menu)
├── DataSources (existing)
│   └── Read data from databases
└── Database Actions (new)
    └── Write data to databases

Form Builder
└── Webhooks Button
    └── Modal with 3 tabs:
        ├── Webhooks (existing)
        ├── Database Actions (new)
        └── History (extended - shows both)
```

### Regular Users (Designers)
```
Form Builder
└── Webhooks Button
    └── Modal with 3 tabs:
        ├── Webhooks
        ├── Database Actions (assign from available)
        └── History (view executions)
```

### Integration with Webhooks Modal

**Why combine with Webhooks?**
1. Both are "actions triggered by form events"
2. Reduces UI clutter (no new button)
3. Unified execution history
4. Similar configuration patterns
5. Both need ordering (webhooks, then DB actions, or vice versa)

**Modal Tab Structure:**
- **Tab 1: Webhooks** - Configure HTTP POST webhooks
- **Tab 2: Database Actions** - Assign database write operations
- **Tab 3: History** - Combined execution logs (webhooks + DB actions)

---

## 🔧 Configuration Schema

### Example 1: INSERT Operation
```json
{
  "name": "Create Customer Record",
  "datasource_id": 5,
  "operation_type": "INSERT",
  "target_table": "customers",
  "field_mappings": [
    {
      "form_field": "full_name",
      "db_column": "customer_name",
      "required": true
    },
    {
      "form_field": "email",
      "db_column": "email_address",
      "required": true
    },
    {
      "form_field": "phone",
      "db_column": "phone_number",
      "required": false
    },
    {
      "static_value": "2026-01-07",
      "db_column": "registration_date"
    }
  ],
  "allowed_columns": [
    "customer_name",
    "email_address",
    "phone_number",
    "registration_date",
    "source"
  ]
}
```

### Example 2: UPDATE Operation
```json
{
  "name": "Update Order Status",
  "datasource_id": 5,
  "operation_type": "UPDATE",
  "target_table": "orders",
  "field_mappings": [
    {
      "form_field": "order_status",
      "db_column": "status"
    },
    {
      "form_field": "tracking_number",
      "db_column": "tracking_no"
    },
    {
      "static_value": "CURRENT_TIMESTAMP",
      "db_column": "updated_at",
      "is_function": true
    }
  ],
  "where_conditions": [
    {
      "db_column": "order_id",
      "operator": "=",
      "form_field": "order_reference"
    },
    {
      "db_column": "customer_email",
      "operator": "=",
      "form_field": "email"
    }
  ],
  "allowed_columns": [
    "status",
    "tracking_no",
    "updated_at"
  ]
}
```

### Example 3: UPSERT Operation (MySQL)
```json
{
  "name": "Sync User Profile",
  "datasource_id": 5,
  "operation_type": "UPSERT",
  "target_table": "user_profiles",
  "upsert_unique_keys": ["email"],
  "upsert_on_conflict": "UPDATE",
  "field_mappings": [
    {
      "form_field": "email",
      "db_column": "email",
      "required": true
    },
    {
      "form_field": "first_name",
      "db_column": "first_name"
    },
    {
      "form_field": "last_name",
      "db_column": "last_name"
    },
    {
      "form_field": "bio",
      "db_column": "bio"
    },
    {
      "static_value": "CURRENT_TIMESTAMP",
      "db_column": "updated_at",
      "is_function": true
    }
  ],
  "allowed_columns": [
    "email",
    "first_name",
    "last_name",
    "bio",
    "updated_at"
  ]
}
```

**Generated SQL (MySQL):**
```sql
INSERT INTO user_profiles (email, first_name, last_name, bio, updated_at) 
VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
ON DUPLICATE KEY UPDATE 
  first_name = VALUES(first_name),
  last_name = VALUES(last_name),
  bio = VALUES(bio),
  updated_at = CURRENT_TIMESTAMP
```

**Generated SQL (PostgreSQL):**
```sql
INSERT INTO user_profiles (email, first_name, last_name, bio, updated_at) 
VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
ON CONFLICT (email) 
DO UPDATE SET 
  first_name = EXCLUDED.first_name,
  last_name = EXCLUDED.last_name,
  bio = EXCLUDED.bio,
  updated_at = CURRENT_TIMESTAMP
```

### Example 4: UPSERT with Multiple Unique Keys
```json
{
  "name": "Update Product Inventory",
  "datasource_id": 5,
  "operation_type": "UPSERT",
  "target_table": "inventory",
  "upsert_unique_keys": ["product_id", "warehouse_id"],
  "upsert_on_conflict": "UPDATE",
  "field_mappings": [
    {
      "form_field": "product_id",
      "db_column": "product_id"
    },
    {
      "form_field": "warehouse_id",
      "db_column": "warehouse_id"
    },
    {
      "form_field": "quantity",
      "db_column": "quantity"
    },
    {
      "static_value": "CURRENT_TIMESTAMP",
      "db_column": "last_updated",
      "is_function": true
    }
  ]
}
```

### Example 5: Bulk INSERT Operation
```json
{
  "name": "Bulk Import Email List",
  "datasource_id": 5,
  "operation_type": "BULK_INSERT",
  "target_table": "email_subscribers",
  "bulk_field_separator": "\\n",
  "field_mappings": [
    {
      "form_field": "email_list",
      "db_column": "email",
      "is_bulk": true,
      "split_by": "\\n"
    },
    {
      "static_value": "newsletter",
      "db_column": "list_type"
    },
    {
      "static_value": "CURRENT_DATE",
      "db_column": "subscribed_at",
      "is_function": true
    }
  ],
  "allowed_columns": [
    "email",
    "list_type",
    "subscribed_at"
  ]
}
```

**Example Form Field Value:**
```
email_list (textarea):
john@example.com
jane@example.com
bob@example.com
```

**Generated SQL:**
```sql
INSERT INTO email_subscribers (email, list_type, subscribed_at) VALUES
  (%s, 'newsletter', CURRENT_DATE),
  (%s, 'newsletter', CURRENT_DATE),
  (%s, 'newsletter', CURRENT_DATE)
```

**Parameters:** `['john@example.com', 'jane@example.com', 'bob@example.com']`

### Example 6: Conditional Execution
```json
{
  "name": "Create Premium Customer Record",
  "datasource_id": 5,
  "operation_type": "INSERT",
  "target_table": "premium_customers",
  "execution_conditions": [
    {
      "form_field": "subscription_type",
      "operator": "equals",
      "value": "premium"
    },
    {
      "form_field": "payment_status",
      "operator": "equals",
      "value": "paid"
    }
  ],
  "condition_logic": "AND",
  "field_mappings": [
    {
      "form_field": "email",
      "db_column": "email"
    },
    {
      "form_field": "full_name",
      "db_column": "customer_name"
    },
    {
      "static_value": "CURRENT_TIMESTAMP",
      "db_column": "enrolled_at",
      "is_function": true
    }
  ]
}
```
**Behavior:** Action only executes if subscription_type = "premium" AND payment_status = "paid"

### Example 7: Data Transformations
```json
{
  "name": "Create Standardized Contact",
  "datasource_id": 5,
  "operation_type": "INSERT",
  "target_table": "contacts",
  "field_mappings": [
    {
      "form_field": "email",
      "db_column": "email",
      "transformations": [
        {"type": "lowercase"},
        {"type": "trim"}
      ]
    },
    {
      "form_field": "first_name",
      "db_column": "first_name",
      "transformations": [
        {"type": "trim"},
        {"type": "capitalize"}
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
      "form_field": "company_name",
      "db_column": "company",
      "transformations": [
        {"type": "trim"},
        {"type": "uppercase"}
      ]
    },
    {
      "form_field": "website",
      "db_column": "website",
      "transformations": [
        {"type": "trim"},
        {"type": "lowercase"},
        {"type": "ensure_protocol", "protocol": "https://"}
      ]
    }
  ]
}
```

**Input Values:**
```
email: "  JOHN.DOE@EXAMPLE.COM  "
first_name: "  john  "
phone: "(555) 123-4567"
company_name: "  acme corp  "
website: "example.com"
```

**Transformed Values:**
```
email: "john.doe@example.com"
first_name: "John"
phone: "+1-555-123-4567"
company: "ACME CORP"
website: "https://example.com"
```

### Example 8: Combined - Conditional + Transformations + UPSERT
```json
{
  "name": "Update Verified User Profile",
  "datasource_id": 5,
  "operation_type": "UPSERT",
  "target_table": "user_profiles",
  "upsert_unique_keys": ["email"],
  "upsert_on_conflict": "UPDATE",
  "execution_conditions": [
    {
      "form_field": "email_verified",
      "operator": "equals",
      "value": "yes"
    }
  ],
  "field_mappings": [
    {
      "form_field": "email",
      "db_column": "email",
      "transformations": [
        {"type": "lowercase"},
        {"type": "trim"}
      ]
    },
    {
      "form_field": "bio",
      "db_column": "bio",
      "transformations": [
        {"type": "trim"},
        {"type": "strip_html"},
        {"type": "truncate", "max_length": 500}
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
    }
  ]
}
```
**Behavior:** Only executes if email is verified, then normalizes all data before UPSERT

---

## 🔒 Security Model

### 1. Table Whitelist
```python
# Only these tables can be modified
ALLOWED_TABLES = {
    'customers': ['id', 'name', 'email', 'phone', 'created_at'],
    'orders': ['id', 'status', 'tracking_no', 'updated_at'],
    'user_profiles': ['email', 'first_name', 'last_name', 'bio']
}
```

### 2. Column Whitelist (per action)
- Each DatabaseAction defines `allowed_columns`
- Only these columns can be written
- Prevents accidental modification of sensitive fields (passwords, admin flags)

### 3. Prepared Statements
```python
# WRONG - SQL Injection vulnerability
sql = f"UPDATE users SET name = '{name}' WHERE id = {user_id}"

# CORRECT - Parameterized query
sql = "UPDATE users SET name = %s WHERE id = %s"
cursor.execute(sql, (name, user_id))
```

### 4. Transaction Safety
```python
try:
    connection.begin()
    for action in database_actions:
        execute_action(action)
    connection.commit()
except Exception as e:
    connection.rollback()
    log_error(e)
```

### 5. Permission Levels
- **Admin Only Creation**: Only admins can create/edit Database Actions in Data Management section
- **Availability Model**: Admins can make actions available to all users or specific users (like DataSources)
- **Form Assignment**: Designers can assign available Database Actions to their forms via Webhooks modal

---

## 🎨 Frontend UI Design

### Admin Section: Database Actions Management

**Location:** `/data-management/database-actions/` (Admin menu)

Similar to DataSources admin interface:

```
┌─────────────────────────────────────────────────────────┐
│  Database Actions                          [+ New Action]│
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌──────────────────────────────────────────────────┐  │
│  │ Create Customer Record                     [Edit] │  │
│  │ INSERT into customers                             │  │
│  │ Connection: MySQL - CRM Database                  │  │
│  │ Available to: All Users                    ✓ Active│  │
│  │ Used in: 5 forms                                  │  │
│  └──────────────────────────────────────────────────┘  │
│                                                          │
│  ┌──────────────────────────────────────────────────┐  │
│  │ Update Order Status                        [Edit] │  │
│  │ UPDATE orders                                     │  │
│  │ Connection: PostgreSQL - Orders DB                │  │
│  │ Available to: Sales Team                   ✓ Active│  │
│  │ Used in: 2 forms                                  │  │
│  └──────────────────────────────────────────────────┘  │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

### Form Builder: Webhooks Modal (Extended)

**Location:** Form Builder → Webhooks button → Database Actions tab

```
┌─────────────────────────────────────────────┐
│  Webhooks & Actions                    [×]  │
├─────────────────────────────────────────────┤
│  [Webhooks] [Database Actions] [History]    │
├─────────────────────────────────────────────┤
│                                             │
│  [+ Assign Database Action]                 │
│                                             │
│  ┌──────────────────────────────────────┐  │
│  │ ⚡ Create Customer Record             │  │
│  │ → customers table (INSERT)            │  │
│  │ Trigger: On Submission         ✓ Active│  │
│  │ Order: 1                      [Remove]│  │
│  └──────────────────────────────────────┘  │
│                                             │
│  ┌──────────────────────────────────────┐  │
│  │ ⚡ Update Order Status                │  │
│  │ → orders table (UPDATE)               │  │
│  │ Trigger: On Submission         ✓ Active│  │
│  │ Order: 2                      [Remove]│  │
│  └──────────────────────────────────────┘  │
│                                             │
└─────────────────────────────────────────────┘
```

### Assignment Dialog (When clicking "+ Assign Database Action")

```
┌─────────────────────────────────────────────┐
│  Assign Database Action                     │
├─────────────────────────────────────────────┤
│                                             │
│  Select Action:                             │
│  [▼ Create Customer Record           ]     │
│                                             │
│  Available Actions:                         │
│  • Create Customer Record (INSERT)          │
│  • Update Order Status (UPDATE)             │
│  • Sync User Profile (UPSERT)               │
│                                             │
│  Trigger Event:                             │
│  ☑ On Form Submission                       │
│  ☐ On Response Update                       │
│  ☐ On Approval                              │
│                                             │
│  Execution Order:                           │
│  [1                          ]              │
│                                             │
│  [Cancel] [Assign Action]                   │
│                                             │
└─────────────────────────────────────────────┘
```

### Action Editor Form

```
┌─────────────────────────────────────────────┐
│  Edit Database Action                       │
├─────────────────────────────────────────────┤
│                                             │
│  Name: [Create Customer Record          ]  │
│                                             │
│  Database Connection:                       │
│  [▼ MySQL - CRM Database             ]     │
│                                             │
│  Operation Type:                            │
│  ○ INSERT   ● UPDATE   ○ UPSERT   ○ BULK   │
│                                             │
│  Target Table:                              │
│  [▼ customers                        ]     │
│                                             │
│  (For UPSERT operations only)               │
│  ┌─ UPSERT Configuration ────────────────┐ │
│  │  Unique Key(s):                        │ │
│  │  ☑ email  ☐ phone  ☐ customer_id      │ │
│  │                                        │ │
│  │  On Conflict:                          │ │
│  │  ● Update existing  ○ Ignore/Skip      │ │
│  └────────────────────────────────────────┘ │
│                                             │
│  (For BULK operations only)                 │
│  ┌─ Bulk Configuration ──────────────────┐ │
│  │  Field Separator:                      │ │
│  │  ● Newline  ○ Comma  ○ Semicolon      │ │
│  │  ○ Custom: [___]                       │ │
│  │                                        │ │
│  │  Max Rows: [1000  ]                    │ │
│  └────────────────────────────────────────┘ │
│                                             │
│  ┌─ Field Mappings ──────────────────────┐ │
│  │                                        │ │
│  │  Form Field    →    Database Column   │ │
│  │  ─────────────────────────────────    │ │
│  │  [full_name ▼]  →  [customer_name▼]   │ │
│  │  [email     ▼]  →  [email        ▼]   │ │
│  │  [phone     ▼]  →  [phone_number ▼]   │ │
│  │                                        │ │
│  │  (For BULK operations)                 │ │
│  │  [email_list▼]  →  [email        ▼]   │ │
│  │  ☑ This is a bulk field (multi-row)   │ │
│  │                                        │ │
│  │  [+ Add Mapping]  [+ Add Static Value]│ │
│  └────────────────────────────────────────┘ │
│                                             │
│  ┌─ Transformations (per field) ─────────┐ │
│  │                                        │ │
│  │  Field: email                          │ │
│  │  Transformations:                      │ │
│  │    1. [trim       ▼] [Remove]          │ │
│  │    2. [lowercase  ▼] [Remove]          │ │
│  │    [+ Add Transformation]              │ │
│  │                                        │ │
│  │  Field: phone                          │ │
│  │    1. [remove_non_numeric▼] [Remove]   │ │
│  │    2. [format_phone▼] Format: +1-###   │ │
│  │    [+ Add Transformation]              │ │
│  └────────────────────────────────────────┘ │
│                                             │
│  ┌─ Conditional Execution ───────────────┐ │
│  │                                        │ │
│  │  Execute only when:                    │ │
│  │  [form_field ▼] [equals ▼] [value  ]  │ │
│  │  [subscription] [equals] [premium]     │ │
│  │                                        │ │
│  │  ● AND  ○ OR                           │ │
│  │                                        │ │
│  │  [+ Add Condition]                     │ │
│  │                                        │ │
│  │  ☐ Skip if conditions not met          │ │
│  │  ☐ Log skipped executions              │ │
│  └────────────────────────────────────────┘ │
│                                             │
│  (For UPDATE operations only)               │
│  ┌─ WHERE Conditions ────────────────────┐ │
│  │                                        │ │
│  │  Column         Operator    Value     │ │
│  │  ─────────────────────────────────    │ │
│  │  [order_id   ▼]  [=  ▼]  [order_ref▼]│ │
│  │                                        │ │
│  │  [+ Add Condition]                     │ │
│  └────────────────────────────────────────┘ │
│                                             │
│  Trigger Event:                             │
│  ☑ On Form Submission                       │
│  ☐ On Response Update                       │
│  ☐ On Approval                              │
│                                             │
│  Error Handling:                            │
│  [▼ Stop execution on error          ]     │
│                                             │
│  [Test SQL] [Cancel] [Save Action]         │
│                                             │
└─────────────────────────────────────────────┘
```

### History Tab (Combined Webhooks + Database Actions)

```
┌─────────────────────────────────────────────┐
│  Webhooks & Actions                    [×]  │
├─────────────────────────────────────────────┤
│  [Webhooks] [Database Actions] [History]    │
├─────────────────────────────────────────────┤
│  Filter: [All ▼] [Last 7 days ▼]           │
│                                             │
│  ┌──────────────────────────────────────┐  │
│  │ 🌐 Webhook: Slack Notification        │  │
│  │   POST https://hooks.slack.com/...    │  │
│  │   ✓ SUCCESS • 200 • 142ms             │  │
│  │   2026-01-07 14:32:15                 │  │
│  │   Response #123                       │  │
│  │   [View Details]                      │  │
│  └──────────────────────────────────────┘  │
│                                             │
│  ┌──────────────────────────────────────┐  │
│  │ ⚡ DB Action: Create Customer Record  │  │
│  │   INSERT into customers               │  │
│  │   ✓ SUCCESS • 1 row • 45ms            │  │
│  │   2026-01-07 14:32:15                 │  │
│  │   Response #123                       │  │
│  │   [View SQL] [View Response]          │  │
│  └──────────────────────────────────────┘  │
│                                             │
│  ┌──────────────────────────────────────┐  │
│  │ ⚡ DB Action: Update Order Status     │  │
│  │   UPDATE orders WHERE...              │  │
│  │   ✗ FAILED • No rows matched          │  │
│  │   2026-01-07 14:28:42                 │  │
│  │   Response #122                       │  │
│  │   [View SQL] [Retry]                  │  │
│  └──────────────────────────────────────┘  │
│                                             │
│  ┌──────────────────────────────────────┐  │
│  │ 🌐 Webhook: CRM API                   │  │
│  │   POST https://crm.example.com/api    │  │
│  │   ✗ FAILED • 500 • 3024ms             │  │
│  │   2026-01-07 14:28:40                 │  │
│  │   Response #122                       │  │
│  │   [View Details] [Retry]              │  │
│  └──────────────────────────────────────┘  │
│                                             │
└─────────────────────────────────────────────┘
```

---

## 🔄 API Endpoints

### Admin API (Data Management Section)

```python
# List all database actions (admin only)
GET /api/database-actions/
Response: [
  {
    "id": 1,
    "name": "Create Customer Record",
    "datasource": {"id": 5, "name": "CRM Database"},
    "operation_type": "INSERT",
    "target_table": "customers",
    "availability": "ALL_USERS",
    "is_active": true,
    "used_in_forms_count": 5
  }
]

# Create new database action (admin only)
POST /api/database-actions/
{
  "name": "Create Customer",
  "description": "Insert new customer into CRM",
  "datasource_id": 5,
  "operation_type": "INSERT",
  "target_table": "customers",
  "field_mappings": [
    {"form_field": "full_name", "db_column": "customer_name"},
    {"form_field": "email", "db_column": "email_address"}
  ],
  "allowed_columns": ["customer_name", "email_address", "created_at"],
  "availability": "ALL_USERS",
  "is_active": true
}

# Update database action (admin only)
PATCH /api/database-actions/{id}/

# Delete database action (admin only)
DELETE /api/database-actions/{id}/

# Test database action (admin only - dry-run)
POST /api/database-actions/{id}/test/
{
  "test_data": {
    "full_name": "John Doe",
    "email": "john@example.com"
  }
}
Response: {
  "sql_statement": "INSERT INTO customers (customer_name, email_address) VALUES (%s, %s)",
  "parameters": ["John Doe", "john@example.com"],
  "validation": "OK",
  "dry_run": true
}

# List available tables from datasource (admin only)
GET /api/datasources/{datasource_id}/tables/

# List available columns for table (admin only)
GET /api/datasources/{datasource_id}/tables/{table_name}/columns/
```

### Form Builder API (Assignment to Forms)

```python
# List database actions available to current user
GET /api/database-actions/available/
Response: [
  {
    "id": 1,
    "name": "Create Customer Record",
    "description": "Insert new customer into CRM",
    "operation_type": "INSERT",
    "target_table": "customers"
  }
]

# List assigned database actions for a form
GET /api/forms/{form_id}/database-actions/
Response: [
  {
    "id": 10,
    "database_action": {
      "id": 1,
      "name": "Create Customer Record",
      "operation_type": "INSERT"
    },
    "trigger_event": "submission",
    "execute_order": 1,
    "is_active": true
  }
]

# Assign database action to form
POST /api/forms/{form_id}/database-actions/
{
  "database_action_id": 1,
  "trigger_event": "submission",
  "execute_order": 1,
  "is_active": true,
  "on_error": "STOP"
}

# Update assignment
PATCH /api/forms/{form_id}/database-actions/{id}/
{
  "is_active": false,
  "execute_order": 2
}

# Remove assignment from form
DELETE /api/forms/{form_id}/database-actions/{id}/

# Get execution logs for form
GET /api/forms/{form_id}/database-actions/logs/
```

---

## 🎯 Implementation Steps

### Phase 1: Backend Models & Core Logic
1. Create `DatabaseAction` model (global, admin-created)
   - Support INSERT, UPDATE, UPSERT, BULK_INSERT operations
   - Add upsert_unique_keys, upsert_on_conflict fields
   - Add bulk_field_separator field
   - Add execution_conditions field (conditional execution)
   - Add transformations field (data transformations)
2. Create `FormDatabaseAction` model (assignment to forms)
3. Create `DatabaseActionLog` model (execution history)
4. Create migrations
5. Implement transformation engine:
   - String transformations (trim, lowercase, uppercase, capitalize, etc.)
   - Phone/number transformations (format_phone, remove_non_numeric, etc.)
   - URL/email transformations (ensure_protocol, validate_email, etc.)
   - Date/time transformations (format_date, parse_date, etc.)
   - Custom transformations (replace, prefix, suffix, regex, hash)
6. Implement conditional execution engine:
   - Condition evaluator (equals, contains, greater_than, in_list, etc.)
   - AND/OR logic support
   - Skip/log when conditions not met
7. Implement SQL builders:
   - INSERT builder (with transformations)
   - UPDATE builder (with transformations)
   - UPSERT builder (MySQL & PostgreSQL support)
   - BULK INSERT builder (with row limits and transformations)
8. Add security validations (whitelists, prepared statements)
9. Add transaction support
10. Write unit tests for all operation types, transformations, and conditions

### Phase 2: Admin API Endpoints
1. Create serializers for DatabaseAction
2. Create ViewSet for admin CRUD operations
3. Add availability/permissions logic
4. Add test endpoint (dry-run)
5. Add table/column discovery endpoints
6. Restrict to admin users only
7. Write API tests

### Phase 3: Form Builder API Endpoints
1. Create serializers for FormDatabaseAction
2. Create ViewSet for assignment operations
3. Add "available actions" endpoint (filtered by user)
4. Add logs endpoint per form
5. Add reordering endpoint
6. Write API tests

### Phase 4: Execution Engine
1. Hook into form submission pipeline
2. Get assigned actions in order
3. Execute actions with SQL builder
4. Handle errors per configuration
5. Log all executions
6. Add retry mechanism (optional)

### Phase 5: Frontend - Admin Section
1. Create Database Actions admin page (like DataSources)
2. Add to Data Management menu
3. Create action list view with operation type badges
4. Create action editor form with:
   - Operation type selector (INSERT/UPDATE/UPSERT/BULK)
   - Field mapping builder
   - WHERE condition builder (UPDATE only)
   - UPSERT unique keys selector
   - UPSERT conflict resolution selector (UPDATE/IGNORE)
   - Bulk field configuration (separator, row limits)
   - Availability settings
   - Allowed columns whitelist
5. Add test functionality (dry-run) for all operation types
6. Add usage statistics
7. Add SQL preview (show generated SQL)

### Phase 6: Frontend - Form Builder Integration
1. Add "Database Actions" tab to Webhooks modal
2. Create "available actions" dropdown
3. Create assignment form (trigger, order, error handling)
4. Create assigned actions list
5. Add execution history view (in History tab)
6. Add enable/disable toggle per assignment
7. Add reordering UI

### Phase 7: Testing & Documentation
1. Manual testing with real databases
2. Test INSERT operations
3. Test UPDATE operations
4. Test availability/permissions
5. Test error scenarios
6. Test security validations
7. Write admin documentation
8. Write user documentation
9. Create video tutorial

---

## 🔄 Data Transformations (v1.0)

Apply transformations to form data before inserting into database.

### Available Transformations

#### String Transformations
| Transformation | Description | Example |
|----------------|-------------|---------|
| `trim` | Remove leading/trailing whitespace | `"  hello  "` → `"hello"` |
| `lowercase` | Convert to lowercase | `"HELLO"` → `"hello"` |
| `uppercase` | Convert to UPPERCASE | `"hello"` → `"HELLO"` |
| `capitalize` | Capitalize first letter of each word | `"john doe"` → `"John Doe"` |
| `title_case` | Smart title casing | `"the lord of the rings"` → `"The Lord of the Rings"` |
| `slug` | Create URL-safe slug | `"Hello World!"` → `"hello-world"` |
| `remove_spaces` | Remove all spaces | `"hello world"` → `"helloworld"` |
| `alphanumeric_only` | Keep only letters and numbers | `"user@123"` → `"user123"` |
| `strip_html` | Remove HTML tags | `"<b>text</b>"` → `"text"` |
| `truncate` | Limit length | `"very long text"` → `"very lon..."` (max_length param) |

#### Phone/Number Transformations
| Transformation | Description | Example |
|----------------|-------------|---------|
| `remove_non_numeric` | Keep only digits | `"(555) 123-4567"` → `"5551234567"` |
| `format_phone` | Format phone number | `"5551234567"` → `"+1-555-123-4567"` |
| `add_country_code` | Prepend country code | `"5551234567"` → `"+15551234567"` |

#### URL/Email Transformations
| Transformation | Description | Example |
|----------------|-------------|---------|
| `ensure_protocol` | Add protocol if missing | `"example.com"` → `"https://example.com"` |
| `remove_protocol` | Remove http(s):// | `"https://example.com"` → `"example.com"` |
| `extract_domain` | Get domain from URL/email | `"user@example.com"` → `"example.com"` |
| `validate_email` | Validate and normalize email | `"  USER@Example.COM  "` → `"user@example.com"` |

#### Date/Time Transformations
| Transformation | Description | Example |
|----------------|-------------|---------|
| `format_date` | Convert date format | `"12/25/2024"` → `"2024-12-25"` |
| `parse_date` | Parse various formats to ISO | `"Dec 25, 2024"` → `"2024-12-25"` |
| `add_days` | Add days to date | `"2024-01-01"` + 7 → `"2024-01-08"` |

#### JSON Transformations
| Transformation | Description | Example |
|----------------|-------------|---------|
| `json_encode` | Convert to JSON string | `{"key": "val"}` → `'{"key":"val"}'` |
| `json_extract` | Extract value from JSON | Extract `name` from JSON |

#### Custom Transformations
| Transformation | Description | Example |
|----------------|-------------|---------|
| `replace` | Find and replace | Replace `@` with `_at_` |
| `prefix` | Add prefix | Add `USER_` prefix |
| `suffix` | Add suffix | Add `_V2` suffix |
| `regex_replace` | Regex find/replace | Advanced patterns |
| `hash` | Hash value (MD5/SHA256) | Security/anonymization |

### Transformation Pipeline
Transformations are applied in **order** (pipeline):
```json
{
  "form_field": "email",
  "transformations": [
    {"type": "trim"},           // Step 1: "  USER@EXAMPLE.COM  " → "USER@EXAMPLE.COM"
    {"type": "lowercase"},      // Step 2: "USER@EXAMPLE.COM" → "user@example.com"
    {"type": "validate_email"}  // Step 3: Validate format
  ]
}
```

### Error Handling
- **Skip transformation:** Log warning, use original value
- **Stop execution:** Throw error, don't execute action
- **Default value:** Use fallback value if transformation fails

---

## 🎯 Conditional Execution (v1.0)

Execute database action only when specific conditions are met.

### Condition Operators
| Operator | Description | Example |
|----------|-------------|---------|
| `equals` | Exact match | `status == "approved"` |
| `not_equals` | Not equal | `status != "pending"` |
| `contains` | String contains | `email contains "@gmail.com"` |
| `not_contains` | Doesn't contain | `name not contains "test"` |
| `starts_with` | String starts with | `phone starts_with "+1"` |
| `ends_with` | String ends with | `email ends_with ".edu"` |
| `is_empty` | Field is empty | `notes is_empty` |
| `is_not_empty` | Field has value | `company is_not_empty` |
| `greater_than` | Numeric > | `age > 18` |
| `less_than` | Numeric < | `quantity < 100` |
| `greater_or_equal` | Numeric >= | `price >= 10.00` |
| `less_or_equal` | Numeric <= | `discount <= 50` |
| `in_list` | Value in list | `country in ["US", "CA", "UK"]` |
| `not_in_list` | Value not in list | `status not_in ["cancelled", "expired"]` |

### Condition Logic
Combine multiple conditions with **AND** or **OR**:

```json
{
  "execution_conditions": [
    {"form_field": "subscription", "operator": "equals", "value": "premium"},
    {"form_field": "payment_status", "operator": "equals", "value": "paid"}
  ],
  "condition_logic": "AND"  // Both must be true
}
```

```json
{
  "execution_conditions": [
    {"form_field": "country", "operator": "equals", "value": "US"},
    {"form_field": "country", "operator": "equals", "value": "CA"}
  ],
  "condition_logic": "OR"  // Either can be true
}
```

### Use Cases

**1. Premium Features**
```json
// Only create premium account record if user selected premium
"execution_conditions": [
  {"form_field": "plan", "operator": "equals", "value": "premium"}
]
```

**2. Regional Processing**
```json
// Only insert to US database if country is US
"execution_conditions": [
  {"form_field": "country", "operator": "in_list", "value": ["US", "USA", "United States"]}
]
```

**3. Data Quality**
```json
// Only process if required fields are filled
"execution_conditions": [
  {"form_field": "email", "operator": "is_not_empty"},
  {"form_field": "name", "operator": "is_not_empty"}
],
"condition_logic": "AND"
```

**4. Status-based Actions**
```json
// Only update if status changed to "approved"
"execution_conditions": [
  {"form_field": "new_status", "operator": "equals", "value": "approved"}
]
```

**5. Age Restrictions**
```json
// Only register if user is 18+
"execution_conditions": [
  {"form_field": "age", "operator": "greater_or_equal", "value": 18}
]
```

### Condition Evaluation
- **Skipped:** If conditions not met, action is skipped (logged as SKIPPED status)
- **Logged:** All condition evaluations are logged
- **No error:** Skipping is not an error, it's expected behavior

---

## ⚡ Key v1.0 Features

### UPSERT Operations
**Purpose:** Insert record if doesn't exist, update if it does

**Use Cases:**
- User profile synchronization
- Product catalog updates
- Inventory tracking
- Customer data deduplication

**Supported Databases:**
- MySQL: `ON DUPLICATE KEY UPDATE`
- PostgreSQL: `ON CONFLICT ... DO UPDATE`
- SQLite: `INSERT OR REPLACE` (future)

**Configuration:**
- `upsert_unique_keys`: Array of columns that define uniqueness (e.g., `["email"]`)
- `upsert_on_conflict`: `UPDATE` (modify existing) or `IGNORE` (skip)

**Example:**
```sql
-- If email exists, update name; otherwise insert new record
INSERT INTO users (email, name, updated_at) 
VALUES ('john@example.com', 'John Doe', NOW())
ON DUPLICATE KEY UPDATE 
  name = VALUES(name), 
  updated_at = NOW()
```

### Bulk INSERT Operations
**Purpose:** Insert multiple rows from a single form field

**Use Cases:**
- Import email lists
- Bulk user registration
- Multiple product uploads
- Tag/category assignments

**Configuration:**
- `bulk_field_separator`: Character(s) to split on (e.g., `\n`, `,`, `;`)
- `MAX_BULK_ROWS`: Safety limit (default: 1000 rows)

**Example Form Field:**
```
Email List (textarea):
john@example.com
jane@example.com
bob@example.com
```

**Generated SQL:**
```sql
INSERT INTO subscribers (email, list, subscribed_at) VALUES
  ('john@example.com', 'newsletter', NOW()),
  ('jane@example.com', 'newsletter', NOW()),
  ('bob@example.com', 'newsletter', NOW())
```

**Safety Features:**
- Row count validation (max 1000)
- Empty value filtering
- SQL injection prevention
- Transaction rollback on any error

### Operation Comparison

| Operation | Use When | Rows | Conflicts |
|-----------|----------|------|-----------|
| **INSERT** | Adding new records | 1 | Fails if duplicate |
| **UPDATE** | Modifying existing | 1+ | Requires WHERE clause |
| **UPSERT** | Sync/dedup data | 1 | Updates if exists |
| **BULK** | Mass imports | Many | Fails if duplicate |

---

## 🛡️ SQL Generation Logic

### INSERT Statement Builder
```python
def build_insert_statement(action, form_data):
    """
    Build safe INSERT statement.
    """
    table = validate_table_name(action.target_table)
    
    columns = []
    values = []
    params = []
    
    for mapping in action.field_mappings:
        column = mapping['db_column']
        
        # Validate column is allowed
        if column not in action.allowed_columns:
            raise SecurityError(f"Column {column} not in whitelist")
        
        columns.append(column)
        values.append('%s')
        
        # Get value from form or static
        if 'form_field' in mapping:
            field_value = form_data.get(mapping['form_field'])
        else:
            field_value = mapping.get('static_value')
        
        params.append(field_value)
    
    sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(values)})"
    
    return sql, params
```

### UPDATE Statement Builder
```python
def build_update_statement(action, form_data):
    """
    Build safe UPDATE statement.
    """
    table = validate_table_name(action.target_table)
    
    set_clauses = []
    where_clauses = []
    params = []
    
    # Build SET clause
    for mapping in action.field_mappings:
        column = mapping['db_column']
        
        if column not in action.allowed_columns:
            raise SecurityError(f"Column {column} not in whitelist")
        
        set_clauses.append(f"{column} = %s")
        
        if 'form_field' in mapping:
            field_value = form_data.get(mapping['form_field'])
        else:
            field_value = mapping.get('static_value')
        
        params.append(field_value)
    
    # Build WHERE clause
    for condition in action.where_conditions:
        column = condition['db_column']
        operator = validate_operator(condition['operator'])
        where_clauses.append(f"{column} {operator} %s")
        
        field_value = form_data.get(condition['form_field'])
        params.append(field_value)
    
    sql = f"UPDATE {table} SET {', '.join(set_clauses)} WHERE {' AND '.join(where_clauses)}"
    
    return sql, params
```

### UPSERT Statement Builder
```python
def build_upsert_statement(action, form_data, db_type='mysql'):
    """
    Build safe UPSERT statement.
    Supports MySQL (ON DUPLICATE KEY UPDATE) and PostgreSQL (ON CONFLICT).
    """
    table = validate_table_name(action.target_table)
    
    columns = []
    values = []
    params = []
    update_clauses = []
    
    # Build column list and values
    for mapping in action.field_mappings:
        column = mapping['db_column']
        
        if column not in action.allowed_columns:
            raise SecurityError(f"Column {column} not in whitelist")
        
        columns.append(column)
        
        # Handle functions (e.g., CURRENT_TIMESTAMP)
        if mapping.get('is_function'):
            values.append(mapping['static_value'])
        else:
            values.append('%s')
            if 'form_field' in mapping:
                field_value = form_data.get(mapping['form_field'])
            else:
                field_value = mapping.get('static_value')
            params.append(field_value)
        
        # Build update clause (skip unique key columns)
        if column not in action.upsert_unique_keys:
            if db_type == 'mysql':
                if mapping.get('is_function'):
                    update_clauses.append(f"{column} = {mapping['static_value']}")
                else:
                    update_clauses.append(f"{column} = VALUES({column})")
            else:  # PostgreSQL
                if mapping.get('is_function'):
                    update_clauses.append(f"{column} = {mapping['static_value']}")
                else:
                    update_clauses.append(f"{column} = EXCLUDED.{column}")
    
    # Build SQL based on database type
    if db_type == 'mysql':
        sql = f"""INSERT INTO {table} ({', '.join(columns)}) 
                  VALUES ({', '.join(values)})
                  ON DUPLICATE KEY UPDATE {', '.join(update_clauses)}"""
    else:  # PostgreSQL
        conflict_keys = ', '.join(action.upsert_unique_keys)
        if action.upsert_on_conflict == 'UPDATE':
            sql = f"""INSERT INTO {table} ({', '.join(columns)}) 
                      VALUES ({', '.join(values)})
                      ON CONFLICT ({conflict_keys}) 
                      DO UPDATE SET {', '.join(update_clauses)}"""
        else:  # IGNORE
            sql = f"""INSERT INTO {table} ({', '.join(columns)}) 
                      VALUES ({', '.join(values)})
                      ON CONFLICT ({conflict_keys}) DO NOTHING"""
    
    return sql, params
```

### Bulk INSERT Statement Builder
```python
def build_bulk_insert_statement(action, form_data):
    """
    Build safe bulk INSERT statement from delimited field.
    """
    table = validate_table_name(action.target_table)
    
    columns = []
    bulk_mapping = None
    static_mappings = []
    
    # Identify bulk field and static fields
    for mapping in action.field_mappings:
        column = mapping['db_column']
        
        if column not in action.allowed_columns:
            raise SecurityError(f"Column {column} not in whitelist")
        
        columns.append(column)
        
        if mapping.get('is_bulk'):
            bulk_mapping = mapping
        else:
            static_mappings.append(mapping)
    
    if not bulk_mapping:
        raise ValueError("No bulk field specified")
    
    # Get bulk data and split
    bulk_field_value = form_data.get(bulk_mapping['form_field'], '')
    separator = bulk_mapping.get('split_by', '\n')
    
    # Split and clean values
    bulk_values = [v.strip() for v in bulk_field_value.split(separator) if v.strip()]
    
    if not bulk_values:
        raise ValueError("No values to insert")
    
    # Validate max rows (prevent abuse)
    MAX_BULK_ROWS = 1000
    if len(bulk_values) > MAX_BULK_ROWS:
        raise ValueError(f"Bulk insert limited to {MAX_BULK_ROWS} rows")
    
    # Build placeholders for each row
    row_placeholders = []
    params = []
    
    for bulk_value in bulk_values:
        row_params = []
        
        for mapping in action.field_mappings:
            if mapping.get('is_bulk'):
                row_params.append(bulk_value)
            elif mapping.get('is_function'):
                # Function values are added directly to SQL
                continue
            else:
                if 'form_field' in mapping:
                    row_params.append(form_data.get(mapping['form_field']))
                else:
                    row_params.append(mapping.get('static_value'))
        
        params.extend(row_params)
        
        # Build placeholder for this row
        placeholders = []
        for mapping in action.field_mappings:
            if mapping.get('is_function'):
                placeholders.append(mapping['static_value'])
            else:
                placeholders.append('%s')
        
        row_placeholders.append(f"({', '.join(placeholders)})")
    
    sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES {', '.join(row_placeholders)}"
    
    return sql, params
```

---

## 🔍 Validation Rules

### 1. Table Name Validation
```python
ALLOWED_TABLES = ['customers', 'orders', 'products', 'user_profiles']

def validate_table_name(table):
    if table not in ALLOWED_TABLES:
        raise SecurityError(f"Table '{table}' is not allowed")
    # Also check for SQL injection patterns
    if not re.match(r'^[a-zA-Z0-9_]+$', table):
        raise SecurityError(f"Invalid table name: {table}")
    return table
```

### 2. Operator Validation
```python
ALLOWED_OPERATORS = ['=', '!=', '<', '>', '<=', '>=', 'LIKE', 'IN']

def validate_operator(operator):
    if operator not in ALLOWED_OPERATORS:
        raise SecurityError(f"Operator '{operator}' is not allowed")
    return operator
```

### 3. Field Mapping Validation
```python
def validate_field_mappings(action, form):
    """
    Ensure all form fields exist in the form.
    """
    form_field_ids = [q.id for s in form.sections for q in s.questions]
    
    for mapping in action.field_mappings:
        if 'form_field' in mapping:
            field_id = mapping['form_field']
            if field_id not in form_field_ids:
                raise ValidationError(f"Field {field_id} not found in form")
```

---

## 📊 Execution Flow

```
1. Form Submitted
   ↓
2. Get Active Database Actions (order by execute_order)
   ↓
3. For Each Action:
   ↓
4. Validate Configuration
   ↓
5. Build SQL Statement
   ↓
6. Execute with Prepared Statement
   ↓
7. Log Result (success/failure)
   ↓
8. Handle Errors (based on on_error setting)
   ↓
9. Continue to Next Action or Stop
```

### Error Handling Options
- **STOP**: Stop all actions, rollback current
- **CONTINUE**: Log error, continue with next action
- **ROLLBACK_ALL**: Rollback all actions, stop execution

---

## 🧪 Testing Strategy

### Unit Tests
- SQL generation with various field types
- Security validation (injection attempts)
- Field mapping logic
- WHERE condition building

### Integration Tests
- End-to-end form submission → database write
- Multiple actions in sequence
- Error scenarios
- Transaction rollback

### Manual Tests
- Test with real MySQL database
- Test with real PostgreSQL database
- Test INSERT operations
- Test UPDATE operations
- Test with missing WHERE conditions
- Test with invalid table names
- Test with SQL injection attempts

---

## 📈 Performance Considerations

1. **Connection Pooling**: Reuse database connections
2. **Async Execution**: Execute actions asynchronously (optional)
3. **Batching**: Group multiple INSERTs into batch (optional)
4. **Timeouts**: Set execution timeout per action
5. **Rate Limiting**: Limit executions per form/hour

---

## 🚀 Future Enhancements

### v2.0
- **Stored procedure calls** - Execute custom stored procedures
- **Custom SQL templates** - Advanced users can write custom SQL
- **Computed fields** - Calculate values before insert (e.g., total = price * quantity)
- **Lookup fields** - Query database for values to insert
- **External API calls** - Fetch data from APIs before inserting

### v3.0
- **Multi-table operations** - JOIN support for complex queries
- **Transaction management** - Explicit BEGIN/COMMIT control
- **Database triggers** - Create triggers from UI
- **Audit trail** - Track all changes with before/after values
- **Scheduled actions** - Execute actions on a schedule, not just on submission

---

## 💡 Example Use Cases

### Use Case 1: CRM Lead Capture (INSERT)
```
Form: "Contact Us"
Action: INSERT into crm_leads
Fields: name, email, phone, message, source="website"
Result: New lead record created
```

### Use Case 2: Order Status Update (UPDATE)
```
Form: "Update Order Status"
Action: UPDATE orders
SET: status, tracking_number, updated_at=NOW()
WHERE: order_id = {order_reference}
Result: Existing order updated
```

### Use Case 3: User Profile Sync (UPSERT)
```
Form: "Profile Update"
Action: UPSERT into user_profiles
Unique Key: email
Fields: first_name, last_name, bio, phone
Result: Creates if new email, updates if existing
```

### Use Case 4: Product Inventory (UPSERT with Multiple Keys)
```
Form: "Update Inventory"
Action: UPSERT into inventory
Unique Keys: product_id, warehouse_id
Fields: quantity, last_updated
Result: Updates stock level or creates new entry
```

### Use Case 5: Bulk Email Import (BULK INSERT)
```
Form: "Import Subscribers"
Bulk Field: email_list (textarea with one email per line)
Action: BULK INSERT into subscribers
Static Fields: list="newsletter", subscribed_at=NOW()
Result: Inserts 100s of email records at once
```

### Use Case 6: Event Registration with Availability Check (UPSERT)
```
Form: "Register for Event"
Action: UPSERT into event_registrations
Unique Keys: event_id, user_email
On Conflict: UPDATE (allow re-registration)
Fields: name, dietary_requirements, updated_at
Result: Registers user or updates existing registration
```

---

## ✅ Success Criteria

Feature is complete when:
- [ ] Database actions can be created via admin UI
- [ ] INSERT operations work correctly
- [ ] UPDATE operations work correctly
- [ ] UPSERT operations work correctly (MySQL & PostgreSQL)
- [ ] BULK INSERT operations work correctly (with limits)
- [ ] WHERE conditions work correctly
- [ ] Field mappings work correctly
- [ ] UPSERT unique keys can be configured
- [ ] Bulk field separator can be configured
- [ ] **Data transformations work correctly (20+ transformation types)**
- [ ] **Transformation pipeline executes in order**
- [ ] **Conditional execution evaluates correctly**
- [ ] **AND/OR logic works for conditions**
- [ ] **Skipped executions are logged with reason**
- [ ] Security validations prevent SQL injection
- [ ] Execution logs are recorded for all operation types
- [ ] Test/dry-run functionality works (including transformations)
- [ ] SQL preview shows generated statements with transformed values
- [ ] Error handling works as configured
- [ ] Availability/permissions work like DataSources
- [ ] Form assignment works via Webhooks modal
- [ ] Combined history shows webhooks + DB actions
- [ ] Documentation is complete
- [ ] Tests pass (unit + integration + security + transformations + conditions)

---

## 🎯 Next Steps

**Should I proceed with implementation?**

I'll create:
1. ✅ Backend models (`DatabaseAction`, `DatabaseActionLog`)
2. ✅ API endpoints (CRUD, test, logs)
3. ✅ SQL builder with security validations
4. ✅ Frontend UI (button, modal, forms)
5. ✅ Integration with form submission
6. ✅ Documentation

**Estimated Time**: 4-6 hours for full implementation

**Priority**: High (powerful feature for automation)

---

**Ready to implement?** Let me know and I'll start with the backend models! 🚀


# Database Actions - Architecture Summary
**Date:** 2026-01-07  
**Status:** ✅ **DESIGN UPDATED**

---

## 🎯 Key Architecture Decisions

### 1. **Two-Level System** (Admin + Form Level)

**Admin Level** - Global Configuration
- Location: `/data-management/database-actions/` (Admin menu)
- Who: Admin users only
- What: Create and manage Database Actions
- Similar to: DataSources admin interface

**Form Level** - Assignment
- Location: Form Builder → Webhooks modal → Database Actions tab
- Who: All users with form edit permissions
- What: Assign available actions to their forms
- Similar to: Assigning DataSources to dynamic dropdown questions

### 2. **Integrated with Webhooks Modal** (Not a Separate Button)

**Reasons:**
1. ✅ Both are "triggered actions" on form events
2. ✅ Reduces UI clutter (no new builder button)
3. ✅ Unified execution history (webhooks + DB actions)
4. ✅ Similar configuration patterns
5. ✅ Combined ordering/execution flow

**Webhooks Modal Tabs:**
```
┌─────────────────────────────────────────────┐
│  [Webhooks] [Database Actions] [History]    │
└─────────────────────────────────────────────┘
```

### 3. **Availability Model** (Like DataSources)

**Permissions:**
- ✅ Admin creates Database Action
- ✅ Admin sets availability: "All Users" or "Specific Users"
- ✅ Users only see actions available to them
- ✅ Users assign available actions to their forms

**Benefits:**
- Centralized control and security
- Reusable actions across multiple forms
- Consistent with existing DataSources pattern

---

## 📊 Database Schema

### Three Main Models

#### 1. DatabaseAction (Global)
```python
# Created by admins in Data Management section
- name: "Create Customer Record"
- datasource: FK to DataSource (reuse connections)
- operation_type: INSERT | UPDATE | UPSERT
- target_table: "customers"
- field_mappings: JSON (form field → db column)
- availability: ALL_USERS | SPECIFIC_USERS
- allowed_users: M2M to User
- is_active: Boolean
```

#### 2. FormDatabaseAction (Assignment)
```python
# Created by users in form builder
- form: FK to Form
- database_action: FK to DatabaseAction
- trigger_event: submission | update | approval
- execute_order: Integer (for multiple actions)
- is_active: Boolean (per-form enable/disable)
- on_error: STOP | CONTINUE | ROLLBACK_ALL
```

#### 3. DatabaseActionLog (History)
```python
# Created on execution
- form_action: FK to FormDatabaseAction
- response: FK to FormResponse
- status: SUCCESS | FAILED | SKIPPED
- sql_statement: Text (actual SQL)
- rows_affected: Integer
- error_message: Text
- execution_time_ms: Integer
```

---

## 🔄 Data Flow

### Admin Workflow
```
1. Admin goes to Data Management → Database Actions
2. Admin clicks "New Action"
3. Admin configures:
   - Name & Description
   - Database Connection (from DataSources)
   - Operation Type (INSERT/UPDATE)
   - Target Table
   - Field Mappings
   - Availability (who can use it)
4. Admin tests with dry-run
5. Admin activates action
6. Action now available to specified users
```

### User Workflow
```
1. User opens form in builder
2. User clicks "Webhooks" button
3. User switches to "Database Actions" tab
4. User clicks "Assign Database Action"
5. User selects from available actions dropdown
6. User configures:
   - Trigger event (submission/update/approval)
   - Execution order
   - Error handling
7. User saves assignment
8. Action will execute on form submissions
```

### Execution Workflow
```
1. Form submitted
2. Get all active FormDatabaseActions (ordered)
3. For each action:
   a. Get DatabaseAction configuration
   b. Build SQL statement with form data
   c. Execute with prepared statement
   d. Log result
   e. Handle errors per configuration
4. Continue to next action or stop on error
```

---

## 🔒 Security Model

### Layer 1: Admin Control
- Only admins can create DatabaseActions
- Admins define allowed tables and columns
- Admins set availability restrictions

### Layer 2: Table/Column Whitelist
```python
# Example: Only these tables can be modified
ALLOWED_TABLES = {
    'customers': ['name', 'email', 'phone'],
    'orders': ['status', 'tracking_no']
}
```

### Layer 3: Prepared Statements
```python
# All SQL uses parameterized queries
sql = "INSERT INTO customers (name, email) VALUES (%s, %s)"
cursor.execute(sql, (name, email))  # Safe from SQL injection
```

### Layer 4: Field Validation
- Form fields must exist in the form
- Database columns must be in whitelist
- Operators must be from allowed list

### Layer 5: Connection Reuse
- Uses existing DataSource connections
- Inherits DataSource security settings
- No new database credentials needed

---

## 🎨 UI Layout

### Admin Section (Data Management)
```
/data-management/database-actions/

┌──────────────────────────────────────────┐
│  Database Actions           [+ New Action]│
├──────────────────────────────────────────┤
│                                          │
│  List of all Database Actions            │
│  - Name & Description                    │
│  - Operation type                        │
│  - Target table                          │
│  - Availability settings                 │
│  - Usage statistics                      │
│  - Edit/Delete/Test buttons              │
│                                          │
└──────────────────────────────────────────┘
```

### Form Builder (Webhooks Modal)
```
Webhooks Button → Modal Opens

┌──────────────────────────────────────────┐
│  [Webhooks] [Database Actions] [History] │
├──────────────────────────────────────────┤
│                                          │
│  Database Actions Tab:                   │
│  - List of assigned actions              │
│  - Assign button (dropdown of available) │
│  - Configure trigger & order             │
│  - Enable/disable toggle                 │
│  - Remove button                         │
│                                          │
│  History Tab:                            │
│  - Combined webhooks + DB actions        │
│  - Execution status                      │
│  - SQL statements (for DB actions)       │
│  - Error messages                        │
│  - Retry buttons                         │
│                                          │
└──────────────────────────────────────────┘
```

---

## 📋 API Structure

### Admin APIs
```
GET    /api/database-actions/              # List all actions
POST   /api/database-actions/              # Create action
GET    /api/database-actions/{id}/         # Get action
PATCH  /api/database-actions/{id}/         # Update action
DELETE /api/database-actions/{id}/         # Delete action
POST   /api/database-actions/{id}/test/    # Test (dry-run)
```

### Form Builder APIs
```
GET    /api/database-actions/available/              # Available to user
GET    /api/forms/{form_id}/database-actions/        # Assigned to form
POST   /api/forms/{form_id}/database-actions/        # Assign to form
PATCH  /api/forms/{form_id}/database-actions/{id}/   # Update assignment
DELETE /api/forms/{form_id}/database-actions/{id}/   # Remove assignment
GET    /api/forms/{form_id}/database-actions/logs/   # Execution history
```

---

## 🎯 Implementation Phases

### Phase 1: Backend (Admin Level)
1. Create DatabaseAction model
2. Admin API endpoints
3. SQL builder with security
4. Test/dry-run functionality

### Phase 2: Backend (Form Level)
1. Create FormDatabaseAction model
2. Assignment API endpoints
3. Execution engine integration
4. Logging system

### Phase 3: Frontend (Admin)
1. Database Actions admin page
2. Action editor form
3. Field mapping builder
4. Test functionality

### Phase 4: Frontend (Form Builder)
1. Add Database Actions tab to Webhooks modal
2. Available actions dropdown
3. Assignment configuration
4. Execution history view (combined with webhooks)

### Phase 5: Testing & Docs
1. Unit tests
2. Integration tests
3. Security tests
4. User documentation

---

## ✅ Benefits of This Architecture

### For Admins
- ✅ Centralized control over database operations
- ✅ Reusable actions across multiple forms
- ✅ Clear visibility of action usage
- ✅ Easy to update actions globally

### For Users
- ✅ Simple assignment (no SQL knowledge needed)
- ✅ Only see actions they're allowed to use
- ✅ Can't accidentally expose sensitive data
- ✅ Unified interface with webhooks

### For System
- ✅ Consistent with existing DataSources pattern
- ✅ Secure by design (multiple validation layers)
- ✅ Scalable (reusable components)
- ✅ Maintainable (centralized configuration)

### For UI/UX
- ✅ No new builder buttons (uses Webhooks modal)
- ✅ Familiar interface (similar to DataSources)
- ✅ Unified history view (webhooks + actions)
- ✅ Clean separation of concerns

---

## 🔄 Comparison with Original Design

### Changed
| Aspect | Original Design | New Design |
|--------|----------------|------------|
| **Location** | Form Builder button | Admin menu + Webhooks tab |
| **Creation** | Per-form creation | Global admin creation |
| **Permissions** | Designer can create | Admin only creates |
| **Availability** | N/A | Admin controls who sees it |
| **UI Integration** | Separate modal | Webhooks modal tab |
| **Reusability** | One form only | Across multiple forms |

### Unchanged
| Aspect | Details |
|--------|---------|
| **Core Functionality** | INSERT/UPDATE/UPSERT operations |
| **Security Model** | Whitelists, prepared statements |
| **Field Mapping** | Form field → DB column |
| **Execution Logging** | Full audit trail |
| **Error Handling** | STOP/CONTINUE/ROLLBACK |
| **Trigger Events** | submission/update/approval |

---

## 🚀 Ready for Implementation

**Design Status:** ✅ **APPROVED**

The updated architecture provides:
- ✅ Better security (admin control)
- ✅ Better reusability (global actions)
- ✅ Better UX (no new buttons)
- ✅ Better consistency (like DataSources)

**Next Step:** Begin Phase 1 implementation (Backend models & admin APIs)

---

**Full Design:** See `DATABASE_ACTIONS_DESIGN.md`


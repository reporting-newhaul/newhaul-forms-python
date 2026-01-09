# Database Actions - Execution Integration
**Date:** 2026-01-07  
**File:** `backend/apps/responses/views.py`

---

## 🎯 Objective

Integrate database action execution into the form submission flow so that assigned actions automatically execute when forms are submitted.

---

## 📍 Location

**File:** `backend/apps/responses/views.py`

**Class:** `PublicFormFinalizeView` or `PublicFormSubmitView`

**Method:** Around where webhooks are triggered (search for `trigger_webhooks`)

---

## 📝 Implementation

### Step 1: Import Required Modules

**Add to imports section (top of file):**

```python
from apps.database_actions.models import FormDatabaseAction, DatabaseActionLog
from apps.database_actions.transformations import apply_transformations, TransformationError
from apps.database_actions.conditions import evaluate_conditions, ConditionError
from apps.database_actions.sql_builder import SQLBuilder, SQLBuilderError
from apps.datasources.connection_manager import get_connection
import time
```

### Step 2: Create Execution Function

**Add this function (after existing helper methods):**

```python
def execute_database_actions(form, form_response):
    """
    Execute all assigned database actions for a form submission.
    
    @param form: Form instance.
    @param form_response: FormResponse instance with submission data.
    """
    # Get all active database actions for this form
    assignments = FormDatabaseAction.objects.filter(
        form=form,
        is_active=True,
        database_action__is_active=True
    ).select_related('database_action', 'database_action__datasource').order_by('execution_order')
    
    if not assignments.exists():
        return
    
    # Prepare form data from answers
    form_data = {}
    for answer in form_response.answers.all():
        if answer.question:
            field_name = answer.question.label or f"question_{answer.question.id}"
            form_data[field_name] = answer.value
    
    # Execute each action
    for assignment in assignments:
        action = assignment.database_action
        start_time = time.time()
        
        try:
            # 1. Evaluate conditions
            if action.execution_conditions:
                conditions_result = evaluate_conditions(
                    action.execution_conditions,
                    form_data,
                    action.condition_logic
                )
                
                if not conditions_result['result']:
                    # Conditions not met - log as SKIPPED
                    DatabaseActionLog.objects.create(
                        form_database_action=assignment,
                        form_response=form_response,
                        status='skipped',
                        conditions_met=False,
                        condition_results=conditions_result,
                        execution_time_ms=int((time.time() - start_time) * 1000),
                        original_data=form_data
                    )
                    continue
            
            # 2. Apply transformations and build data
            transformed_data = {}
            
            for mapping in action.field_mappings:
                db_column = mapping['db_column']
                
                # Get source value
                if 'form_field' in mapping:
                    value = form_data.get(mapping['form_field'])
                elif 'static_value' in mapping:
                    value = mapping['static_value']
                    # Handle SQL functions
                    if mapping.get('is_function'):
                        transformed_data[db_column] = value  # Keep as-is for SQL builder
                        continue
                else:
                    continue
                
                # Apply transformations
                transformations = mapping.get('transformations', [])
                if transformations:
                    value = apply_transformations(value, transformations)
                
                transformed_data[db_column] = value
            
            # 3. Build SQL
            builder = SQLBuilder(db_type=action.datasource.db_type)
            
            if action.operation_type == 'INSERT':
                sql, params = builder.build_insert(
                    table=action.target_table,
                    data=transformed_data,
                    allowed_columns=action.allowed_columns
                )
            
            elif action.operation_type == 'UPDATE':
                # Build WHERE params from form data
                where_conditions = action.where_conditions
                for condition in where_conditions:
                    if 'form_field' in condition:
                        condition['value'] = form_data.get(condition['form_field'])
                
                sql, params = builder.build_update(
                    table=action.target_table,
                    data=transformed_data,
                    where_conditions=where_conditions,
                    allowed_columns=action.allowed_columns
                )
            
            elif action.operation_type == 'UPSERT':
                sql, params = builder.build_upsert(
                    table=action.target_table,
                    data=transformed_data,
                    unique_keys=action.upsert_unique_keys,
                    on_conflict=action.upsert_on_conflict,
                    allowed_columns=action.allowed_columns
                )
            
            elif action.operation_type == 'BULK_INSERT':
                # For bulk, split field value by separator
                # Assuming first mapping contains bulk data
                if action.field_mappings:
                    first_mapping = action.field_mappings[0]
                    if 'form_field' in first_mapping:
                        bulk_value = form_data.get(first_mapping['form_field'], '')
                        rows = bulk_value.split(action.bulk_field_separator)
                        
                        # Create rows
                        bulk_rows = []
                        for row_value in rows[:action.bulk_max_rows]:
                            row_value = row_value.strip()
                            if row_value:
                                row = {}
                                for mapping in action.field_mappings:
                                    db_column = mapping['db_column']
                                    # Apply transformations to each row value
                                    value = row_value
                                    transformations = mapping.get('transformations', [])
                                    if transformations:
                                        value = apply_transformations(value, transformations)
                                    row[db_column] = value
                                bulk_rows.append(row)
                        
                        sql, params = builder.build_bulk_insert(
                            table=action.target_table,
                            rows=bulk_rows,
                            allowed_columns=action.allowed_columns,
                            max_rows=action.bulk_max_rows
                        )
                else:
                    raise SQLBuilderError("No field mappings for BULK operation")
            
            # 4. Execute SQL
            connection = get_connection(action.datasource)
            cursor = connection.cursor()
            
            try:
                cursor.execute(sql, params)
                connection.commit()
                rows_affected = cursor.rowcount
                
                # Log success
                DatabaseActionLog.objects.create(
                    form_database_action=assignment,
                    form_response=form_response,
                    status='success',
                    sql_generated=sql,
                    rows_affected=rows_affected,
                    execution_time_ms=int((time.time() - start_time) * 1000),
                    conditions_met=True,
                    transformed_data=transformed_data,
                    original_data=form_data
                )
                
            except Exception as db_error:
                connection.rollback()
                raise db_error
            finally:
                cursor.close()
                connection.close()
        
        except (TransformationError, ConditionError, SQLBuilderError) as e:
            # Log failure
            DatabaseActionLog.objects.create(
                form_database_action=assignment,
                form_response=form_response,
                status='failed',
                error_message=str(e),
                execution_time_ms=int((time.time() - start_time) * 1000),
                original_data=form_data
            )
        
        except Exception as e:
            # Log unexpected error
            import traceback
            DatabaseActionLog.objects.create(
                form_database_action=assignment,
                form_response=form_response,
                status='failed',
                error_message=str(e),
                error_details=traceback.format_exc(),
                execution_time_ms=int((time.time() - start_time) * 1000),
                original_data=form_data
            )
```

### Step 3: Call from Form Submission

**Find the form finalize method** (around line 200-300 in PublicFormFinalizeView):

**Look for:**
```python
# Trigger webhooks
trigger_webhooks(form, 'submission', webhook_data)
```

**Add immediately after:**
```python
# Execute database actions
execute_database_actions(form, form_response)
```

---

## 📋 Complete Integration Example

```python
# In PublicFormFinalizeView.post() or similar method:

# ... existing code to save form response ...

# Trigger notifications
self._process_notifications_and_webhooks(form, form_response)

# Trigger webhooks
from apps.webhooks.models import trigger_webhooks
webhook_data = {
    'response_id': form_response.id,
    'form_id': form.id,
    'form_title': form.title,
    'submitted_at': form_response.created_at.isoformat(),
    'answers': [
        {
            'question': answer.question.label if answer.question else '',
            'value': answer.value
        }
        for answer in form_response.answers.all()
    ]
}
trigger_webhooks(form, 'submission', webhook_data)

# Execute database actions  # <-- ADD THIS
execute_database_actions(form, form_response)

# ... rest of the code ...
```

---

## 🧪 Testing

### 1. Create Test Action (Admin UI or API)
```python
# Via Django shell or API
from apps.database_actions.models import DatabaseAction
from apps.datasources.models import DatabaseConnection

action = DatabaseAction.objects.create(
    name="Test Contact Insert",
    datasource=DatabaseConnection.objects.first(),
    operation_type="INSERT",
    target_table="test_contacts",
    field_mappings=[
        {
            "form_field": "email",
            "db_column": "email",
            "transformations": [{"type": "lowercase"}]
        },
        {
            "form_field": "name",
            "db_column": "full_name"
        }
    ],
    is_active=True
)
```

### 2. Assign to Form
```python
from apps.database_actions.models import FormDatabaseAction
from apps.forms.models import Form

FormDatabaseAction.objects.create(
    form=Form.objects.get(id=YOUR_FORM_ID),
    database_action=action,
    is_active=True,
    execution_order=0
)
```

### 3. Submit Form
- Go to form's public URL
- Fill in fields (email, name)
- Submit

### 4. Verify
```python
# Check logs
from apps.database_actions.models import DatabaseActionLog

logs = DatabaseActionLog.objects.all().order_by('-created_at')
for log in logs[:5]:
    print(f"{log.status}: {log.sql_generated}")
    print(f"Rows affected: {log.rows_affected}")
    print(f"Time: {log.execution_time_ms}ms")
    print("---")

# Check target database
# Query test_contacts table to see inserted record
```

---

## 🐛 Error Handling

The implementation handles:

1. **Condition not met** → Logged as SKIPPED (not an error)
2. **Transformation error** → Logged as FAILED with error message
3. **SQL generation error** → Logged as FAILED with error message
4. **Database error** → Transaction rolled back, logged as FAILED
5. **Unexpected error** → Full traceback logged

---

## 🔄 Execution Order

Database actions execute:
1. **After** form submission is saved
2. **After** notifications are sent
3. **After** webhooks are triggered
4. **In order** of `execution_order` field (lowest first)

---

## 📊 Monitoring

View execution logs:
- **Django Admin:** `/admin/database_actions/databaseactionlog/`
- **API:** `GET /api/forms/{form_id}/database-actions/{id}/logs/`
- **Database:** Query `database_action_logs` table

---

## ⚠️ Important Notes

1. **Transaction Safety:** Each action executes in its own transaction. If one fails, others still execute.

2. **Performance:** Database actions add latency to form submissions. Consider:
   - Background task queue (Celery) for async execution
   - Batch processing for high-volume forms

3. **Security:** 
   - All SQL is parameterized (injection-proof)
   - Column whitelists enforced
   - Connection credentials encrypted

4. **Field Mapping:**
   - Use question labels as form field names
   - Or use `question_{id}` format
   - Static values supported (e.g., CURRENT_TIMESTAMP)

---

## 🎯 Success Criteria

✅ Action executes on form submission  
✅ Data transformed correctly  
✅ SQL generated and executed  
✅ Logs created with all details  
✅ Errors handled gracefully  
✅ No impact on form submission UX  

---

**Implementation time: ~1 hour**

**Result:** Forms can now write data to external databases automatically! 🎉


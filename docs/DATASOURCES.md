# Data Sources
<!-- Updated: 2026-01-11 -->

Populate dropdowns and text fields from external databases or APIs.

---

## Source Types

| Type | Description |
|------|-------------|
| **Database** | MySQL query against external database |
| **API** | REST API endpoint with authentication |

---

## Features

| Feature | Description |
|---------|-------------|
| **Cascading Dropdowns** | Parent-child filtering |
| **Cascading Text Fields** | Auto-fill text from datasource |
| **Multi-Column Return** | Populate multiple fields from one query |
| **Caching** | Configurable TTL for performance |
| **Role Access** | Control which designers can use each source |

---

## Admin UI

**URL:** `/data-management/datasources/`

- Create/edit datasources
- Configure connections
- Test queries
- Manage access permissions

---

## API Endpoints

```
GET    /api/datasources/                     # List (admin)
POST   /api/datasources/                     # Create
GET    /api/datasources/{id}/                # Details
PUT    /api/datasources/{id}/                # Update
DELETE /api/datasources/{id}/                # Delete
GET    /api/datasources/{id}/options/        # Get options (auth)
GET    /api/datasources/{id}/preview/        # Preview data
GET    /api/public/datasources/{id}/options/ # Get options (public)
```

**Query Parameters:**
- `?parent_value=X` - Filter by parent column value (cascading)

---

## Cascading Dropdowns

**Setup:**
1. Create parent datasource (e.g., Countries)
2. Create child datasource with `parent_column` (e.g., country_id)
3. Configure child dropdown with parent question

**Flow:**
1. User selects country → triggers child load
2. Child dropdown fetches: `/api/.../options/?parent_value=AU`
3. Shows only cities in Australia

---

## Cascading Text Fields

Auto-fill text fields based on parent selection.

**Configuration:**
1. Add `text_short` question
2. Select datasource in "Auto-fill from Datasource"
3. Select parent question for filtering
4. Optional: Enable "Read-only"

**Behavior:**
- Single result → auto-fills immediately
- No results → clears field
- Read-only → user cannot edit

---

## Multi-Column Return

Populate multiple text fields from one datasource query.

**Setup:**
1. Enable `return_all_columns` on datasource
2. Each text field selects specific column

**Example:**
```
Parent: Employee dropdown (emp_id)
↓
Child datasource returns ALL columns:
  - email, phone, department, position
↓
Text fields map to specific columns:
  - Q1: email column
  - Q2: phone column
  - Q3: department column
```

**Benefits:**
- Single database query
- All data from same record
- Consistent data

---

## Database Configuration

```json
{
  "name": "Employee List",
  "source_type": "database",
  "connection_id": 1,
  "query": "SELECT emp_id AS value, full_name AS label FROM employees WHERE active = 1",
  "value_column": "emp_id",
  "label_column": "full_name",
  "parent_column": "department_id",
  "return_all_columns": true,
  "cache_ttl": 300
}
```

---

## API Configuration

```json
{
  "name": "Countries API",
  "source_type": "api",
  "api_url": "https://api.example.com/countries",
  "api_method": "GET",
  "api_auth_type": "bearer",
  "api_auth_token": "secret-token",
  "response_path": "data.countries",
  "value_field": "code",
  "label_field": "name"
}
```

**Auth Types:** none, api_key, bearer, basic, oauth2

---

## Files

```
backend/apps/datasources/
├── models.py       # DataSource, DataSourceConnection
├── engine.py       # Query execution
├── serializers.py  # API serializers
└── views.py        # DataSourceViewSet
```

# Form Builder - API Reference
<!-- Updated: 2026-01-11 -->

> **Base URL:** `/api/`  
> **Documentation:** `/api/docs/` (Swagger) | `/api/redoc/` (ReDoc)

---

## Table of Contents

1. [Authentication](#authentication)
2. [Users](#users)
3. [Forms](#forms)
4. [Sections](#sections)
5. [Questions](#questions)
6. [Responses](#responses)
7. [Data Sources](#data-sources)
8. [Database Connections (Admin)](#database-connections-admin)
9. [Logic Rules](#logic-rules)
10. [Webhooks](#webhooks)
11. [Database Actions](#database-actions)
12. [Approvals](#approvals)
13. [Settings](#settings)
14. [Public Endpoints](#public-endpoints)
15. [Error Handling](#error-handling)

---

## Authentication

The API supports both **Session** and **JWT** authentication.

### Login

```http
POST /api/auth/login/
Content-Type: application/json

{
  "username": "user@example.com",
  "password": "password123"
}
```

**Query Parameters:**
- `auth_type=jwt` — Return JWT tokens instead of session

**Response (Session):**
```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "user": {
      "id": 1,
      "username": "admin",
      "email": "admin@example.com",
      "role": "admin"
    }
  }
}
```

**Response (JWT):**
```json
{
  "success": true,
  "data": {
    "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "user": {...}
  }
}
```

### Logout

```http
POST /api/auth/logout/
```

### Refresh Token (JWT)

```http
POST /api/auth/token/refresh/
Content-Type: application/json

{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

### Using JWT

Include the access token in requests:

```http
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...
```

---

## Users

### List Users (Admin Only)

```http
GET /api/users/
```

**Query Parameters:**
- `role` — Filter by role (admin, designer, viewer, responder)
- `is_active` — Filter by active status
- `search` — Search by username/email

### Get Current User

```http
GET /api/users/me/
```

### Create User (Admin Only)

```http
POST /api/users/
Content-Type: application/json

{
  "username": "newuser",
  "email": "newuser@example.com",
  "password": "password123",
  "role": "designer",
  "first_name": "New",
  "last_name": "User"
}
```

### Update User

```http
PATCH /api/users/{id}/
Content-Type: application/json

{
  "first_name": "Updated",
  "role": "admin"
}
```

---

## Forms

### List Forms

```http
GET /api/forms/
```

**Query Parameters:**
- `status` — Filter by status (draft, published, archived)
- `mode` — Filter by mode (traditional, conversational, hybrid)
- `search` — Search by title
- `ordering` — Sort by field (-created_at, title, etc.)

**Response:**
```json
{
  "success": true,
  "data": {
    "count": 25,
    "next": "/api/forms/?page=2",
    "previous": null,
    "results": [
      {
        "id": 1,
        "title": "Customer Survey",
        "description": "Feedback form",
        "mode": "traditional",
        "status": "published",
        "slug": "customer-survey-abc123",
        "access_type": "public",
        "created_at": "2025-12-07T10:00:00Z"
      }
    ]
  }
}
```

### Create Form

```http
POST /api/forms/
Content-Type: application/json

{
  "title": "New Survey",
  "description": "A new survey form",
  "mode": "traditional",
  "access_type": "public",
  "theme_config": {
    "primary_color": "#3B82F6",
    "background_color": "#FFFFFF"
  }
}
```

### Get Form

```http
GET /api/forms/{id}/
```

### Update Form

```http
PATCH /api/forms/{id}/
Content-Type: application/json

{
  "title": "Updated Title",
  "status": "published"
}
```

### Delete Form

```http
DELETE /api/forms/{id}/
```

### Publish Form

```http
POST /api/forms/{id}/publish/
Content-Type: application/json

{
  "start_date": "2026-01-15T00:00:00Z",
  "end_date": "2026-02-15T23:59:59Z"
}
```

### Archive Form

```http
POST /api/forms/{id}/archive/
```

### Unpublish Form

```http
POST /api/forms/{id}/unpublish/
```

### Duplicate Form

```http
POST /api/forms/{id}/duplicate/
```

### Export Form Definition

```http
GET /api/forms/{id}/export/
```

Returns form structure as JSON (sections, questions, logic rules).

### Generate QR Code

```http
GET /api/forms/{id}/qrcode/
```

**Query Parameters:**
- `size` — Image size in pixels (default: 200)
- `format` — Output format: `png` (default), `svg`, or `data` (base64)

### Get Embed Code

```http
GET /api/forms/{id}/embed/
```

Returns iframe, modal, and drawer embed HTML snippets.

### Get Public Form

```http
GET /api/forms/{id}/public/
```

Returns form data for public respondents (no authentication required).

---

## Sections

### List Sections

```http
GET /api/forms/{form_id}/sections/
```

### Create Section

```http
POST /api/forms/{form_id}/sections/
Content-Type: application/json

{
  "title": "Personal Information",
  "description": "Enter your details",
  "mode": "traditional",
  "order_index": 0
}
```

### Update Section

```http
PATCH /api/sections/{id}/
Content-Type: application/json

{
  "title": "Updated Title"
}
```

### Delete Section

```http
DELETE /api/sections/{id}/
```

### Reorder Sections

```http
POST /api/forms/{form_id}/sections/reorder/
Content-Type: application/json

{
  "section_ids": [3, 1, 2]
}
```

---

## Questions

### List Questions

```http
GET /api/sections/{section_id}/questions/
```

### Create Question

```http
POST /api/sections/{section_id}/questions/
Content-Type: application/json

{
  "type": "text_short",
  "label": "What is your name?",
  "description": "Enter your full name",
  "required": true,
  "order_index": 0,
  "config": {
    "placeholder": "John Doe",
    "max_length": 100
  }
}
```

### Question Types

| Type | Description |
|------|-------------|
| `text_short` | Single-line text |
| `text_long` | Multi-line textarea |
| `number` | Numeric input |
| `email` | Email with validation |
| `phone` | Phone number |
| `date` | Date picker |
| `time` | Time picker |
| `radio` | Single choice |
| `checkbox` | Multiple choice |
| `dropdown` | Static dropdown |
| `dropdown_dynamic` | Database/API dropdown |
| `dropdown_cascade` | Cascading dropdown |
| `image_choice` | Image selection |
| `slider` | Range slider |
| `signature` | Digital signature |
| `geolocation` | GPS capture |
| `file_upload` | File upload |
| `matrix` | Rating matrix |
| `input_table` | Input table grid |
| `section_header` | Section divider |
| `content_image` | Image block |
| `content_video` | Video embed |
| `content_html` | HTML content |

### Update Question

```http
PATCH /api/questions/{id}/
Content-Type: application/json

{
  "label": "Updated question text",
  "required": false
}
```

### Delete Question

```http
DELETE /api/questions/{id}/
```

### Reorder Questions

```http
POST /api/forms/{form_id}/sections/{section_id}/questions/reorder/
Content-Type: application/json

{
  "question_ids": [5, 3, 4, 1, 2]
}
```

---

## Responses

### List Responses

```http
GET /api/forms/{form_id}/responses/
```

**Query Parameters:**
- `status` — Filter by status (draft, partial, submitted)
- `start_date` — Filter from date
- `end_date` — Filter to date
- `search` — Search respondent email

### Get Response Detail

```http
GET /api/forms/{form_id}/responses/{id}/
```

**Response:**
```json
{
  "success": true,
  "data": {
    "id": 1,
    "form": 5,
    "respondent": {
      "id": 10,
      "email": "user@example.com"
    },
    "status": "submitted",
    "submitted_at": "2025-12-07T15:30:00Z",
    "ip_address": "192.168.1.1",
    "answers": [
      {
        "question_id": 1,
        "question_label": "Your Name",
        "value": "John Doe"
      }
    ]
  }
}
```

### Edit Response (Admin)

```http
PATCH /api/forms/{form_id}/responses/{id}/
Content-Type: application/json

{
  "answers": [
    {
      "question_id": 1,
      "value": "Updated Answer"
    }
  ]
}
```

### Delete Response

```http
DELETE /api/forms/{form_id}/responses/{id}/
```

### Export CSV

```http
GET /api/forms/{form_id}/responses/export/csv/
```

### Export Excel

```http
GET /api/forms/{form_id}/responses/export/xlsx/
```

### Export JSON

```http
GET /api/forms/{form_id}/responses/export/json/
```

### Export Single Response as PDF

```http
GET /api/forms/{form_id}/responses/{id}/export/pdf/
```

### Analytics

```http
GET /api/forms/{form_id}/responses/analytics/
```

**Response:**
```json
{
  "success": true,
  "data": {
    "total_responses": 150,
    "submitted_count": 120,
    "draft_count": 30,
    "completion_rate": 80.0,
    "avg_completion_time": 245.5,
    "responses_over_time": [...],
    "peak_hours": [...]
  }
}
```

### Drop-off Analysis

```http
GET /api/forms/{form_id}/responses/dropoff/
```

### Question Charts

```http
GET /api/forms/{form_id}/responses/charts/
```

### Notification Logs

```http
GET /api/forms/{form_id}/responses/notification-logs/
```

Returns history of all email notification attempts for this form.

### Resend Notification

```http
POST /api/forms/{form_id}/responses/resend-notification/{log_id}/
```

Resend a specific failed notification.

---

## Data Sources

### List Data Sources (Designer)

```http
GET /api/datasources/
```

### Get Available Data Sources

```http
GET /api/datasources/available/
```

Returns datasources available for form questions.

### Get Data Source

```http
GET /api/datasources/{id}/
```

### Get Options

```http
GET /api/datasources/{id}/options/
```

**Query Parameters:**
- `parent_value` — For cascading dropdowns (filter by parent)
- `search` — Filter options by search term
- `limit` — Max results to return

### Preview Data

```http
GET /api/datasources/{id}/preview/
```

**Query Parameters:**
- `limit` — Number of rows (default: 10)

### Get Fetch Logs

```http
GET /api/datasources/{id}/logs/
```

Returns recent fetch history with timing and error info.

---

## Database Connections (Admin)

Admin-only endpoints for managing database connections.

### List Connections

```http
GET /api/admin/connections/
```

### Create Connection

```http
POST /api/admin/connections/
Content-Type: application/json

{
  "name": "Production MySQL",
  "db_type": "mysql",
  "host": "db.example.com",
  "port": 3306,
  "database": "app_db",
  "username": "readonly_user",
  "password": "password123"
}
```

### Test Connection

```http
POST /api/admin/connections/{id}/test/
```

### List Tables

```http
GET /api/admin/connections/{id}/tables/
```

### List Columns

```http
GET /api/admin/connections/{id}/columns/?table=users
```

### Admin Data Source CRUD

```http
GET /api/admin/datasources/
POST /api/admin/datasources/
GET /api/admin/datasources/{id}/
PATCH /api/admin/datasources/{id}/
DELETE /api/admin/datasources/{id}/
```

### Test Data Source

```http
POST /api/admin/datasources/{id}/test/
```

### Preview Data Source Data

```http
GET /api/admin/datasources/{id}/preview/?limit=20
```

---

## Logic Rules

### List Rules

```http
GET /api/forms/{form_id}/rules/
```

### Create Rule

```http
POST /api/forms/{form_id}/rules/
Content-Type: application/json

{
  "name": "Show follow-up question",
  "action": "show",
  "combinator": "and",
  "conditions": [
    {
      "question_id": 5,
      "operator": "equals",
      "value": "yes"
    }
  ],
  "target_question": 6,
  "is_active": true
}
```

### Condition Operators

| Operator | Description |
|----------|-------------|
| `equals` | Exact match |
| `not_equals` | Not equal |
| `contains` | Contains text |
| `not_contains` | Does not contain |
| `greater_than` | Numeric greater than |
| `less_than` | Numeric less than |
| `greater_or_equal` | Greater than or equal |
| `less_or_equal` | Less than or equal |
| `is_empty` | Field is empty |
| `is_not_empty` | Field has value |
| `starts_with` | Starts with text |
| `ends_with` | Ends with text |
| `in_list` | Value in list |
| `not_in_list` | Value not in list |

### Action Types

| Type | Description |
|------|-------------|
| `show` | Show question |
| `hide` | Hide question |
| `show_section` | Show section |
| `hide_section` | Hide section |
| `require` | Make required |
| `unrequire` | Make optional |
| `jump_to` | Jump to question |
| `skip` | Skip question |
| `set_value` | Set field value (autofill) |

### Update Rule

```http
PATCH /api/forms/{form_id}/rules/{id}/
```

### Delete Rule

```http
DELETE /api/forms/{form_id}/rules/{id}/
```

### Duplicate Rule

```http
POST /api/forms/{form_id}/rules/{id}/duplicate/
```

### Reorder Rules

```http
POST /api/forms/{form_id}/rules/reorder/
Content-Type: application/json

{
  "rule_ids": [3, 1, 2]
}
```

### Evaluate Rules

```http
POST /api/forms/{form_id}/rules/evaluate/
Content-Type: application/json

{
  "answers": {
    "5": "yes",
    "10": 25
  }
}
```

Returns which questions/sections to show/hide based on current answers.

---

## Webhooks

### List Webhooks

```http
GET /api/forms/{form_id}/webhooks/
```

### Create Webhook

```http
POST /api/forms/{form_id}/webhooks/
Content-Type: application/json

{
  "name": "Slack Notification",
  "url": "https://hooks.slack.com/services/xxx",
  "secret": "webhook-secret-for-signature",
  "events": ["submission"],
  "headers": {
    "X-Custom-Header": "value"
  },
  "is_active": true,
  "max_retries": 5
}
```

### Webhook Events

| Event | Description |
|-------|-------------|
| `submission` | New form submission |
| `update` | Response updated |
| `delete` | Response deleted |

### Test Webhook

```http
POST /api/forms/{form_id}/webhooks/{id}/test/
```

### Get Delivery Logs

```http
GET /api/forms/{form_id}/webhooks/{id}/logs/
```

### Retry Failed Deliveries

```http
POST /api/forms/{form_id}/webhooks/{id}/retry/
```

### Webhook Payload

```json
{
  "event": "submission",
  "timestamp": "2025-12-07T15:30:00Z",
  "form": {
    "id": 1,
    "title": "Customer Survey"
  },
  "response": {
    "id": 100,
    "submitted_at": "2025-12-07T15:30:00Z",
    "answers": [...]
  }
}
```

### Webhook Signature

Verify with HMAC-SHA256:

```python
import hmac
import hashlib

signature = request.headers.get('X-Webhook-Signature')
expected = 'sha256=' + hmac.new(
    secret.encode(),
    request.body,
    hashlib.sha256
).hexdigest()

if not hmac.compare_digest(signature, expected):
    raise ValueError('Invalid signature')
```

---

## Database Actions

Write form submission data to external databases.

### List Global Actions (Admin)

```http
GET /api/database-actions/
```

### Create Action (Admin)

```http
POST /api/database-actions/
Content-Type: application/json

{
  "name": "Write to CRM",
  "connection": 1,
  "target_table": "leads",
  "field_mappings": [
    {
      "source_field": "q_email",
      "target_column": "email",
      "transform": null
    },
    {
      "source_field": "q_name",
      "target_column": "full_name",
      "transform": "uppercase"
    }
  ],
  "execution_mode": "on_submit",
  "is_active": true
}
```

### Test Action (Dry Run)

```http
POST /api/database-actions/{id}/test/
Content-Type: application/json

{
  "sample_data": {
    "q_email": "test@example.com",
    "q_name": "John Doe"
  }
}
```

Returns SQL preview without executing.

### Form Database Action Assignments

```http
GET /api/forms/{form_id}/database-actions/
POST /api/forms/{form_id}/database-actions/
GET /api/forms/{form_id}/database-actions/{id}/
PATCH /api/forms/{form_id}/database-actions/{id}/
DELETE /api/forms/{form_id}/database-actions/{id}/
```

### Get Available Actions for Form

```http
GET /api/forms/{form_id}/database-actions/available/
```

### Get Execution Logs

```http
GET /api/forms/{form_id}/database-actions/{id}/logs/
```

---

## Approvals

### Get Workflow

```http
GET /api/forms/{form_id}/workflow/
```

### Create/Update Workflow

```http
POST /api/forms/{form_id}/workflow/
Content-Type: application/json

{
  "name": "Manager Approval",
  "is_active": true,
  "require_all_steps": true,
  "allow_self_approval": false
}
```

### Workflow Steps

```http
GET /api/forms/{form_id}/workflow/steps/
POST /api/forms/{form_id}/workflow/steps/
GET /api/forms/{form_id}/workflow/steps/{id}/
PATCH /api/forms/{form_id}/workflow/steps/{id}/
DELETE /api/forms/{form_id}/workflow/steps/{id}/
```

### Create Step

```http
POST /api/forms/{form_id}/workflow/steps/
Content-Type: application/json

{
  "name": "Manager Review",
  "approver_type": "user",
  "approvers": [5, 6],
  "can_reject": true,
  "require_comment": false,
  "order": 1
}
```

### Reorder Steps

```http
POST /api/forms/{form_id}/workflow/steps/reorder/
Content-Type: application/json

{
  "step_ids": [3, 1, 2]
}
```

### List Pending Approvals

```http
GET /api/approvals/pending/
```

### Get Approval Request

```http
GET /api/approvals/{id}/
```

### Approve Step

```http
POST /api/approvals/{id}/approve/
Content-Type: application/json

{
  "comment": "Looks good, approved!"
}
```

### Reject Step

```http
POST /api/approvals/{id}/reject/
Content-Type: application/json

{
  "comment": "Missing required information"
}
```

### Cancel Approval Request

```http
POST /api/approvals/{id}/cancel/
```

---

## Settings

### Get Public Settings (No Auth)

```http
GET /api/settings/public/
```

Returns branding and public configuration.

### Get System Settings (Admin)

```http
GET /api/settings/
```

### Update System Settings (Admin)

```http
PATCH /api/settings/
Content-Type: application/json

{
  "site_name": "My Form Builder",
  "default_from_email": "forms@example.com"
}
```

### Background Images

```http
GET /api/settings/background-images/
POST /api/settings/background-images/
GET /api/settings/background-images/{id}/
PATCH /api/settings/background-images/{id}/
DELETE /api/settings/background-images/{id}/
```

### Get Active Background Images

```http
GET /api/settings/background-images/active/
```

Returns active images for form designer background selection.

---

## Public Endpoints

These endpoints don't require authentication.

### Get Public Form

```http
GET /api/forms/{slug}/public/
```

or

```http
GET /api/public/forms/{slug}/
```

### Submit Form

```http
POST /api/forms/{slug}/submit/
Content-Type: application/json

{
  "answers": [
    {"question_id": 1, "value": "John Doe"},
    {"question_id": 2, "value": "john@example.com"},
    {"question_id": 3, "values": ["option1", "option2"]}
  ],
  "metadata": {
    "referrer": "https://example.com"
  }
}
```

### Finalize Submission

```http
POST /api/forms/{slug}/finalize/{response_id}/
```

Triggers post-submission actions (notifications, webhooks, database actions) after file uploads complete.

### Save Draft

```http
POST /api/forms/{slug}/draft/
Content-Type: application/json

{
  "answers": [...],
  "resume_token": "optional-existing-token"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "resume_token": "abc123xyz789"
  }
}
```

### Resume Form

```http
GET /api/forms/{slug}/resume/{resume_token}/
```

### Upload File

```http
POST /api/forms/{slug}/upload/
Content-Type: multipart/form-data

file: <file>
question_id: 5
response_id: 100 (optional, for existing draft)
```

### Get Data Source Options (Public)

```http
GET /api/public/datasources/{id}/options/
```

For dynamic dropdowns in public forms.

---

## Error Handling

### Error Response Format

```json
{
  "success": false,
  "message": "Error description",
  "errors": {
    "field_name": ["Error message 1", "Error message 2"]
  }
}
```

### HTTP Status Codes

| Code | Description |
|------|-------------|
| `200` | Success |
| `201` | Created |
| `204` | No Content (delete success) |
| `400` | Bad Request (validation error) |
| `401` | Unauthorized |
| `403` | Forbidden |
| `404` | Not Found |
| `429` | Rate Limited |
| `500` | Server Error |

### Common Errors

**Validation Error (400):**
```json
{
  "success": false,
  "message": "Validation failed",
  "errors": {
    "title": ["This field is required."],
    "email": ["Enter a valid email address."]
  }
}
```

**Authentication Error (401):**
```json
{
  "success": false,
  "message": "Authentication credentials were not provided."
}
```

**Permission Error (403):**
```json
{
  "success": false,
  "message": "You do not have permission to perform this action."
}
```

---

## Rate Limiting

| Endpoint Type | Limit |
|---------------|-------|
| Authentication | 5 requests/minute |
| API (authenticated) | 1000 requests/hour |
| Public submissions | 60 requests/minute |

Rate limit headers:
```http
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1701961200
```

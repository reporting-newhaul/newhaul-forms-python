# Form Builder - API Reference

> **Last Updated:** 2025-12-07  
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
8. [Logic Rules](#logic-rules)
9. [Webhooks](#webhooks)
10. [Approvals](#approvals)
11. [Public Endpoints](#public-endpoints)
12. [Error Handling](#error-handling)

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
```

### Archive Form

```http
POST /api/forms/{id}/archive/
```

### Duplicate Form

```http
POST /api/forms/{id}/duplicate/
```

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

---

## Data Sources

### List Data Sources

```http
GET /api/datasources/
```

### Create Data Source

```http
POST /api/datasources/
Content-Type: application/json

{
  "name": "Countries List",
  "source_type": "database",
  "config": {
    "table_name": "countries",
    "value_field": "id",
    "label_field": "name",
    "filter_field": "is_active",
    "filter_value": true
  },
  "cache_ttl": 3600
}
```

### API Data Source

```http
POST /api/datasources/
Content-Type: application/json

{
  "name": "Products API",
  "source_type": "api",
  "config": {
    "url": "https://api.example.com/products",
    "method": "GET",
    "headers": {
      "Authorization": "Bearer token"
    },
    "value_path": "data.items[].id",
    "label_path": "data.items[].name"
  }
}
```

### Test Connection

```http
POST /api/datasources/{id}/test/
```

### Get Options

```http
GET /api/datasources/{id}/options/
```

**Query Parameters:**
- `parent_value` — For cascading dropdowns
- `search` — Filter options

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
  "rule_type": "show",
  "conditions": {
    "all": [
      {
        "question_id": 5,
        "operator": "equals",
        "value": "yes"
      }
    ]
  },
  "actions": [
    {
      "type": "show",
      "target_type": "question",
      "target_id": 6
    }
  ],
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
| `is_empty` | Field is empty |
| `is_not_empty` | Field has value |

### Action Types

| Type | Description |
|------|-------------|
| `show` | Show question/section |
| `hide` | Hide question/section |
| `require` | Make required |
| `unrequire` | Make optional |
| `jump_to_section` | Navigate to section |
| `autofill` | Set field value |
| `end_form` | End submission |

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

## Approvals

### Get Workflow

```http
GET /api/forms/{form_id}/workflow/
```

### Create Workflow

```http
POST /api/forms/{form_id}/workflow/
Content-Type: application/json

{
  "name": "Manager Approval",
  "is_active": true,
  "require_all_steps": true,
  "allow_self_approval": false,
  "steps": [
    {
      "name": "Manager Review",
      "approver_type": "user",
      "approvers": [5, 6],
      "can_reject": true,
      "require_comment": false
    },
    {
      "name": "Director Approval",
      "approver_type": "role",
      "role": "admin",
      "can_reject": true
    }
  ]
}
```

### List Pending Approvals

```http
GET /api/approvals/pending/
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

---

## Public Endpoints

These endpoints don't require authentication.

### Get Public Form

```http
GET /api/public/forms/{slug}/
```

### Submit Form

```http
POST /api/public/forms/{slug}/submit/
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

### Save Draft

```http
POST /api/public/forms/{slug}/save-draft/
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
GET /api/public/forms/{slug}/resume/{resume_token}/
```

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

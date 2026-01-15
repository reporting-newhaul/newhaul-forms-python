# Webhooks
<!-- Updated: 2026-01-15 -->

Send HTTP POST requests to external URLs when form events occur.

---

## Features

| Feature | Details |
|---------|---------|
| **Events** | submission, update, delete |
| **Conditional Execution** | Trigger webhooks based on form field values |
| **Security** | HMAC-SHA256 signatures |
| **Retry** | Exponential backoff (1, 2, 4, 8, 16 min) |
| **Logs** | Full delivery audit trail |

---

## Configuration

**Location:** Form Builder → Webhooks button

1. **Add Webhook** → Enter URL
2. **Select Events** (submission, update, delete)
3. **Secret Key** (optional) - for HMAC signature verification
4. **Max Retries** (0-10, default: 5)
5. **Execution Conditions** (optional) - Set conditions for when to trigger
6. **Save**

---

## Conditional Execution

**NEW:** 2026-01-15

Webhooks can be configured to trigger only when specific conditions are met.

### Always Trigger (Default)

By default, webhooks trigger for all events with no conditions:

```json
{
  "execution_conditions": [],
  "condition_logic": "AND"
}
```

### Conditional Triggering

Add conditions to control when webhooks fire:

```json
{
  "name": "Premium Plan Webhook",
  "url": "https://api.example.com/premium",
  "events": ["submission"],
  "execution_conditions": [
    {
      "form_field": "plan",
      "operator": "equals",
      "value": "premium"
    }
  ],
  "condition_logic": "AND"
}
```

**Result:** Webhook only triggers when `plan` field equals "premium"

### Multiple Conditions

**AND Logic** (all conditions must be true):

```json
{
  "execution_conditions": [
    {"form_field": "plan", "operator": "equals", "value": "premium"},
    {"form_field": "age", "operator": "greater_or_equal", "value": 18}
  ],
  "condition_logic": "AND"
}
```

**OR Logic** (any condition must be true):

```json
{
  "execution_conditions": [
    {"form_field": "plan", "operator": "equals", "value": "premium"},
    {"form_field": "plan", "operator": "equals", "value": "enterprise"}
  ],
  "condition_logic": "OR"
}
```

### Available Operators

| Category | Operators |
|----------|-----------|
| **Equality** | equals, not_equals |
| **String** | contains, not_contains, starts_with, ends_with |
| **Empty** | is_empty, is_not_empty |
| **Numeric** | greater_than, less_than, greater_or_equal, less_or_equal |
| **Lists** | in_list, not_in_list |
| **Advanced** | regex_match |

### Use Cases

| Scenario | Configuration |
|----------|---------------|
| **Premium users only** | `plan equals "premium"` |
| **Email notifications for specific domains** | `email ends_with "@company.com"` |
| **High-value orders** | `total greater_than 1000` |
| **Required field filled** | `consent is_not_empty` |
| **Multiple plans** | `plan in_list ["premium", "enterprise"]` OR logic |

### Condition Evaluation

1. Form submitted
2. For each webhook:
   - Check if event matches
   - Evaluate execution conditions
   - If all pass → Trigger webhook
   - If any fail → Skip webhook (logged)

---

## API Endpoints

```
GET    /api/forms/{id}/webhooks/           # List webhooks
POST   /api/forms/{id}/webhooks/           # Create
PATCH  /api/forms/{id}/webhooks/{id}/      # Update
DELETE /api/forms/{id}/webhooks/{id}/      # Delete
POST   /api/forms/{id}/webhooks/{id}/test/ # Test webhook
GET    /api/forms/{id}/webhooks/{id}/logs/ # Delivery logs
```

---

## Payload Format

```json
{
  "event": "submission",
  "form_id": 5,
  "form_title": "Contact Form",
  "response_id": 123,
  "submitted_at": "2026-01-11T10:30:00Z",
  "data": {
    "name": "John Doe",
    "email": "john@example.com",
    "message": "Hello!"
  }
}
```

---

## HMAC Signature

If secret key configured, requests include:

```
X-Webhook-Signature: sha256=abc123...
```

**Verification (PHP example):**
```php
$signature = hash_hmac('sha256', $payload, $secret);
$valid = hash_equals('sha256=' . $signature, $_SERVER['HTTP_X_WEBHOOK_SIGNATURE']);
```

---

## Delivery Status

| Status | Description |
|--------|-------------|
| 🟢 Success | HTTP 2xx received |
| 🔴 Failed | Max retries exhausted |
| 🟡 Retrying | Pending retry (exponential backoff) |
| ⚪ Pending | Not yet attempted |

---

## Delivery Logs

Each delivery records:
- HTTP status code
- Response body
- Response time (ms)
- Error message (if failed)
- Attempt number
- Next retry time (if scheduled)

---

## Testing

1. Click **Test** button on webhook
2. Sends sample payload with `test: true`
3. Use [webhook.site](https://webhook.site) for testing

---

## Files

```
backend/apps/webhooks/
├── models.py       # Webhook, WebhookDelivery
├── serializers.py  # API serializers
├── views.py        # WebhookViewSet
└── tasks.py        # Delivery & retry logic
```

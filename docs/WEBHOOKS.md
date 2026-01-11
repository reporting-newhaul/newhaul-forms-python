# Webhooks
<!-- Updated: 2026-01-11 -->

Send HTTP POST requests to external URLs when form events occur.

---

## Features

| Feature | Details |
|---------|---------|
| **Events** | submission, update, delete |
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
5. **Save**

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

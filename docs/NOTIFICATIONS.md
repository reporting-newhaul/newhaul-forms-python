# Email Notifications
<!-- Updated: 2026-01-11 -->

Send email notifications when forms are submitted.

---

## Features

| Feature | Description |
|---------|-------------|
| **Multiple Notifications** | Configure multiple emails per form |
| **Conditional Send** | AND/OR logic to control when emails send |
| **Send-To Options** | Static email, form field, or routing rules |
| **Merge Tags** | Dynamic content replacement |
| **Conditional Blocks** | Dynamic sections based on field values |
| **File Attachments** | Include uploaded files |
| **Notification Logs** | Track delivery status |

---

## Configuration

**Location:** Form Builder → Notifications button

1. Click **Add Notification**
2. Configure name, recipients, subject, message
3. Optional: Enable conditional logic
4. Save

---

## Send-To Options

### Static Email
```
Send to: admin@company.com, backup@company.com
```

### Form Field
Select an email question → recipient is the submitted email address.

### Routing Rules
Multiple rules evaluated in order:
```
If "Department" equals "Sales" → sales@company.com
If "Department" equals "Support" → support@company.com
```

---

## Merge Tags

| Tag | Output |
|-----|--------|
| `{form_title}` | Form title |
| `{form_id}` | Form ID |
| `{response_id}` | Response ID |
| `{submission_date}` | Date (January 11, 2026) |
| `{submission_time}` | Time (02:30 PM) |
| `{ip_address}` | Respondent's IP |
| `{admin_link}` | Link to view response |
| `{all_fields}` | All submitted fields as table |
| `{field:123}` | Specific field value by ID |

---

## Conditional Logic

Control when notification sends based on form answers.

**Example:** Only send when Priority = "Urgent"

```json
{
  "use_conditional_logic": true,
  "conditional_logic": {
    "logic_type": "all",
    "action": "send",
    "conditions": [
      {"question_id": 5, "operator": "equals", "value": "Urgent"}
    ]
  }
}
```

**Operators:** equals, not_equals, contains, not_contains, is_empty, is_not_empty, greater_than, less_than

**Logic Types:**
- `all` - AND (all conditions must match)
- `any` - OR (any condition matches)

---

## Conditional Blocks

Dynamic content within the email body. See [CONDITIONAL_BLOCKS.md](CONDITIONAL_BLOCKS.md).

```
[if field:5 is "VIP"]
Welcome, VIP member!
[else]
Welcome!
[/if]
```

---

## File Attachments

Enable **"Attach uploaded files"** to include form file uploads in the email.

- All files from file_upload questions attached
- Original filenames preserved
- MIME types detected automatically

---

## Email Settings

| Setting | Source |
|---------|--------|
| **From Name** | Notification config → System Settings → empty |
| **From Email** | Notification config → System Settings → Django DEFAULT_FROM_EMAIL |
| **Reply-To** | Notification config |
| **CC/BCC** | Notification config (comma-separated) |

---

## Notification Logs

Each notification creates a log entry:

| Field | Description |
|-------|-------------|
| `status` | pending, sent, failed, skipped |
| `recipients` | List of email addresses |
| `subject` | Processed subject line |
| `error_message` | Error details (if failed) |
| `skip_reason` | Why skipped (if skipped) |
| `sent_at` | Timestamp when sent |
| `metadata` | CC, BCC, attachments info |

**API:** `GET /api/forms/{id}/responses/{id}/notification-logs/`

---

## Example Configuration

```json
{
  "name": "Admin Alert",
  "is_active": true,
  "event": "submission",
  "send_to_type": "email",
  "send_to_email": "admin@company.com",
  "subject": "New submission: {form_title}",
  "message": "<p>Response #{response_id} submitted on {submission_date}.</p>{all_fields}",
  "from_name": "Form Builder",
  "from_email": "noreply@company.com",
  "reply_to": "",
  "cc": "",
  "bcc": "archive@company.com",
  "attach_files": true,
  "auto_format": true,
  "use_conditional_logic": false
}
```

---

## Files

```
backend/apps/core/
├── notifications.py    # Main notification processing
├── email.py            # Email sending utilities

backend/apps/responses/
└── models.py           # NotificationLog model
```

**Entry Point:** `process_form_notifications(form, response, answers)`

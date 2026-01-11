# Default Values & Merge Tags
<!-- Updated: 2026-01-11 -->

Pre-populate form fields with static text or dynamic merge tags.

---

## Configuration

**Location:** Form Builder → Question → Advanced Settings → Default Value

**Supported Types:** text_short, text_long, email, number, phone, date, time, radio, checkbox, dropdown, slider

**Not Supported:** file upload, signature, geolocation, matrix, input table, dynamic dropdowns

---

## Static Values

Type the exact value to pre-fill:

```
Default Value: Please enter your response here
```

**Choice Fields:** Must exactly match option value (case-sensitive)
**Sliders:** Must be within min/max range

---

## Merge Tags

| Tag | Output |
|-----|--------|
| `{today}` | Current date (YYYY-MM-DD) |
| `{date:Y-m-d}` | Custom date format |
| `{time}` | Current time (HH:MM) |
| `{user:email}` | Logged-in user's email |
| `{user:name}` | Full name |
| `{user:first_name}` | First name |
| `{user:last_name}` | Last name |
| `{form:title}` | Form title |
| `{form:id}` | Form ID |

**Date Format:** `Y` = year, `m` = month, `d` = day

---

## Examples

### Email Pre-fill
```
Question: Your email
Default Value: {user:email}
→ john@example.com (logged-in) or empty (anonymous)
```

### Today's Date
```
Question: Submission date
Default Value: {today}
→ 2026-01-11
```

### Combined Tags
```
Question: Reference Number
Default Value: APP-{form:id}-{date:Ymd}
→ APP-42-20260111
```

---

## How to Insert

1. Click **{..}** button next to Default Value field
2. Select merge tag from dropdown
3. Tag appends to current value

---

## Priority Rules

Defaults NOT applied if:
- Question already has answer (saved draft)
- Value passed via URL parameters
- User previously answered in session

---

## Technical

- Stored in `Question.config['default_value']`
- Processed client-side in JavaScript
- User data from `window.__USER_DATA__`

**Location:** `backend/templates/forms/public.html` → `processDefaultValues()`, `processMergeTags()`

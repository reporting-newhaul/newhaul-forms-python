# Conditional Blocks in Email Notifications
<!-- Updated: 2026-01-11 -->

Dynamic email content using conditional blocks in notifications. Inspired by Gravity Forms.

---

## Syntax

```
[if field:123 is "value"]
    Content when true
[else]
    Content when false
[/if]
```

- `field:ID` - Reference by question ID
- Values in quotes
- `[else]` is optional
- Supports nesting (max 50 levels)

---

## Operators

| Operator | Description | Example |
|----------|-------------|---------|
| `is` | Equals (case-insensitive) | `[if field:5 is "admin"]` |
| `isnot` | Not equals | `[if field:5 isnot "guest"]` |
| `contains` | Contains substring | `[if field:10 contains "urgent"]` |
| `not_contains` | Does not contain | `[if field:10 not_contains "spam"]` |
| `starts_with` | Starts with | `[if field:3 starts_with "Mr."]` |
| `ends_with` | Ends with | `[if field:8 ends_with ".com"]` |
| `greater_than` | Numeric > | `[if field:15 greater_than "100"]` |
| `less_than` | Numeric < | `[if field:15 less_than "50"]` |
| `is_empty` | Field empty | `[if field:20 is_empty]` |
| `is_not_empty` | Field has value | `[if field:20 is_not_empty]` |

---

## Examples

### VIP Welcome
```
[if field:5 is "VIP"]
<h2>Welcome, VIP Member!</h2>
[else]
<h2>Welcome!</h2>
[/if]
```

### Priority Alert
```
[if field:10 is "Urgent"]
<div style="background: #fee; border-left: 4px solid #c00; padding: 12px;">
    ⚠️ URGENT - IMMEDIATE ATTENTION REQUIRED
</div>
[/if]
```

### Optional Field Display
```
[if field:3 is_not_empty]
<p><strong>Phone:</strong> {field:3}</p>
[/if]
```

### Budget Threshold
```
[if field:15 greater_than "5000"]
⚠️ High-value request - requires executive approval
[/if]
```

---

## UI Builder

1. Click **"Conditional Block"** in notification editor
2. Select field → operator → value
3. Check "Include [else] block" if needed
4. Click **"Insert Block"**

---

## Processing

1. Merge tags processed first
2. Conditional blocks evaluated second
3. Invalid syntax silently ignored
4. Missing fields return empty string

**Location:** `backend/apps/core/notifications.py` → `ConditionalBlockProcessor`

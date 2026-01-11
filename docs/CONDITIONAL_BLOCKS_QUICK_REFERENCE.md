# Conditional Blocks - Quick Reference

**Last Updated:** 2026-01-11

---

## Basic Syntax

```
[if field:ID operator "value"] <!-- Field Name -->
    Content when true
[/if]
```

```
[if field:ID operator "value"] <!-- Field Name -->
    Content when true
[else]
    Content when false
[/if]
```

**Tip:** The UI builder automatically adds `<!-- Field Name -->` comments to help you identify fields. These comments are ignored during processing.

---

## Operators Cheat Sheet

| Operator | Syntax | Example |
|----------|--------|---------|
| **Equals** | `is "value"` | `[if field:5 is "admin"]` |
| **Not Equals** | `isnot "value"` | `[if field:5 isnot "guest"]` |
| **Contains** | `contains "text"` | `[if field:10 contains "urgent"]` |
| **Not Contains** | `not_contains "text"` | `[if field:10 not_contains "spam"]` |
| **Starts With** | `starts_with "text"` | `[if field:3 starts_with "Mr."]` |
| **Ends With** | `ends_with "text"` | `[if field:8 ends_with ".com"]` |
| **Greater Than** | `greater_than "100"` | `[if field:15 greater_than "100"]` |
| **Less Than** | `less_than "50"` | `[if field:15 less_than "50"]` |
| **Is Empty** | `is_empty` | `[if field:20 is_empty]` |
| **Not Empty** | `is_not_empty` | `[if field:20 is_not_empty]` |

---

## Common Patterns

### Show/Hide Content

```
[if field:10 is_not_empty]
<p><strong>Notes:</strong> {field:10}</p>
[/if]
```

### Different Greetings

```
[if field:5 is "VIP"]
Welcome back, VIP member!
[else]
Welcome!
[/if]
```

### Priority Alerts

```
[if field:8 is "Urgent"]
🔴 HIGH PRIORITY - Immediate attention required
[/if]
```

### Conditional Instructions

```
[if field:12 is "Digital"]
Download link will be sent within 5 minutes.
[else]
Your order will ship in 2-3 business days.
[/if]
```

### Amount-Based Logic

```
[if field:20 greater_than "1000"]
✓ Qualifies for free shipping
[else]
Shipping: $15.00
[/if]
```

---

## Tips

✅ **DO:**
- Use field IDs, not labels: `field:123`
- Quote your values: `"value"`
- Test with sample submissions
- Use `[else]` for fallback content

❌ **DON'T:**
- Forget closing `[/if]` tag
- Use field labels: `field:Customer Type`
- Forget quotes around values
- Nest too deeply (max 50 levels)

---

## Using the UI Builder

1. Click **"Conditional Block"** button
2. Select **field** from dropdown
3. Choose **operator**
4. Enter **value** (if needed)
5. Check **"Include [else] block"** (optional)
6. Click **"Insert Block"**

---

## Troubleshooting

**Block not working?**
- Check field ID is correct (numeric)
- Ensure value is in quotes: `"value"`
- Verify closing `[/if]` tag exists
- Check operator spelling

**Content always shows?**
- Field value might not match exactly
- Try `contains` instead of `is`
- Check for extra spaces in value

**Content never shows?**
- Field might be empty
- Use `is_not_empty` to check first
- Verify field ID exists in form

---

## Examples by Type

### Text Fields
```
[if field:5 contains "urgent"]Priority handling[/if]
```

### Dropdowns/Radio
```
[if field:10 is "Option A"]Content for A[/if]
```

### Numbers
```
[if field:15 greater_than "100"]High value[/if]
```

### Checkboxes
```
[if field:20 contains "Newsletter"]Subscribed[/if]
```

### Email
```
[if field:8 ends_with "@company.com"]Internal user[/if]
```

---

## Advanced: Nesting

```
[if field:5 is "VIP"]
    VIP Member
    [if field:10 greater_than "5000"]
        Platinum VIP
    [else]
        Gold VIP
    [/if]
[/if]
```

---

## Combining with Merge Tags

```
[if field:8 is "Urgent"]
Dear {field:1}, your urgent request from {submission_date} 
has been escalated.
[else]
Dear {field:1}, thank you for your submission on {submission_date}.
[/if]
```

---

**Need more help?** See full documentation: `CONDITIONAL_BLOCKS_FEATURE.md`

# Conditional Blocks in Notifications

**Created:** 2026-01-11  
**Feature:** Dynamic email content using conditional blocks in notifications

---

## Overview

Conditional blocks allow you to create dynamic, personalized email notifications that display different content based on form field values. This feature is inspired by Gravity Forms' conditional shortcodes and provides powerful content customization capabilities.

---

## Table of Contents

1. [Basic Syntax](#basic-syntax)
2. [Supported Operators](#supported-operators)
3. [Usage Examples](#usage-examples)
4. [Advanced Features](#advanced-features)
5. [Best Practices](#best-practices)
6. [Technical Implementation](#technical-implementation)

---

## Basic Syntax

### Simple Conditional Block

```
[if field:123 is "value"] <!-- Customer Name -->
    This content only appears if field 123 equals "value"
[/if]
```

**Note:** The `<!-- Field Name -->` comment is automatically added by the UI builder to help you remember which field you're referencing. Comments are ignored during processing.

### With Else Block

```
[if field:123 is "VIP"]
    Welcome, VIP member! You get special treatment.
[else]
    Welcome, valued customer!
[/if]
```

### Syntax Components

- **`[if]`** - Opens a conditional block
- **`field:ID`** - References a form field by its question ID
- **`operator`** - Comparison operator (is, isnot, contains, etc.)
- **`"value"`** - The value to compare against (in quotes)
- **`[else]`** - Optional alternate content
- **`[/if]`** - Closes the conditional block

---

## Supported Operators

### Equality Operators

| Operator | Description | Example |
|----------|-------------|---------|
| `is` | Equals (case-insensitive) | `[if field:5 is "admin"]` |
| `isnot` | Not equals (case-insensitive) | `[if field:5 isnot "guest"]` |

### String Operators

| Operator | Description | Example |
|----------|-------------|---------|
| `contains` | Contains substring | `[if field:10 contains "urgent"]` |
| `not_contains` | Does not contain substring | `[if field:10 not_contains "spam"]` |
| `starts_with` | Starts with string | `[if field:3 starts_with "Mr."]` |
| `ends_with` | Ends with string | `[if field:8 ends_with ".com"]` |

### Numeric Operators

| Operator | Description | Example |
|----------|-------------|---------|
| `greater_than` | Numeric greater than | `[if field:15 greater_than "100"]` |
| `less_than` | Numeric less than | `[if field:15 less_than "50"]` |

### Empty Check Operators

| Operator | Description | Example |
|----------|-------------|---------|
| `is_empty` | Field is empty/not answered | `[if field:20 is_empty]` |
| `is_not_empty` | Field has a value | `[if field:20 is_not_empty]` |

**Note:** `is_empty` and `is_not_empty` don't require a value parameter.

---

## Usage Examples

### Example 1: Customer Type Personalization

**Scenario:** Different greeting based on customer type

```
[if field:5 is "VIP"]
<h2>Welcome Back, VIP Member!</h2>
<p>As a VIP, you have access to our exclusive lounge and priority support.</p>
[else]
<h2>Welcome!</h2>
<p>Thank you for choosing our service.</p>
[/if]
```

### Example 2: Priority-Based Routing

**Scenario:** Highlight urgent requests

```
<h3>New Support Request</h3>

[if field:10 is "Urgent"]
<div style="background-color: #fee; border-left: 4px solid #c00; padding: 12px;">
    <strong>⚠️ URGENT REQUEST - IMMEDIATE ATTENTION REQUIRED</strong>
</div>
[/if]

<p><strong>Priority:</strong> {field:10}</p>
<p><strong>Issue:</strong> {field:11}</p>
```

### Example 3: Conditional Instructions

**Scenario:** Show different instructions based on product selection

```
<p>Thank you for your order!</p>

[if field:8 is "Digital Download"]
<div style="background-color: #e7f3ff; padding: 15px; border-radius: 8px;">
    <h4>Download Instructions</h4>
    <p>Your download link will be sent to your email within 5 minutes.</p>
    <p>The link will expire in 7 days.</p>
</div>
[/if]

[if field:8 is "Physical Product"]
<div style="background-color: #f0f9ff; padding: 15px; border-radius: 8px;">
    <h4>Shipping Information</h4>
    <p>Your order will be shipped within 2-3 business days.</p>
    <p>You will receive a tracking number once shipped.</p>
</div>
[/if]
```

### Example 4: Budget-Based Approval

**Scenario:** Different approval process based on amount

```
<h3>New Purchase Request</h3>

<p><strong>Amount:</strong> ${field:15}</p>
<p><strong>Department:</strong> {field:12}</p>

[if field:15 greater_than "5000"]
<div style="background-color: #fff3cd; padding: 12px; border-radius: 6px;">
    <strong>⚠️ High-Value Request</strong>
    <p>This request requires executive approval due to the amount exceeding $5,000.</p>
</div>
[/if]

[if field:15 less_than "500"]
<div style="background-color: #d4edda; padding: 12px; border-radius: 6px;">
    <strong>✓ Standard Request</strong>
    <p>This request can be processed through normal channels.</p>
</div>
[/if]
```

### Example 5: Optional Field Display

**Scenario:** Only show a field if it was filled out

```
<h3>Contact Information</h3>

<p><strong>Name:</strong> {field:1}</p>
<p><strong>Email:</strong> {field:2}</p>

[if field:3 is_not_empty]
<p><strong>Phone:</strong> {field:3}</p>
[/if]

[if field:4 is_not_empty]
<p><strong>Company:</strong> {field:4}</p>
[/if]

[if field:5 is_empty]
<p><em>No additional comments provided.</em></p>
[else]
<p><strong>Comments:</strong> {field:5}</p>
[/if]
```

### Example 6: Multi-Condition Content

**Scenario:** Different content for multiple conditions

```
<h3>Event Registration Confirmation</h3>

[if field:20 is "Standard"]
<p>Thank you for registering for the standard ticket.</p>
<p><strong>Price:</strong> $50</p>
<p><strong>Access:</strong> Main conference hall</p>
[/if]

[if field:20 is "Premium"]
<p>Thank you for registering for the premium ticket.</p>
<p><strong>Price:</strong> $150</p>
<p><strong>Access:</strong> Main hall + VIP lounge + Workshops</p>
[/if]

[if field:20 is "Enterprise"]
<p>Thank you for registering for the enterprise package.</p>
<p><strong>Price:</strong> $500</p>
<p><strong>Access:</strong> All areas + Private networking + 1-on-1 consultations</p>
[/if]
```

---

## Advanced Features

### Nested Conditional Blocks

You can nest conditional blocks for complex logic:

```
[if field:5 is "VIP"]
    <h2>VIP Member Benefits</h2>
    
    [if field:10 greater_than "10000"]
        <p>As a Platinum VIP with over $10,000 in purchases, you receive:</p>
        <ul>
            <li>Free shipping for life</li>
            <li>24/7 dedicated support</li>
            <li>Exclusive product previews</li>
        </ul>
    [else]
        <p>As a VIP member, you receive:</p>
        <ul>
            <li>Priority support</li>
            <li>Special discounts</li>
        </ul>
    [/if]
[/if]
```

### Combining with Merge Tags

Conditional blocks work seamlessly with merge tags:

```
[if field:8 is "Urgent"]
<p>Dear {field:1},</p>
<p>Your urgent request submitted on {submission_date} at {submission_time} has been flagged for immediate attention.</p>
<p>Our team will contact you within 1 hour.</p>
[else]
<p>Dear {field:1},</p>
<p>Thank you for your submission on {submission_date}. We will respond within 24 hours.</p>
[/if]
```

### HTML and Styling

Use full HTML within conditional blocks:

```
[if field:15 is "Critical"]
<table style="width: 100%; background-color: #fee; border: 2px solid #c00;">
    <tr>
        <td style="padding: 20px;">
            <h2 style="color: #c00; margin: 0;">🚨 CRITICAL ALERT</h2>
            <p style="font-size: 16px; margin: 10px 0 0 0;">
                This issue requires immediate attention from the on-call team.
            </p>
        </td>
    </tr>
</table>
[/if]
```

---

## Best Practices

### 1. Use Clear Field References

Always use the field ID, not the field label:

✅ **Good:** `[if field:123 is "value"]`  
❌ **Bad:** `[if "Customer Type" is "value"]`

### 2. Quote Your Values

Always wrap comparison values in quotes:

✅ **Good:** `[if field:5 is "admin"]`  
❌ **Bad:** `[if field:5 is admin]`

### 3. Case-Insensitive Comparisons

Remember that `is`, `isnot`, `contains`, etc. are case-insensitive:

```
[if field:5 is "VIP"]
    Matches: "VIP", "vip", "Vip", "vIp"
[/if]
```

### 4. Test Your Conditions

Before deploying, test notifications with different form submissions to ensure conditions work as expected.

### 5. Provide Fallback Content

Use `[else]` blocks to provide default content:

```
[if field:10 is_not_empty]
    <p>Special instructions: {field:10}</p>
[else]
    <p>No special instructions provided.</p>
[/if]
```

### 6. Keep It Readable

Format your conditional blocks with proper indentation:

```
[if field:5 is "Premium"]
    <div class="premium-section">
        <h3>Premium Benefits</h3>
        <ul>
            <li>Benefit 1</li>
            <li>Benefit 2</li>
        </ul>
    </div>
[/if]
```

### 7. Combine with Conditional Logic

Use both:
- **Conditional Logic** (form settings) - Controls WHETHER the notification sends
- **Conditional Blocks** (message content) - Controls WHAT content appears

Example: Send to VIP team only for VIP customers (conditional logic), and show different content based on purchase amount (conditional blocks).

---

## Technical Implementation

### Processing Order

1. **Merge tags** are processed first
2. **Conditional blocks** are evaluated second (can reference merge tag results)

### Field Value Handling

- **List values** (checkboxes, multi-select): Converted to comma-separated string
- **Empty values**: Treated as empty string
- **Numeric comparisons**: Automatically converted to numbers

### Nesting Limit

- Maximum 50 iterations to prevent infinite loops
- Innermost blocks are processed first

### Error Handling

- Invalid syntax is silently ignored (block removed)
- Missing field IDs return empty string
- Failed numeric conversions return false

---

## Using the UI Builder

### Inserting Conditional Blocks

1. Click **"Conditional Block"** button in the notification editor
2. Select the **field** you want to check
3. Choose an **operator** (is, contains, greater_than, etc.)
4. Enter the **comparison value** (if needed)
5. Optionally check **"Include [else] block"**
6. Click **"Insert Block"**

The builder will insert a template like:

```
[if field:123 is "value"]
    Content when condition is true
[else]
    Content when condition is false
[/if]
```

### Editing Blocks

After insertion, you can:
- Edit the field ID, operator, or value directly in the textarea
- Add or remove `[else]` blocks manually
- Nest blocks by copying and pasting
- Combine with merge tags

---

## Troubleshooting

### Block Not Working

**Check:**
1. Field ID is correct (use the actual numeric ID)
2. Value is in quotes: `"value"` not `value`
3. Closing `[/if]` tag is present
4. Operator is spelled correctly

### Content Always Shows/Never Shows

**Possible causes:**
1. Field value doesn't match exactly (check case, spaces)
2. Using wrong operator (e.g., `is` instead of `contains`)
3. Field is empty when you expect a value

### Nested Blocks Not Working

**Ensure:**
1. Each `[if]` has a matching `[/if]`
2. Nesting doesn't exceed 50 levels
3. Inner blocks are properly closed before outer blocks

---

## Examples by Use Case

### Customer Support

```
[if field:priority is "High"]
🔴 HIGH PRIORITY - Response required within 2 hours
[else]
Standard priority - Response within 24 hours
[/if]
```

### E-commerce

```
[if field:total greater_than "100"]
🎉 Free shipping applied!
[else]
Add ${field:shipping_cost} for shipping
[/if]
```

### Event Registration

```
[if field:dietary is_not_empty]
Dietary requirements: {field:dietary}
[else]
No dietary requirements specified
[/if]
```

### HR/Recruitment

```
[if field:experience greater_than "5"]
Senior position - Fast-track interview process
[else]
Standard interview process
[/if]
```

---

## API Reference

### ConditionalBlockProcessor Class

**Location:** `backend/apps/core/notifications.py`

**Methods:**
- `process(content: str) -> str` - Process all conditional blocks
- `_evaluate_condition(condition_str: str) -> bool` - Evaluate single condition

**Supported Operators:**
- `is`, `isnot`, `contains`, `not_contains`
- `starts_with`, `ends_with`
- `greater_than`, `less_than`
- `is_empty`, `is_not_empty`

---

## Migration Notes

### Existing Notifications

Existing notifications continue to work without changes. Conditional blocks are opt-in.

### Backward Compatibility

- Notifications without conditional blocks work exactly as before
- Invalid block syntax is ignored (fails gracefully)
- No database migrations required

---

## Future Enhancements

Potential future additions:
- Multiple field conditions: `[if field:1 is "A" AND field:2 is "B"]`
- Regex pattern matching: `[if field:5 matches "pattern"]`
- Date/time comparisons: `[if field:10 before "2026-12-31"]`
- Array operations: `[if field:5 in ["A", "B", "C"]]`

---

## Support

For questions or issues with conditional blocks:
1. Check this documentation
2. Review the examples
3. Test with sample form submissions
4. Check notification logs for errors

---

**Last Updated:** 2026-01-11  
**Version:** 1.0.0

# Default Values Feature

**Created:** 2026-01-09  
**Status:** Implemented

## Overview

Default values allow form builders to pre-populate form fields with static text or dynamic merge tags. This feature reduces manual input for respondents, streamlines the form submission process, and enables powerful automation through merge tags.

Based on Gravity Forms' [default value implementation](https://docs.gravityforms.com/populate-a-default-value/), our version provides similar functionality with additional enhancements specific to our form builder.

---

## What is a Default Value?

A **default value** is a value for a form field that is pre-populated when the form loads. It appears in the field before the user interacts with it and will be submitted as the answer if the user doesn't change it.

**Use Cases:**
- Pre-fill user email from their account
- Set current date/time in date/time fields
- Display form title or ID for reference
- Auto-select common options in choice fields
- Pre-populate numeric ranges in sliders

---

## Configuration Location

Default values are configured in the **Form Builder** under the question's **Advanced Settings** section.

**Supported Question Types:**
- Text (Short & Long)
- Email
- Number
- Phone
- Date
- Time
- Radio (Single Choice)
- Checkbox (Multiple Choice)
- Dropdown
- Slider/Scale

**Not Supported:**
- File Upload
- Signature
- Geolocation
- Matrix/Rating Grid
- Input Table
- Dynamic Dropdowns (options loaded from datasources)
- Content Blocks (non-input types)

---

## Configuration Options

### 1. Static Values

The simplest option is to type a static value that will be the same for all form respondents.

**Example:**
```
Default Value: Please enter your response here
```

**For Choice Fields:**
The default value must **exactly match** an option's value to be auto-selected.

```
Options:
  - Option 1 (value: "Option 1")
  - Option 2 (value: "Option 2")
  
Default Value: Option 1  ✅ Will auto-select
Default Value: option 1  ❌ Won't work (case-sensitive)
```

**For Sliders:**
The value must be a number within the configured min/max range.

```
Slider config: min=0, max=100
Default Value: 50  ✅ Valid
Default Value: 150 ❌ Out of range (ignored)
```

---

### 2. Merge Tags

Merge tags are dynamic placeholders that get replaced with actual data when the form loads. They allow personalization and automation.

#### Available Merge Tags

**Date & Time:**

| Merge Tag | Output | Example |
|-----------|--------|---------|
| `{today}` | Current date (YYYY-MM-DD) | 2026-01-09 |
| `{date:Y-m-d}` | Custom date format | 2026-01-09 |
| `{time}` | Current time (HH:MM) | 14:30 |

**Date Format Options:**
- `Y` - 4-digit year (2026)
- `m` - 2-digit month (01-12)
- `d` - 2-digit day (01-31)

**User Information** (requires logged-in user):

| Merge Tag | Output |
|-----------|--------|
| `{user:email}` | User's email address |
| `{user:name}` | Full name (first + last) |
| `{user:first_name}` | First name only |
| `{user:last_name}` | Last name only |

**Form Information:**

| Merge Tag | Output |
|-----------|--------|
| `{form:title}` | Form title |
| `{form:id}` | Form ID (numeric) |

#### Inserting Merge Tags

1. Click the **{..}** button next to the Default Value field
2. Select a merge tag from the dropdown list
3. The tag will be appended to your current value
4. You can combine multiple merge tags with static text

**Example:**
```
Hello {user:first_name}, today is {today}
→ Hello John, today is 2026-01-09
```

---

## How It Works

### Processing Flow

1. **Form Load:** User opens the form
2. **Fetch Data:** Form configuration loads from server
3. **Process Defaults:** `processDefaultValues()` runs for all questions
4. **Merge Tags:** `processMergeTags()` replaces tags with actual values
5. **Populate Answers:** Processed values populate the `answers` object
6. **Render Form:** Fields display with default values

### Priority Rules

Default values are **NOT applied** if:
- Question already has an answer (from saved draft)
- Value was passed via URL parameters
- User previously answered during current session

This prevents overwriting user data or saved progress.

### Type-Specific Behavior

**Text Fields (text_short, text_long, email, phone):**
- Default value is set as-is after merge tag processing
- No validation at default value stage

**Number Fields:**
- Value is parsed as float
- Invalid numbers are ignored (field remains empty)

**Date/Time Fields:**
- Must be in correct format (YYYY-MM-DD for date, HH:MM for time)
- Invalid formats are ignored

**Choice Fields (radio, checkbox, dropdown):**
- Value must exactly match an option's `value` property
- Case-sensitive matching
- If no match, field remains empty/unselected

**Checkbox:**
- Default value selects ONE option (first match)
- Value becomes an array: `['Option 1']`

**Slider:**
- Value must be numeric
- Must be within configured min/max range
- Out-of-range values are ignored

---

## Visual Feedback

### In Builder

After saving your form and refreshing the builder:
- Default values display in the **preview panel**
- Text inputs show the value
- Choice fields show selections if value matches
- Provides immediate visual confirmation

### On Public Form

When respondents open the form:
- Fields are pre-populated with processed values
- Merge tags are replaced (not visible to users)
- Users can edit or clear default values as normal

---

## Examples

### Example 1: Email Field with User's Email

**Configuration:**
```
Question: What is your email address?
Type: Email
Default Value: {user:email}
```

**Result:**
- Logged-in user: Field pre-filled with `john@example.com`
- Anonymous user: Field is empty

---

### Example 2: Date Field with Current Date

**Configuration:**
```
Question: When are you filling this form?
Type: Date
Default Value: {today}
```

**Result:**
- Field shows: `2026-01-09` (current date)

---

### Example 3: Dropdown with Pre-selected Option

**Configuration:**
```
Question: How did you hear about us?
Type: Dropdown
Options:
  - Google Search (value: Google Search)
  - Social Media (value: Social Media)
  - Friend Referral (value: Friend Referral)
Default Value: Google Search
```

**Result:**
- "Google Search" is pre-selected in dropdown

---

### Example 4: Text with Combined Merge Tags

**Configuration:**
```
Question: Application Number
Type: Text (Short)
Default Value: APP-{form:id}-{date:Ymd}-{user:last_name}
```

**Result:**
- Logged-in user "Smith" on Jan 9, 2026: `APP-42-20260109-Smith`
- Anonymous user: `APP-42-20260109-`

---

## Technical Implementation

### Backend (Django)

**Model:**
- Default values stored in `Question.config['default_value']`
- No schema changes required (uses existing JSON field)

**API:**
- No backend processing
- Default values sent to frontend as-is
- Processing happens client-side in JavaScript

### Frontend (Alpine.js)

**Builder (`builder.html`):**
```javascript
// Helper methods
insertMergeTag(mergeTag)       // Append merge tag to default_value
getDefaultValuePlaceholder(type) // Get contextual placeholder

// Config UI
<textarea x-model="selectedQuestion.config.default_value">
```

**Public Form (`public.html`):**
```javascript
// Processing
processDefaultValues()  // Main entry point, loops through questions
processMergeTags(value) // Replace merge tags with values

// Execution
init() {
    // ...
    this.processDefaultValues(); // After checkbox init, before datasources
    // ...
}
```

**User Data:**
```html
<script>
    window.__USER_DATA__ = {
        email: "{{ user.email|escapejs }}",
        first_name: "{{ user.first_name|escapejs }}",
        // ...
    };
</script>
```

---

## Best Practices

1. **Use Meaningful Defaults:** Choose defaults that represent the most common response
2. **Don't Overwhelm:** Too many pre-filled fields can confuse users
3. **Test with Both User Types:** Check behavior for logged-in vs anonymous users
4. **Choice Field Caution:** Ensure default value exactly matches an option
5. **Date Format Consistency:** Use `{today}` for date fields, not custom formats
6. **Combine Thoughtfully:** Mix static text and merge tags sparingly
7. **Slider Ranges:** Ensure default is within min/max, or users see empty field
8. **Privacy Consideration:** Don't pre-fill sensitive fields unnecessarily

---

## Limitations

1. **No Field Merge Tags:** You cannot use values from other questions as defaults
   - Workaround: Use Logic Rules to "Set Value" action instead
   
2. **Simple Date Formatting:** Only basic format codes supported (Y, m, d)
   - More complex formats may not work as expected
   
3. **Client-Side Only:** Merge tags processed in browser, not on server
   - Timestamps reflect user's local time, not server time
   
4. **No Dynamic Updates:** Default values set once on load
   - Don't dynamically update if conditions change (use logic rules for that)

---

## Comparison with Gravity Forms

**Similar:**
- Merge tag syntax (`{tag}`)
- Static value support
- Choice field matching requirement
- Visual preview in builder

**Differences:**
- **More Merge Tags:** We support `{form:id}`, `{form:title}`
- **No Field Merge Tags:** GF allows `{field:5}`, we don't (yet)
- **Client-Side Processing:** GF processes server-side, we process client-side
- **Simplified Date Formats:** GF supports full PHP date formats, we support basic ones

---

## Future Enhancements

Potential improvements for future releases:

1. **Field Merge Tags:** Reference other question answers
2. **Custom Merge Tags:** User-defined merge tags via settings
3. **Advanced Date Formatting:** Full support for complex date formats
4. **IP Address Tag:** `{ip}` for user's IP address
5. **Query String Tags:** `{query:param}` for URL parameters
6. **Server-Side Processing:** Option to process merge tags on backend
7. **Conditional Defaults:** Different defaults based on logic rules

---

## Troubleshooting

**Default value not showing:**
- Check if question type supports default values
- Verify merge tag syntax is correct (case-sensitive)
- Ensure no saved draft is overriding the default
- For choice fields, check value matches option exactly

**User merge tags return empty:**
- Verify user is logged in (check browser console for `__USER_DATA__`)
- Confirm user has the field populated (e.g., `first_name` set)

**Date format not working:**
- Use `{today}` for simple dates
- For custom formats, stick to Y, m, d codes
- Check browser console for errors

**Slider default ignored:**
- Ensure value is numeric
- Check it's within min/max range
- Verify config has `min` and `max` set

---

## References

- [Gravity Forms - Populate Default Value](https://docs.gravityforms.com/populate-a-default-value/)
- Implementation: `backend/templates/forms/builder.html` (lines 1748-1805)
- Implementation: `backend/templates/forms/public.html` (lines 1003, 1834-1967)

---

**Last Updated:** 2026-01-09  
**Version:** 1.0

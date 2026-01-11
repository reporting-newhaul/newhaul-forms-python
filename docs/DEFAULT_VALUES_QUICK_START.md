# Default Values - Quick Start Guide

**Created:** 2026-01-09

Get started with default values in 5 minutes.

---

## Basic Usage

### Step 1: Open Form Builder

1. Navigate to your form in the Form Builder
2. Click on any question you want to add a default value to

### Step 2: Add Default Value

1. In the right panel, scroll to **Advanced Settings**
2. Find the **Default Value** field
3. Enter your value (static text or merge tag)

### Step 3: Save & Test

1. Click **Save** (top bar)
2. Click **Preview** to see the default value in action
3. Refresh the preview if needed

---

## Quick Examples

### Example 1: Current Date

```
Question Type: Date
Default Value: {today}
```

**Result:** Field shows today's date (e.g., 2026-01-09)

---

### Example 2: User's Email

```
Question Type: Email
Default Value: {user:email}
```

**Result:** 
- Logged-in user: Shows their email
- Anonymous user: Empty field

---

### Example 3: Pre-selected Dropdown

```
Question Type: Dropdown
Options:
  - Yes (value: Yes)
  - No (value: No)
  - Maybe (value: Maybe)
  
Default Value: Yes
```

**Result:** "Yes" is pre-selected

---

### Example 4: Personalized Greeting

```
Question Type: Text (Short)
Default Value: Hello {user:first_name}, welcome to {form:title}!
```

**Result:** "Hello John, welcome to Customer Survey!"

---

## Using the Merge Tag Picker

Instead of typing merge tags manually, use the **{..}** button:

1. Click **{..}** next to Default Value field
2. Choose a merge tag from the dropdown:
   - **Date/Time:** `{today}`, `{time}`, `{date:Y-m-d}`
   - **User Info:** `{user:email}`, `{user:name}`, `{user:first_name}`, `{user:last_name}`
   - **Form Info:** `{form:title}`, `{form:id}`
3. The tag is inserted at the end of your current value

**Tip:** You can combine multiple tags:
```
{user:name} - {today} - Application #{form:id}
```

---

## Supported Question Types

✅ **Supported:**
- Text (Short & Long)
- Email
- Number
- Phone  
- Date
- Time
- Radio
- Checkbox
- Dropdown
- Slider

❌ **Not Supported:**
- File Upload
- Signature
- Geolocation
- Matrix
- Input Table
- Dynamic Dropdowns
- Content Blocks

---

## Common Patterns

### Pattern 1: Form Submission Timestamp
```
Question: Submission Date
Type: Date
Default Value: {today}
```

### Pattern 2: Auto-fill User Contact
```
Question: Your Email
Type: Email
Default Value: {user:email}

Question: Your Name
Type: Text (Short)
Default Value: {user:name}
```

### Pattern 3: Reference Number
```
Question: Reference Number (do not edit)
Type: Text (Short)
Default Value: REF-{form:id}-{date:Ymd}
```

### Pattern 4: Common Selection
```
Question: Preferred Contact Method
Type: Radio
Options: Email, Phone, Text
Default Value: Email
```

---

## Important Notes

1. **Choice Fields:** Default value must **exactly match** an option's value (case-sensitive)
2. **Overrides:** Saved drafts and URL parameters take priority over defaults
3. **Anonymous Users:** `{user:*}` tags return empty for non-logged-in users
4. **Validation:** Default values are NOT validated until form submission

---

## Testing Checklist

- [ ] Save form after adding default values
- [ ] Test in Preview mode
- [ ] Test as logged-in user
- [ ] Test as anonymous user (incognito mode)
- [ ] Verify choice field selections work
- [ ] Check merge tags are replaced (not visible)
- [ ] Confirm users can edit/clear defaults

---

## Need Help?

**Common Issues:**

**Q: Default value not showing**
- A: Check if the question type supports it (see list above)

**Q: Merge tag shows as literal text (e.g., "{today}")**
- A: Check spelling and syntax - tags are case-sensitive

**Q: Choice field not auto-selected**
- A: Ensure default value exactly matches the option's value

**Q: User merge tags are empty**
- A: User must be logged in for `{user:*}` tags to work

---

**Full Documentation:** See [DEFAULT_VALUES_FEATURE.md](./DEFAULT_VALUES_FEATURE.md)

**Last Updated:** 2026-01-09

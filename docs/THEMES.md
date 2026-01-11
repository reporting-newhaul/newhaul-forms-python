# UI Themes System

**Last Updated:** 2026-01-11

## Overview

The Form Builder includes a comprehensive, extensible theming system that allows administrators to customize the visual appearance of the entire application. Themes control colors, fonts, gradients, and custom CSS styles through a flexible JSON-based configuration.

## Table of Contents

- [Features](#features)
- [Built-in Themes](#built-in-themes)
- [Theme Architecture](#theme-architecture)
- [Using Themes](#using-themes)
- [Creating New Themes](#creating-new-themes)
- [Editing Themes](#editing-themes)
- [Theme Configuration Reference](#theme-configuration-reference)
- [Advanced Customization](#advanced-customization)
- [API Reference](#api-reference)

---

## Features

- **Extensible Design**: Add unlimited themes without code changes
- **JSON Configuration**: Define color schemes as simple JSON objects
- **User Preferences**: Per-user theme selection persisted in localStorage
- **System Themes**: Protected themes that cannot be deleted
- **Custom CSS Support**: Add advanced styling overrides
- **Live Preview**: See color samples before applying
- **API Management**: Full REST API for theme CRUD operations

---

## Built-in Themes

### 1. Form Builder (Default)
A clean, modern interface with blue accents designed for professional form management.

**Color Palette:**
- Background: Light gray (#f9fafb)
- Primary: Blue (#2563eb - #3b82f6 series)
- Cards: White (#ffffff)
- Text: Dark gray (#111827)

**Best For:** General use, professional environments, data entry workflows

### 2. Dark Dashboard
A dark theme with blue gradients inspired by operations dashboards, ideal for monitoring and analytics.

**Color Palette:**
- Background: Dark slate (#0f172a)
- Primary: Blue (#2563eb - #3b82f6 series)
- Cards: Slate (#1e293b)
- Accent: Cyan (#64ffda)
- Text: Light slate (#e2e8f0)

**Best For:** Low-light environments, operations centers, extended monitoring sessions

---

## Theme Architecture

### Database Model

Themes are stored in the `themes` table with the following structure:

```python
{
    "id": 1,
    "name": "Form Builder",
    "slug": "form-builder",
    "description": "Clean, modern interface with blue accents",
    "colors": {
        "background": "#f9fafb",
        "text": "#111827",
        "primary_600": "#2563eb",
        # ... more colors
    },
    "is_active": true,
    "is_default": true,
    "is_system": true,
    "font_family": "Inter, system-ui, sans-serif",
    "custom_css": ""
}
```

### Fields

| Field | Type | Description |
|-------|------|-------------|
| `name` | String | Display name shown in UI |
| `slug` | String | URL-friendly identifier (unique) |
| `description` | Text | Brief description of the theme |
| `colors` | JSON | Color scheme configuration |
| `is_active` | Boolean | Whether theme can be selected |
| `is_default` | Boolean | Default theme for new users |
| `is_system` | Boolean | Protected system theme (cannot be deleted) |
| `font_family` | String | CSS font-family value |
| `custom_css` | Text | Additional CSS to inject |

### Application Flow

1. **Page Load**: `base.html` reads theme from localStorage
2. **CSS Injection**: Theme colors converted to CSS variables
3. **Style Application**: Tailwind config updated with theme colors
4. **Persistence**: Selection saved across browser sessions

---

## Using Themes

### For End Users

1. Navigate to **Settings** (admin/designer access required)
2. Scroll to the **UI Theme** section
3. Select a theme from the dropdown
4. Preview colors in the color swatch display
5. Click **Apply Theme**
6. Page refreshes with new theme active

### Theme Persistence

Themes are stored in the browser's `localStorage`:
- **Key**: `selected_theme_id` (theme ID)
- **Key**: `selected_theme` (full theme JSON)
- **Scope**: Per-browser, persists across sessions
- **Clearing**: Clear browser data or switch themes

---

## Creating New Themes

### Method 1: Django Admin

1. Access Django Admin at `/admin/`
2. Navigate to **Settings > Themes**
3. Click **Add Theme**
4. Fill in the form:
   - **Name**: Display name (e.g., "Ocean Blue")
   - **Slug**: URL-friendly identifier (e.g., "ocean-blue")
   - **Description**: Brief description
   - **Colors**: JSON color configuration (see reference below)
   - **Is Active**: Check to make available
   - **Is Default**: Check to set as default (only one)
   - **Font Family**: CSS font-family value
   - **Custom CSS**: Optional advanced styles

### Method 2: API

**Endpoint**: `POST /api/settings/themes/`

**Authentication**: Admin only

**Request Body**:
```json
{
  "name": "Ocean Blue",
  "slug": "ocean-blue",
  "description": "Calming ocean-inspired color scheme",
  "colors": {
    "background": "#e0f2fe",
    "text": "#0c4a6e",
    "primary_50": "#f0f9ff",
    "primary_100": "#e0f2fe",
    "primary_200": "#bae6fd",
    "primary_300": "#7dd3fc",
    "primary_400": "#38bdf8",
    "primary_500": "#0ea5e9",
    "primary_600": "#0284c7",
    "primary_700": "#0369a1",
    "primary_800": "#075985",
    "primary_900": "#0c4a6e",
    "sidebar_bg": "#ffffff",
    "header_bg": "#ffffff",
    "card_bg": "#ffffff",
    "border": "#bae6fd"
  },
  "is_active": true,
  "is_default": false,
  "font_family": "Inter, system-ui, sans-serif",
  "custom_css": ""
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "id": 3,
    "name": "Ocean Blue",
    "slug": "ocean-blue",
    ...
  },
  "message": "Theme created successfully."
}
```

### Method 3: Python Management Script

```python
from apps.settings.models import Theme

theme = Theme.objects.create(
    name='Sunset Orange',
    slug='sunset-orange',
    description='Warm sunset-inspired palette',
    colors={
        'background': '#fff7ed',
        'text': '#7c2d12',
        'primary_500': '#f97316',
        'primary_600': '#ea580c',
        'primary_700': '#c2410c',
        # ... more colors
    },
    is_active=True,
    is_default=False,
    font_family='Poppins, sans-serif'
)
```

---

## Editing Themes

### Via Django Admin

1. Navigate to **Settings > Themes**
2. Click on the theme name
3. Modify fields as needed
4. Click **Save**
5. Users will see changes on next page load

### Via API

**Endpoint**: `PATCH /api/settings/themes/{id}/`

**Request Body** (partial update):
```json
{
  "colors": {
    "primary_600": "#dc2626",
    "primary_700": "#b91c1c"
  }
}
```

### Editing Restrictions

- **System themes** (`is_system=true`) can be edited but not deleted
- Only one theme can have `is_default=true` at a time
- `slug` must remain unique across all themes
- Inactive themes are hidden from user selection

---

## Theme Configuration Reference

### Core Colors

```json
{
  "background": "#f9fafb",        // Main page background
  "text": "#111827",              // Primary text color
  "text_secondary": "#6b7280",    // Secondary/muted text
  
  "card_bg": "#ffffff",           // Card/panel backgrounds
  "card_border": "#e5e7eb",       // Card borders
  "card_gradient": "linear-gradient(...)", // Optional gradient
  
  "border": "#e5e7eb",            // Standard borders
  "border_dark": "#d1d5db",       // Emphasized borders
  
  "hover_bg": "#f3f4f6",          // Hover state backgrounds
  "focus_ring": "rgba(59, 130, 246, 0.5)" // Focus ring color
}
```

### Primary Color Scale

Tailwind-compatible color scale (50-900):

```json
{
  "primary_50": "#eff6ff",
  "primary_100": "#dbeafe",
  "primary_200": "#bfdbfe",
  "primary_300": "#93c5fd",
  "primary_400": "#60a5fa",
  "primary_500": "#3b82f6",
  "primary_600": "#2563eb",  // Main brand color
  "primary_700": "#1d4ed8",
  "primary_800": "#1e40af",
  "primary_900": "#1e3a8a"
}
```

### Sidebar & Navigation

```json
{
  "sidebar_bg": "#ffffff",
  "sidebar_text": "#374151",
  "sidebar_active_bg": "#eff6ff",
  "sidebar_active_text": "#1d4ed8",
  
  "header_bg": "#ffffff",
  "header_border": "#e5e7eb"
}
```

### Status Colors

```json
{
  "success": "#10b981",  // Green for success states
  "warning": "#f59e0b",  // Amber for warnings
  "error": "#ef4444",    // Red for errors
  "info": "#3b82f6"      // Blue for info messages
}
```

### Special Colors (Optional)

```json
{
  "accent": "#64ffda",              // Accent/highlight color
  "today_highlight": "#64ffda",      // Calendar today marker
  "table_header": "linear-gradient(...)", // Table header gradient
  "table_row_hover": "rgba(11, 101, 198, 0.05)" // Table hover
}
```

---

## Advanced Customization

### Custom CSS

For advanced styling beyond colors, use the `custom_css` field:

```css
/* Dark Dashboard Example */
body {
    background-color: var(--background);
}

.card-gradient {
    background: linear-gradient(135deg, #112240 0%, #1A3156 100%);
}

.table-header {
    background: linear-gradient(90deg, var(--primary-600), var(--primary-500));
}

/* Custom animations */
@keyframes fadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}

.animate-fade {
    animation: fadeIn 0.3s ease-in-out;
}
```

### Font Customization

Specify custom fonts in the `font_family` field:

```json
{
  "font_family": "Montserrat, system-ui, sans-serif"
}
```

**Note**: Ensure fonts are loaded in `base.html` via Google Fonts or self-hosted.

### CSS Variable Access

All theme colors are exposed as CSS variables with kebab-case naming:

```css
/* Access theme colors in custom CSS */
.my-element {
    color: var(--text);
    background: var(--primary-600);
    border-color: var(--border);
}
```

---

## API Reference

### List Themes

**Endpoint**: `GET /api/settings/themes/`

**Authentication**: Required

**Response**:
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "name": "Form Builder",
      "slug": "form-builder",
      "description": "Clean, modern interface...",
      "is_default": true
    }
  ]
}
```

### Get Theme Details

**Endpoint**: `GET /api/settings/themes/{id}/`

**Response** includes full color configuration and custom CSS.

### Get Default Theme

**Endpoint**: `GET /api/settings/themes/default/`

Returns the theme marked as default.

### Get Theme by Slug

**Endpoint**: `GET /api/settings/themes/slug/{slug}/`

**Example**: `/api/settings/themes/slug/dark-dashboard/`

### Create Theme

**Endpoint**: `POST /api/settings/themes/`

**Authentication**: Admin only

### Update Theme

**Endpoint**: `PATCH /api/settings/themes/{id}/`

**Authentication**: Admin only

### Delete Theme

**Endpoint**: `DELETE /api/settings/themes/{id}/`

**Authentication**: Admin only

**Note**: System themes cannot be deleted.

---

## Best Practices

### Color Naming

- Use semantic names: `primary`, `secondary`, `success`, `error`
- Follow Tailwind scale (50-900) for consistency
- Include light/dark variants for accessibility

### Color Selection

- Maintain WCAG contrast ratios (4.5:1 for text)
- Test readability in both light and dark variants
- Consider color-blind accessibility

### Performance

- Avoid complex gradients in high-frequency elements
- Minimize custom CSS for faster page loads
- Use CSS variables for dynamic theming

### Theme Organization

- Group related themes (e.g., "Dark", "Light", "High Contrast")
- Use descriptive names and detailed descriptions
- Mark production-ready themes as active only

### Testing

1. Test all theme colors against white and colored backgrounds
2. Verify sidebar, header, cards, tables, buttons, forms
3. Check modals, dropdowns, tooltips
4. Test on multiple browsers and devices
5. Verify print styles if applicable

---

## Troubleshooting

### Theme Not Appearing in Dropdown

- Check `is_active` is set to `true`
- Clear browser cache and localStorage
- Verify API endpoint `/api/settings/themes/` returns theme
- Check browser console for JavaScript errors

### Colors Not Applying

- Ensure color values are valid CSS (hex, rgb, rgba, gradients)
- Check CSS variable names match theme color keys
- Verify theme JSON is valid (no syntax errors)
- Clear localStorage and reselect theme

### Custom CSS Not Working

- Check CSS syntax is valid
- Ensure CSS selectors have sufficient specificity
- Use `!important` sparingly for overrides
- Test in browser DevTools before saving

### Theme Changes Not Visible

- Hard refresh browser (Ctrl+Shift+R / Cmd+Shift+R)
- Clear localStorage: `localStorage.clear()`
- Check Django server logs for errors
- Verify migrations are applied

---

## Migration Guide

### Upgrading from Pre-Theme Versions

1. Run migrations: `python manage.py migrate settings`
2. Default themes are automatically created
3. Users will see "Form Builder" theme by default
4. No manual configuration required

### Custom Theme Migration

If you have custom styling, convert to themes:

1. Extract color values from existing CSS
2. Create new theme via API or admin
3. Move custom styles to `custom_css` field
4. Test thoroughly before activating

---

## Future Enhancements

Potential future features:

- [ ] Theme preview before applying
- [ ] Dark mode auto-switching based on system preference
- [ ] Per-form theme overrides
- [ ] Theme marketplace/sharing
- [ ] Visual theme editor UI
- [ ] Theme export/import (JSON)
- [ ] Scheduled theme switching (day/night)
- [ ] User-created themes (non-admin)

---

## Related Documentation

- [System Overview](SYSTEM_OVERVIEW.md) - Architecture overview
- [API Documentation](api.md) - Full API reference
- [Deployment Guide](deployment.md) - Production setup

---

**Questions or Issues?** Contact the development team or open an issue in the project repository.

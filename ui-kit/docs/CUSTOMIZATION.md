# Customization Guide

Learn how to customize the UI kit to match your brand.

---

## Table of Contents

1. [Color Scheme](#color-scheme)
2. [Typography](#typography)
3. [Sidebar](#sidebar)
4. [Dark Mode](#dark-mode)
5. [Custom Themes](#custom-themes)
6. [Logo & Branding](#logo--branding)
7. [Layout](#layout)

---

## Color Scheme

### Change Primary Color

The primary color is used for buttons, links, and accents throughout the UI.

**Method 1: Using TailwindCSS Colors**

Edit `templates/base.html` (around line 41):

```javascript
const defaultColors = {
    primary: {
        // Replace with any TailwindCSS color
        // Options: red, orange, yellow, green, teal, blue, indigo, purple, pink
        50: '#f0f9ff',   // Lightest
        100: '#e0f2fe',
        200: '#bae6fd',
        300: '#7dd3fc',
        400: '#38bdf8',
        500: '#0ea5e9',  // Base color
        600: '#0284c7',  // Hover state
        700: '#0369a1',  // Active state
        800: '#075985',
        900: '#0c4a6e',  // Darkest
    }
};
```

**Method 2: Custom Brand Colors**

Generate your own color palette using a tool like:
- https://uicolors.app/create
- https://tailwindshades.com/

Then replace the values in `defaultColors`.

**Method 3: Quick Color Swap**

For a quick change, use these pre-made palettes:

```javascript
// Indigo (Professional)
const defaultColors = {
    primary: {
        50: '#eef2ff', 100: '#e0e7ff', 200: '#c7d2fe',
        300: '#a5b4fc', 400: '#818cf8', 500: '#6366f1',
        600: '#4f46e5', 700: '#4338ca', 800: '#3730a3', 900: '#312e81',
    }
};

// Green (Fresh)
const defaultColors = {
    primary: {
        50: '#f0fdf4', 100: '#dcfce7', 200: '#bbf7d0',
        300: '#86efac', 400: '#4ade80', 500: '#22c55e',
        600: '#16a34a', 700: '#15803d', 800: '#166534', 900: '#14532d',
    }
};

// Purple (Creative)
const defaultColors = {
    primary: {
        50: '#faf5ff', 100: '#f3e8ff', 200: '#e9d5ff',
        300: '#d8b4fe', 400: '#c084fc', 500: '#a855f7',
        600: '#9333ea', 700: '#7e22ce', 800: '#6b21a8', 900: '#581c87',
    }
};
```

---

## Typography

### Change Font

**Method 1: Google Fonts**

Add to `templates/base.html` in the `<head>` section:

```html
<!-- Add this after the title tag -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
```

Then update the TailwindCSS config:

```javascript
tailwind.config = {
    theme: {
        extend: {
            colors: {
                primary: primaryColors
            },
            fontFamily: {
                sans: ['Inter', 'sans-serif'],  // Add this
            }
        }
    }
};
```

**Popular Font Combinations:**

- **Modern:** Inter, Roboto, Open Sans
- **Professional:** Lato, Montserrat, Source Sans Pro
- **Elegant:** Playfair Display, Merriweather, Lora
- **Tech:** IBM Plex Sans, Fira Sans, Work Sans

**Method 2: System Fonts**

For better performance, use system fonts:

```javascript
fontFamily: {
    sans: ['-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
}
```

### Font Sizes

Customize font sizes in your templates:

```django
{# Headings #}
<h1 class="text-4xl font-bold">Page Title</h1>
<h2 class="text-3xl font-semibold">Section Title</h2>
<h3 class="text-2xl font-semibold">Subsection</h3>

{# Body Text #}
<p class="text-base">Normal text (16px)</p>
<p class="text-sm">Small text (14px)</p>
<p class="text-xs">Extra small text (12px)</p>

{# Large Text #}
<p class="text-lg">Large text (18px)</p>
<p class="text-xl">Extra large text (20px)</p>
```

---

## Sidebar

### Change Sidebar Width

Edit `templates/components/sidebar.html`:

```html
<!-- Find this line -->
:class="sidebarOpen ? 'w-64' : 'w-16'"

<!-- Change to your preferred widths -->
:class="sidebarOpen ? 'w-80' : 'w-20'"  <!-- Wider -->
:class="sidebarOpen ? 'w-56' : 'w-14'"  <!-- Narrower -->
```

Don't forget to update the main content margin:

```html
<!-- In base.html, find: -->
:class="sidebarOpen ? 'lg:pl-64' : 'lg:pl-16'"

<!-- Update to match your sidebar width -->
:class="sidebarOpen ? 'lg:pl-80' : 'lg:pl-20'"
```

### Change Sidebar Background

```html
<!-- In templates/components/sidebar.html -->
<aside class="... bg-white">  <!-- Change this -->

<!-- Options: -->
bg-white          <!-- White (default) -->
bg-gray-50        <!-- Light gray -->
bg-gray-900       <!-- Dark gray -->
bg-primary-50     <!-- Light primary color -->
bg-gradient-to-b from-primary-600 to-primary-800  <!-- Gradient -->
```

### Hide/Show Sidebar Items

Edit `templates/components/sidebar.html` and add/remove navigation items.

To add a new menu item:

```html
<a href="{% url 'your-view' %}" 
   class="flex items-center gap-3 px-3 py-2 text-sm font-medium rounded-lg transition-colors
          {% if 'your-url-pattern' in request.path %}bg-primary-50 text-primary-700{% else %}text-gray-700 hover:bg-gray-100{% endif %}">
    <svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <!-- Your icon SVG path -->
    </svg>
    <span x-show="sidebarOpen">Menu Label</span>
</a>
```

### Always Expanded Sidebar

Remove the collapse functionality:

```html
<!-- In base.html, change: -->
<aside ... :class="sidebarOpen ? 'w-64' : 'w-16'">

<!-- To: -->
<aside ... class="w-64">

<!-- And remove the toggle button at the bottom -->
```

---

## Dark Mode

### Enable Dark Theme

The UI kit includes a dark theme system. To activate it:

**Option 1: Default to Dark Mode**

Add to `templates/base.html` before the closing `</head>` tag:

```html
<script>
    // Set dark theme as default
    if (!localStorage.getItem('selected_theme')) {
        localStorage.setItem('selected_theme', JSON.stringify({
            slug: 'dark-dashboard',
            colors: {
                primary_500: '#3b82f6',
                primary_600: '#2563eb',
                primary_700: '#1d4ed8',
                // ... add other colors
            }
        }));
        location.reload();
    }
</script>
```

**Option 2: Theme Switcher**

Add a theme toggle button to your header:

```html
<button @click="toggleTheme()" class="p-2 rounded-lg hover:bg-gray-100">
    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z"/>
    </svg>
</button>
```

Add this JavaScript function:

```javascript
function toggleTheme() {
    const currentTheme = localStorage.getItem('selected_theme');
    if (currentTheme && JSON.parse(currentTheme).slug === 'dark-dashboard') {
        // Switch to light
        localStorage.removeItem('selected_theme');
    } else {
        // Switch to dark
        localStorage.setItem('selected_theme', JSON.stringify({
            slug: 'dark-dashboard',
            colors: { /* your dark colors */ }
        }));
    }
    location.reload();
}
```

### Customize Dark Theme Colors

Edit the dark theme CSS in `templates/base.html` (lines 112-191):

```javascript
cssVars += `
body {
    background-color: #0f172a;  // Change background
    color: #e2e8f0;              // Change text color
}

.bg-white {
    background-color: #1e293b !important;  // Change card background
}
// ... customize other styles
`;
```

---

## Custom Themes

### Create a New Theme

1. **Define Theme Colors:**

```javascript
const myCustomTheme = {
    slug: 'ocean-theme',
    colors: {
        primary_50: '#ecfeff',
        primary_100: '#cffafe',
        primary_200: '#a5f3fc',
        primary_300: '#67e8f9',
        primary_400: '#22d3ee',
        primary_500: '#06b6d4',
        primary_600: '#0891b2',
        primary_700: '#0e7490',
        primary_800: '#155e75',
        primary_900: '#164e63',
        background: '#f0fdfa',
        text: '#134e4a',
        // ... add more custom variables
    }
};
```

2. **Apply Theme:**

```javascript
localStorage.setItem('selected_theme', JSON.stringify(myCustomTheme));
location.reload();
```

3. **Create Theme Switcher:**

```html
<select onchange="applyTheme(this.value)">
    <option value="default">Light Theme</option>
    <option value="dark">Dark Theme</option>
    <option value="ocean">Ocean Theme</option>
</select>

<script>
function applyTheme(themeName) {
    if (themeName === 'default') {
        localStorage.removeItem('selected_theme');
    } else if (themeName === 'dark') {
        localStorage.setItem('selected_theme', JSON.stringify(darkTheme));
    } else if (themeName === 'ocean') {
        localStorage.setItem('selected_theme', JSON.stringify(oceanTheme));
    }
    location.reload();
}
</script>
```

---

## Logo & Branding

### Change Logo

**Replace the icon in the sidebar:**

Edit `templates/components/sidebar.html`:

```html
<!-- Find the logo section -->
<div class="flex items-center h-16 px-4 border-b border-gray-200">
    <a href="{% url 'dashboard' %}" class="flex items-center gap-3">
        <!-- Replace this SVG icon with your logo -->
        <img src="{% static 'images/logo.png' %}" alt="Logo" class="w-8 h-8">
        <span class="text-lg font-semibold text-gray-900" x-show="sidebarOpen">Your Brand</span>
    </a>
</div>
```

### Change App Name

Replace "Form Builder" with your app name:

1. In `templates/base.html`:
```html
<title>{% block title %}Your App Name{% endblock %}</title>
```

2. In `templates/components/sidebar.html`:
```html
<span class="text-lg font-semibold text-gray-900" x-show="sidebarOpen">Your App Name</span>
```

### Add Favicon

Replace `static/favicon.ico` with your own favicon, or use a PNG:

```html
<!-- In templates/base.html -->
<link rel="icon" type="image/png" href="{% static 'images/favicon.png' %}">
```

---

## Layout

### Change Container Width

```django
{# Narrow (800px max) #}
<div class="max-w-3xl mx-auto">
    {% block content %}{% endblock %}
</div>

{# Medium (1024px max) - Default #}
<div class="max-w-5xl mx-auto">
    {% block content %}{% endblock %}
</div>

{# Wide (1280px max) #}
<div class="max-w-7xl mx-auto">
    {% block content %}{% endblock %}
</div>

{# Full width #}
<div class="w-full">
    {% block content %}{% endblock %}
</div>
```

### Change Padding/Spacing

Edit `templates/base.html`:

```html
<!-- Find the main content section -->
<main class="p-4 sm:p-6 lg:p-8">  <!-- Change these values -->

<!-- Options: -->
p-4   <!-- 16px padding -->
p-6   <!-- 24px padding -->
p-8   <!-- 32px padding (default) -->
p-12  <!-- 48px padding (more spacious) -->
```

### Remove Sidebar

To create a simple layout without sidebar:

1. Delete or comment out the sidebar block in `base.html`
2. Remove the padding-left on main content:

```html
<!-- Change from: -->
<div class="transition-all duration-300" :class="sidebarOpen ? 'lg:pl-64' : 'lg:pl-16'">

<!-- To: -->
<div>
```

### Fixed vs Sticky Header

The header is sticky by default. To make it scroll with content:

```html
<!-- In base.html, find: -->
<header class="sticky top-0 ...">

<!-- Change to: -->
<header class="...">  <!-- Remove 'sticky top-0' -->
```

---

## Custom CSS

### Add Custom Styles

Create `static/css/custom.css`:

```css
/* Your custom styles */
.my-custom-button {
    @apply px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700;
}

.my-custom-card {
    @apply bg-white rounded-xl shadow-sm border border-gray-200 p-6;
}
```

Include it in `base.html`:

```html
<link rel="stylesheet" href="{% static 'css/custom.css' %}">
```

### Override TailwindCSS

```css
/* Force specific styles */
.force-blue {
    background-color: #3b82f6 !important;
}
```

---

## Responsive Breakpoints

Customize responsive behavior:

```django
{# Show on mobile only #}
<div class="block md:hidden">Mobile only</div>

{# Hide on mobile #}
<div class="hidden md:block">Desktop only</div>

{# Different layouts #}
<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
    <!-- 1 column mobile, 2 tablet, 4 desktop -->
</div>
```

**Breakpoints:**
- `sm:` 640px and up (Mobile landscape)
- `md:` 768px and up (Tablet)
- `lg:` 1024px and up (Desktop)
- `xl:` 1280px and up (Large desktop)
- `2xl:` 1536px and up (Extra large)

---

## Animation & Transitions

### Add Custom Animations

```html
<!-- Fade in -->
<div class="transition-opacity duration-300 opacity-0 hover:opacity-100">
    Fade on hover
</div>

<!-- Slide in -->
<div class="transform transition-transform duration-300 translate-x-0 hover:translate-x-2">
    Slide on hover
</div>

<!-- Scale -->
<div class="transform transition-transform duration-300 scale-100 hover:scale-105">
    Scale on hover
</div>
```

### Disable Animations

Add to your custom CSS:

```css
* {
    transition: none !important;
    animation: none !important;
}
```

---

## Tips & Best Practices

1. **Test on Multiple Devices:** Always test your customizations on mobile, tablet, and desktop
2. **Keep Contrast High:** Ensure text is readable on all backgrounds (WCAG AA minimum: 4.5:1)
3. **Use Consistent Spacing:** Stick to TailwindCSS spacing scale (4px, 8px, 12px, 16px, etc.)
4. **Maintain Brand Colors:** Limit your palette to 2-3 primary colors
5. **Document Changes:** Keep track of your customizations for future reference

---

**Need More Help?**

Check the `COMPONENTS.md` for component-specific customization options!

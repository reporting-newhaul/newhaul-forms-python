# UI Components Reference

Complete guide to all available UI components in the kit.

---

## Table of Contents

1. [Stat Cards](#stat-cards)
2. [Data Tables](#data-tables)
3. [Badges](#badges)
4. [Buttons](#buttons)
5. [Empty States](#empty-states)
6. [Toast Notifications](#toast-notifications)
7. [Modals](#modals)
8. [Form Elements](#form-elements)
9. [Navigation](#navigation)
10. [Loading States](#loading-states)

---

## Stat Cards

Display key metrics with icons and colors.

### Usage

```django
{% include 'components/stat-card.html' with 
    icon='users' 
    label='Total Users' 
    value=150 
    color='blue' 
%}
```

### Parameters

| Parameter | Type   | Required | Default | Description                        |
|-----------|--------|----------|---------|------------------------------------|
| `icon`    | string | Yes      | -       | Icon name (see icon list below)    |
| `label`   | string | Yes      | -       | Card label/title                   |
| `value`   | mixed  | Yes      | -       | Numeric or string value to display |
| `color`   | string | No       | `blue`  | Color theme (blue/green/yellow/red)|
| `suffix`  | string | No       | -       | Optional suffix (e.g., '%', 'K')   |

### Color Options

- `blue` - Primary actions
- `green` - Success/positive metrics
- `yellow` - Warning/pending items
- `red` - Error/critical items
- `purple` - Analytics/reports
- `indigo` - Premium features

### Icon Options

Common icons available:
- `users` - User icon
- `check` - Checkmark
- `clock` - Clock/time
- `chart` - Bar chart
- `trending-up` - Growth arrow
- `trending-down` - Decline arrow
- `document` - File/document
- `folder` - Folder

### Example Output

```
┌─────────────────────────┐
│ 👥   Total Users        │
│      150               │
└─────────────────────────┘
```

---

## Data Tables

Responsive tables with sorting, filtering, and actions.

### Basic Usage

```django
{% include 'components/data-table.html' with 
    items=users 
    show_actions=True 
%}
```

### Advanced Usage

```django
<div class="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
    <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
            <thead class="bg-gray-50">
                <tr>
                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Name</th>
                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Email</th>
                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Actions</th>
                </tr>
            </thead>
            <tbody class="bg-white divide-y divide-gray-200">
                {% for user in users %}
                <tr class="hover:bg-gray-50">
                    <td class="px-6 py-4 text-sm text-gray-900">{{ user.name }}</td>
                    <td class="px-6 py-4 text-sm text-gray-500">{{ user.email }}</td>
                    <td class="px-6 py-4">
                        {% include 'components/badge.html' with status=user.status %}
                    </td>
                    <td class="px-6 py-4">
                        <a href="{% url 'edit' user.id %}" class="text-primary-600 hover:text-primary-700">Edit</a>
                    </td>
                </tr>
                {% empty %}
                <tr>
                    <td colspan="4" class="px-6 py-12 text-center">
                        {% include 'components/empty-state.html' with message='No users found' %}
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
```

### Features

- ✅ Responsive (horizontal scroll on mobile)
- ✅ Hover effects on rows
- ✅ Empty state handling
- ✅ Action column support
- ✅ Badge integration for status

---

## Badges

Status indicators with color coding.

### Usage

```django
{% include 'components/badge.html' with status='published' %}
{% include 'components/badge.html' with status='draft' %}
{% include 'components/badge.html' with status='archived' %}
```

### Custom Badge

```django
<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
    Active
</span>
```

### Status Colors

| Status      | Background   | Text         | Use Case              |
|-------------|--------------|-------------|-----------------------|
| `published` | Green 100    | Green 800   | Active/Published      |
| `draft`     | Gray 100     | Gray 800    | Draft/Inactive        |
| `archived`  | Yellow 100   | Yellow 800  | Archived/Warning      |
| `pending`   | Blue 100     | Blue 800    | Pending/In Progress   |
| `error`     | Red 100      | Red 800     | Error/Failed          |

### Custom Colors

```django
{# Success badge #}
<span class="bg-green-100 text-green-800 px-2.5 py-0.5 rounded-full text-xs font-medium">
    Success
</span>

{# Warning badge #}
<span class="bg-yellow-100 text-yellow-800 px-2.5 py-0.5 rounded-full text-xs font-medium">
    Warning
</span>
```

---

## Buttons

Various button styles for different actions.

### Primary Button

```django
<a href="#" class="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700 transition-colors">
    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"/>
    </svg>
    Create New
</a>
```

### Secondary Button

```django
<button class="px-4 py-2 bg-white border border-gray-300 text-gray-700 text-sm font-medium rounded-lg hover:bg-gray-50 transition-colors">
    Cancel
</button>
```

### Danger Button

```django
<button class="px-4 py-2 bg-red-600 text-white text-sm font-medium rounded-lg hover:bg-red-700 transition-colors">
    Delete
</button>
```

### Button Sizes

```django
{# Small #}
<button class="px-3 py-1.5 text-xs rounded-md">Small</button>

{# Medium (Default) #}
<button class="px-4 py-2 text-sm rounded-lg">Medium</button>

{# Large #}
<button class="px-6 py-3 text-base rounded-lg">Large</button>
```

### Icon-Only Button

```django
<button class="p-2 text-gray-500 hover:text-gray-700 rounded-lg hover:bg-gray-100">
    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
    </svg>
</button>
```

---

## Empty States

User-friendly messages when there's no data.

### Usage

```django
{% include 'components/empty-state.html' with 
    icon='document' 
    message='No forms yet' 
    submessage='Get started by creating your first form'
    action_url='/create/'
    action_text='Create Form'
%}
```

### Parameters

| Parameter     | Type   | Required | Description                    |
|---------------|--------|----------|--------------------------------|
| `icon`        | string | No       | Icon name                      |
| `message`     | string | Yes      | Main message                   |
| `submessage`  | string | No       | Additional context             |
| `action_url`  | string | No       | CTA button URL                 |
| `action_text` | string | No       | CTA button text                |

### Simple Empty State

```django
<div class="text-center py-12">
    <svg class="w-12 h-12 mx-auto text-gray-300 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
    </svg>
    <p class="text-gray-500">No items found</p>
</div>
```

---

## Toast Notifications

Temporary notification messages.

### JavaScript API

```javascript
// Success
showToast('Operation completed successfully!', 'success');

// Error
showToast('Failed to save changes', 'error');

// Warning
showToast('Please review your input', 'warning');

// Info
showToast('Processing your request...', 'info');
```

### Parameters

| Parameter | Type   | Default | Description                          |
|-----------|--------|---------|--------------------------------------|
| `message` | string | -       | Notification message                 |
| `type`    | string | `info`  | Type: success/error/warning/info     |

### Duration

Toasts automatically dismiss after 5 seconds. Users can also click the × to dismiss.

### Position

Default: Bottom-right corner (fixed position)

To change position, modify CSS in `templates/base.html`:

```html
<div id="toast-container" class="fixed bottom-4 right-4 z-50 space-y-2"></div>
<!-- Change to: top-4 right-4 for top-right -->
<!-- Change to: bottom-4 left-4 for bottom-left -->
```

---

## Modals

Alpine.js-powered modal dialogs.

### Basic Modal

```django
<div x-data="{ open: false }">
    <!-- Trigger Button -->
    <button @click="open = true" class="px-4 py-2 bg-primary-600 text-white rounded-lg">
        Open Modal
    </button>
    
    <!-- Modal Overlay -->
    <div x-show="open" 
         x-cloak
         @click="open = false"
         class="fixed inset-0 z-50 flex items-center justify-center bg-gray-900 bg-opacity-50">
        
        <!-- Modal Content -->
        <div @click.stop class="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 p-6">
            <!-- Modal Header -->
            <div class="flex items-center justify-between mb-4">
                <h3 class="text-lg font-semibold text-gray-900">Modal Title</h3>
                <button @click="open = false" class="text-gray-400 hover:text-gray-600">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                    </svg>
                </button>
            </div>
            
            <!-- Modal Body -->
            <div class="mb-6">
                <p class="text-gray-600">Modal content goes here...</p>
            </div>
            
            <!-- Modal Footer -->
            <div class="flex justify-end gap-3">
                <button @click="open = false" class="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50">
                    Cancel
                </button>
                <button @click="open = false" class="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700">
                    Confirm
                </button>
            </div>
        </div>
    </div>
</div>
```

### Confirmation Modal

```django
<div x-data="{ confirmDelete: false }">
    <button @click="confirmDelete = true" class="text-red-600 hover:text-red-700">
        Delete
    </button>
    
    <div x-show="confirmDelete" x-cloak class="fixed inset-0 z-50 flex items-center justify-center bg-gray-900 bg-opacity-50">
        <div @click.stop class="bg-white rounded-xl shadow-xl max-w-sm w-full mx-4 p-6">
            <h3 class="text-lg font-semibold text-gray-900 mb-2">Confirm Delete</h3>
            <p class="text-gray-600 mb-6">Are you sure you want to delete this item? This action cannot be undone.</p>
            <div class="flex justify-end gap-3">
                <button @click="confirmDelete = false" class="px-4 py-2 border border-gray-300 rounded-lg">Cancel</button>
                <button @click="deleteItem(); confirmDelete = false" class="px-4 py-2 bg-red-600 text-white rounded-lg">Delete</button>
            </div>
        </div>
    </div>
</div>
```

---

## Form Elements

Styled form inputs with TailwindCSS.

### Text Input

```django
<div class="mb-4">
    <label for="name" class="block text-sm font-medium text-gray-700 mb-2">Name</label>
    <input type="text" 
           id="name" 
           name="name" 
           class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
           placeholder="Enter your name">
</div>
```

### Textarea

```django
<div class="mb-4">
    <label for="description" class="block text-sm font-medium text-gray-700 mb-2">Description</label>
    <textarea id="description" 
              name="description" 
              rows="4"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
              placeholder="Enter description"></textarea>
</div>
```

### Select Dropdown

```django
<div class="mb-4">
    <label for="status" class="block text-sm font-medium text-gray-700 mb-2">Status</label>
    <select id="status" 
            name="status"
            class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500">
        <option value="">Select status</option>
        <option value="draft">Draft</option>
        <option value="published">Published</option>
        <option value="archived">Archived</option>
    </select>
</div>
```

### Checkbox

```django
<div class="flex items-center mb-4">
    <input type="checkbox" 
           id="agree" 
           name="agree"
           class="w-4 h-4 text-primary-600 border-gray-300 rounded focus:ring-primary-500">
    <label for="agree" class="ml-2 text-sm text-gray-700">I agree to the terms and conditions</label>
</div>
```

### Radio Buttons

```django
<div class="mb-4">
    <label class="block text-sm font-medium text-gray-700 mb-2">Select option</label>
    <div class="space-y-2">
        <div class="flex items-center">
            <input type="radio" id="option1" name="option" value="1" class="w-4 h-4 text-primary-600 border-gray-300 focus:ring-primary-500">
            <label for="option1" class="ml-2 text-sm text-gray-700">Option 1</label>
        </div>
        <div class="flex items-center">
            <input type="radio" id="option2" name="option" value="2" class="w-4 h-4 text-primary-600 border-gray-300 focus:ring-primary-500">
            <label for="option2" class="ml-2 text-sm text-gray-700">Option 2</label>
        </div>
    </div>
</div>
```

---

## Navigation

### Sidebar Navigation Item

```django
<a href="{% url 'dashboard' %}" 
   class="flex items-center gap-3 px-3 py-2 text-sm font-medium rounded-lg transition-colors
          {% if request.resolver_match.url_name == 'dashboard' %}bg-primary-50 text-primary-700{% else %}text-gray-700 hover:bg-gray-100{% endif %}">
    <svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"/>
    </svg>
    <span x-show="sidebarOpen">Dashboard</span>
</a>
```

### Breadcrumbs

```django
<nav class="flex mb-6" aria-label="Breadcrumb">
    <ol class="inline-flex items-center space-x-1 md:space-x-3">
        <li class="inline-flex items-center">
            <a href="{% url 'dashboard' %}" class="text-gray-700 hover:text-primary-600">
                Dashboard
            </a>
        </li>
        <li>
            <div class="flex items-center">
                <svg class="w-4 h-4 text-gray-400 mx-2" fill="currentColor" viewBox="0 0 20 20">
                    <path fill-rule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clip-rule="evenodd"/>
                </svg>
                <a href="{% url 'forms' %}" class="text-gray-700 hover:text-primary-600">Forms</a>
            </div>
        </li>
        <li aria-current="page">
            <div class="flex items-center">
                <svg class="w-4 h-4 text-gray-400 mx-2" fill="currentColor" viewBox="0 0 20 20">
                    <path fill-rule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clip-rule="evenodd"/>
                </svg>
                <span class="text-gray-500">Edit</span>
            </div>
        </li>
    </ol>
</nav>
```

---

## Loading States

### Spinner

```django
<div class="flex justify-center py-12">
    <svg class="animate-spin h-8 w-8 text-primary-600" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
    </svg>
</div>
```

### Skeleton Loader

```django
<div class="animate-pulse">
    <div class="h-4 bg-gray-200 rounded w-3/4 mb-4"></div>
    <div class="h-4 bg-gray-200 rounded w-1/2 mb-4"></div>
    <div class="h-4 bg-gray-200 rounded w-5/6"></div>
</div>
```

### Loading Button

```django
<button disabled class="px-4 py-2 bg-primary-600 text-white rounded-lg opacity-50 cursor-not-allowed inline-flex items-center gap-2">
    <svg class="animate-spin h-4 w-4" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
    </svg>
    Loading...
</button>
```

---

## Alpine.js Examples

### Toggle

```django
<div x-data="{ open: false }">
    <button @click="open = !open">Toggle</button>
    <div x-show="open" x-cloak>Content to toggle</div>
</div>
```

### Dropdown

```django
<div x-data="{ open: false }" @click.away="open = false">
    <button @click="open = !open">Open Menu</button>
    <div x-show="open" x-cloak class="absolute mt-2 bg-white shadow-lg rounded-lg">
        <a href="#" class="block px-4 py-2 hover:bg-gray-100">Item 1</a>
        <a href="#" class="block px-4 py-2 hover:bg-gray-100">Item 2</a>
    </div>
</div>
```

---

**More components coming soon!**

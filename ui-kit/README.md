# Form Builder UI Kit
## Modern Django + TailwindCSS UI Components

**Version:** 1.0.0  
**Last Updated:** January 2026  
**Tech Stack:** Django 5.x, TailwindCSS 3.x, Alpine.js 3.x

---

## 📦 What's Included

This UI kit contains all the visual components, styling, and JavaScript from the Form Builder application, packaged for easy reuse in any Django project with the same tech stack.

### Package Contents:
```
ui-kit/
├── templates/
│   ├── base.html                    # Main base template
│   ├── components/                  # Reusable UI components
│   │   ├── sidebar.html
│   │   ├── header.html
│   │   ├── stat-card.html
│   │   ├── data-table.html
│   │   ├── badge.html
│   │   └── empty-state.html
│   └── examples/
│       ├── dashboard-example.html   # Complete dashboard example
│       └── form-page-example.html   # Form page example
├── static/
│   ├── css/
│   │   └── custom.css              # Custom styles
│   ├── js/
│   │   └── app.js                  # Core JavaScript functions
│   └── favicon.ico
├── docs/
│   ├── INSTALLATION.md             # Setup instructions
│   ├── COMPONENTS.md               # Component documentation
│   └── CUSTOMIZATION.md            # Theme customization guide
└── README.md                        # This file
```

---

## 🚀 Quick Start (5 Minutes)

### Step 1: Copy Files to Your Django Project

```bash
# Copy templates
cp -r ui-kit/templates/* your-project/templates/

# Copy static files
cp -r ui-kit/static/* your-project/static/

# Or copy the entire ui-kit folder to your project
cp -r ui-kit/ your-project/
```

### Step 2: Configure Django Settings

In your `settings.py`, ensure these settings are configured:

```python
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],  # Add this
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
```

### Step 3: Create Your First Page

Create a view in `views.py`:

```python
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def dashboard(request):
    context = {
        'stats': {
            'total_items': 150,
            'active_items': 45,
            'pending_items': 12,
        }
    }
    return render(request, 'examples/dashboard-example.html', context)
```

### Step 4: View Your Page

Run your Django dev server:
```bash
python manage.py runserver
```

Visit: `http://localhost:8000/dashboard/`

**That's it!** You now have a modern UI running in your project.

---

## 📚 Core Features

### 1. **Responsive Sidebar Navigation**
- Collapsible sidebar (desktop)
- Mobile hamburger menu
- Active state highlighting
- Icon-based navigation
- Role-based menu items

### 2. **Dynamic Theme System**
- Light/Dark theme support
- Custom color palettes
- Theme persistence (localStorage)
- Real-time theme switching
- CSS variable-based styling

### 3. **UI Components**
- **Stat Cards:** Display metrics with icons
- **Data Tables:** Responsive tables with sorting
- **Badges:** Status indicators with color coding
- **Buttons:** Primary, secondary, danger variants
- **Toast Notifications:** Success, error, warning, info
- **Empty States:** User-friendly "no data" messages
- **Form Elements:** Styled inputs, selects, textareas
- **Modals:** Alpine.js powered dialogs

### 4. **JavaScript Utilities**
- JWT authentication helpers
- API fetch wrapper with auto-retry
- Toast notification system
- CSRF token handling
- Session management

### 5. **Mobile Responsive**
- Breakpoints: sm (640px), md (768px), lg (1024px), xl (1280px)
- Touch-friendly navigation
- Optimized for tablets and phones

---

## 🎨 Color Scheme

### Default Palette (Blue Theme)

| Color        | Hex       | Usage                    |
|--------------|-----------|--------------------------|
| Primary 500  | `#3b82f6` | Buttons, links, accents |
| Primary 600  | `#2563eb` | Button hover            |
| Primary 700  | `#1d4ed8` | Active states           |
| Gray 50      | `#f9fafb` | Background              |
| Gray 900     | `#111827` | Text                    |

### Status Colors

| Status  | Color        | Usage                |
|---------|--------------|----------------------|
| Success | Green 500    | Success messages     |
| Warning | Yellow 500   | Warning messages     |
| Error   | Red 500      | Error messages       |
| Info    | Blue 500     | Info messages        |

---

## 🔧 Dependencies

### Required (CDN - Already Included)
- **TailwindCSS 3.x** - Utility-first CSS framework
- **Alpine.js 3.x** - Lightweight JavaScript framework
- **Heroicons** - SVG icons (inline in templates)

### Optional
- **SortableJS** - For drag-and-drop functionality (included if needed)

### Django Requirements
```
Django>=5.0,<6.0
djangorestframework>=3.14,<4.0  # If using API endpoints
```

---

## 📖 Usage Examples

### Example 1: Simple Dashboard

```django
{% extends 'base.html' %}

{% block title %}My Dashboard{% endblock %}
{% block page_title %}Dashboard{% endblock %}

{% block content %}
<div class="grid grid-cols-1 md:grid-cols-3 gap-6">
    <!-- Use stat-card component -->
    {% include 'components/stat-card.html' with icon='users' label='Total Users' value=stats.users color='blue' %}
    {% include 'components/stat-card.html' with icon='check' label='Active' value=stats.active color='green' %}
    {% include 'components/stat-card.html' with icon='clock' label='Pending' value=stats.pending color='yellow' %}
</div>
{% endblock %}
```

### Example 2: Data Table

```django
{% include 'components/data-table.html' with items=users columns='Name,Email,Status,Actions' %}
```

### Example 3: Toast Notification (JavaScript)

```javascript
// Success notification
showToast('User created successfully!', 'success');

// Error notification
showToast('Failed to delete item', 'error');
```

---

## 🛠️ Customization

### Change Primary Color

Edit `templates/base.html` (lines 41-53):

```javascript
const defaultColors = {
    primary: {
        50: '#fef2f2',   // Change these
        100: '#fee2e2',
        // ... more shades
        900: '#7f1d1d',
    }
};
```

Or use TailwindCSS color names:
- Blue (default)
- Indigo
- Purple
- Pink
- Red
- Orange
- Yellow
- Green
- Teal
- Cyan

### Customize Sidebar

Edit `templates/components/sidebar.html`:
- Add/remove menu items
- Change icons (use Heroicons)
- Modify section dividers
- Adjust width (default: 256px expanded, 64px collapsed)

### Customize Theme

Create a settings page that saves theme preferences:

```javascript
// Save theme
localStorage.setItem('selected_theme', JSON.stringify({
    slug: 'dark-dashboard',
    colors: { /* custom colors */ }
}));

// Reload page to apply
location.reload();
```

---

## 🔐 Authentication Setup

The UI kit includes JWT authentication helpers. Configure your Django JWT settings:

```python
# settings.py
from datetime import timedelta

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
}
```

Login view example:

```python
from rest_framework_simplejwt.views import TokenObtainPairView

urlpatterns = [
    path('api/auth/login/', TokenObtainPairView.as_view(), name='login'),
]
```

---

## 📱 Mobile Responsiveness

The UI automatically adapts to different screen sizes:

- **Desktop (lg: 1024px+):** Full sidebar, expanded layout
- **Tablet (md: 768px):** Collapsible sidebar, medium spacing
- **Mobile (sm: 640px):** Hamburger menu, compact layout

Test on different devices using browser DevTools.

---

## 🐛 Troubleshooting

### Issue: Styles not loading
**Solution:** Run `python manage.py collectstatic` and ensure `STATIC_URL` is configured.

### Issue: Alpine.js not working
**Solution:** Check browser console for errors. Ensure Alpine.js CDN is loaded before your scripts.

### Issue: Sidebar won't collapse
**Solution:** Verify Alpine.js is loaded and `x-data` is present on the body tag.

### Issue: API calls return 401
**Solution:** Check that JWT tokens are stored in sessionStorage. Open DevTools > Application > Session Storage.

### Issue: Toast notifications not appearing
**Solution:** Ensure `#toast-container` div exists in your base template.

---

## 📄 License

This UI kit is extracted from the Form Builder project and is provided as-is for use in your projects.

---

## 🤝 Support

For questions or issues:
1. Check the `docs/` folder for detailed documentation
2. Review the example templates in `templates/examples/`
3. Inspect the original Form Builder source code

---

## 🎯 Next Steps

1. ✅ Read `docs/INSTALLATION.md` for detailed setup
2. ✅ Review `docs/COMPONENTS.md` for component documentation
3. ✅ Check `docs/CUSTOMIZATION.md` for theming guide
4. ✅ Explore example templates in `templates/examples/`
5. ✅ Customize colors and branding to match your project

---

**Happy Building! 🚀**

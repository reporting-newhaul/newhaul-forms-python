# Quick Start Guide
## Get Your UI Running in 5 Minutes!

### Step 1: Copy Files (1 minute)

```bash
# Navigate to your Django project
cd /path/to/your-django-project/

# Copy templates
cp -r ui-kit/templates/* yourproject/templates/

# Copy static files
cp -r ui-kit/static/* yourproject/static/
```

**Windows PowerShell:**
```powershell
# Navigate to your Django project
cd C:\path\to\your-django-project

# Copy templates
Copy-Item -Recurse ui-kit\templates\* yourproject\templates\

# Copy static files
Copy-Item -Recurse ui-kit\static\* yourproject\static\
```

### Step 2: Update Django Settings (2 minutes)

Edit `settings.py`:

```python
# Add templates directory
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],  # Add this line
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

# Add static files configuration
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
```

### Step 3: Create a View (1 minute)

In your `views.py`:

```python
from django.shortcuts import render

def dashboard(request):
    return render(request, 'examples/dashboard-example.html')
```

In your `urls.py`:

```python
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
]
```

### Step 4: Run & Test (1 minute)

```bash
python manage.py runserver
```

Visit: `http://localhost:8000/`

**That's it!** 🎉 You now have a modern UI running.

---

## What's Next?

1. **Customize Colors:** Edit primary colors in `templates/base.html` (line 41)
2. **Add Navigation:** Edit sidebar in `templates/components/sidebar.html`
3. **Create Pages:** Use `templates/examples/` as templates
4. **Read Docs:** Check `docs/` folder for detailed documentation

---

## Common Issues

**Styles not loading?**
- Make sure `STATICFILES_DIRS` is configured in settings.py
- Run `python manage.py collectstatic` for production

**Template not found?**
- Check that `DIRS` includes your templates folder
- Verify file paths are correct

**Alpine.js not working?**
- Check browser console for CDN loading errors
- Ensure internet connection for CDN resources

---

## Need Help?

- 📖 Read `README.md` for full documentation
- 🔧 Check `docs/INSTALLATION.md` for detailed setup
- 🎨 See `docs/CUSTOMIZATION.md` for theming
- 📦 Review `docs/COMPONENTS.md` for component usage

**Happy building! 🚀**

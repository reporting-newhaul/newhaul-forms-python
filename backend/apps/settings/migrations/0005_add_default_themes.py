# Generated manually on 2026-01-11
# Adds default "Form Builder" theme and "Dark Dashboard" theme

from django.db import migrations


def create_default_themes(apps, schema_editor):
    """Create the two default themes"""
    Theme = apps.get_model('settings', 'Theme')
    
    # Theme 1: Default (current Form Builder look)
    Theme.objects.create(
        name='Form Builder',
        slug='form-builder',
        description='Clean, modern interface with blue accents (default theme)',
        colors={
            # Main colors
            'background': '#f9fafb',  # gray-50
            'text': '#111827',  # gray-900
            'text_secondary': '#6b7280',  # gray-500
            
            # Primary brand colors
            'primary_50': '#eff6ff',
            'primary_100': '#dbeafe',
            'primary_200': '#bfdbfe',
            'primary_300': '#93c5fd',
            'primary_400': '#60a5fa',
            'primary_500': '#3b82f6',
            'primary_600': '#2563eb',
            'primary_700': '#1d4ed8',
            'primary_800': '#1e40af',
            'primary_900': '#1e3a8a',
            
            # UI elements
            'sidebar_bg': '#ffffff',
            'sidebar_text': '#374151',  # gray-700
            'sidebar_active_bg': '#eff6ff',  # primary-50
            'sidebar_active_text': '#1d4ed8',  # primary-700
            'header_bg': '#ffffff',
            'header_border': '#e5e7eb',  # gray-200
            'card_bg': '#ffffff',
            'card_border': '#e5e7eb',  # gray-200
            
            # Status colors
            'success': '#10b981',  # green-500
            'warning': '#f59e0b',  # amber-500
            'error': '#ef4444',  # red-500
            'info': '#3b82f6',  # blue-500
            
            # Borders and dividers
            'border': '#e5e7eb',  # gray-200
            'border_dark': '#d1d5db',  # gray-300
            
            # Hover and focus states
            'hover_bg': '#f3f4f6',  # gray-100
            'focus_ring': 'rgba(59, 130, 246, 0.5)',  # primary-500 with opacity
        },
        is_active=True,
        is_default=True,
        is_system=True,
        font_family='Inter, system-ui, sans-serif',
    )
    
    # Theme 2: Dark Dashboard (based on dashboard-road-scheduling.php)
    Theme.objects.create(
        name='Dark Dashboard',
        slug='dark-dashboard',
        description='Dark theme with blue gradients, inspired by operations dashboard',
        colors={
            # Main colors
            'background': '#0f172a',  # slate-900
            'text': '#e2e8f0',  # slate-200
            'text_secondary': '#94a3b8',  # slate-400
            
            # Primary brand colors (blue theme)
            'primary_50': '#eff6ff',
            'primary_100': '#dbeafe',
            'primary_200': '#bfdbfe',
            'primary_300': '#93c5fd',
            'primary_400': '#60a5fa',
            'primary_500': '#3b82f6',
            'primary_600': '#2563eb',
            'primary_700': '#1d4ed8',
            'primary_800': '#1e40af',
            'primary_900': '#1e3a8a',
            
            # UI elements
            'sidebar_bg': '#1e293b',  # slate-800
            'sidebar_text': '#e2e8f0',  # slate-200
            'sidebar_active_bg': 'linear-gradient(135deg, #112240 0%, #1A3156 100%)',
            'sidebar_active_text': '#10b981',  # green-500 accent
            'header_bg': '#1e293b',  # slate-800
            'header_border': '#334155',  # slate-700
            'card_bg': '#1e293b',  # slate-800
            'card_border': '#334155',  # slate-700
            'card_gradient': 'linear-gradient(135deg, #112240 0%, #1A3156 100%)',
            
            # Status colors
            'success': '#10b981',  # green-500
            'warning': '#fbbf24',  # amber-400
            'error': '#ef4444',  # red-500
            'info': '#3b82f6',  # blue-500
            'accent': '#64ffda',  # cyan/turquoise highlight
            
            # Borders and dividers
            'border': '#334155',  # slate-700
            'border_dark': '#475569',  # slate-600
            
            # Hover and focus states
            'hover_bg': 'rgba(11, 101, 198, 0.1)',  # blue with opacity
            'focus_ring': 'rgba(100, 255, 218, 0.3)',  # accent color with opacity
            
            # Table/list row colors
            'table_header': 'linear-gradient(90deg, #2563eb, #3b82f6)',
            'table_row_hover': 'rgba(11, 101, 198, 0.05)',
            'today_highlight': '#64ffda',  # cyan/turquoise for current day
            'today_highlight_bg': 'rgba(100, 255, 218, 0.1)',
        },
        is_active=True,
        is_default=False,
        is_system=True,
        font_family='Inter, system-ui, sans-serif',
        custom_css="""
        /* Dark Dashboard Additional Styles */
        .card-gradient {
            background: linear-gradient(135deg, #112240 0%, #1A3156 100%);
        }
        
        .table-header {
            background: linear-gradient(90deg, var(--primary-600), var(--primary-500));
        }
        
        .today-highlight {
            border: 2px solid var(--today-highlight) !important;
            background-color: var(--today-highlight-bg) !important;
            box-shadow: 0 0 10px rgba(100, 255, 218, 0.3);
        }
        """
    )


def reverse_themes(apps, schema_editor):
    """Remove default themes"""
    Theme = apps.get_model('settings', 'Theme')
    Theme.objects.filter(slug__in=['form-builder', 'dark-dashboard']).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('settings', '0004_add_theme_model'),
    ]

    operations = [
        migrations.RunPython(create_default_themes, reverse_themes),
    ]

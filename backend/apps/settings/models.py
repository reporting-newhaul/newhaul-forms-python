# =============================================================================
# Settings Models
# Updated: 2026-02-10
# Changes: Added EmailTemplate model for customizable email notification wrappers
# =============================================================================
from django.db import models
from django.conf import settings as django_settings
from apps.core.models import BaseModel


class SystemSettings(models.Model):
    """
    Global system settings (singleton model).
    
    Only one instance should exist (pk=1).
    """
    # Registration settings
    allow_public_registration = models.BooleanField(
        default=False,
        help_text='Allow users to create accounts via the registration page'
    )
    require_email_verification = models.BooleanField(
        default=False,
        help_text='Require email verification for new registrations'
    )
    
    # Site settings
    site_name = models.CharField(
        max_length=255,
        default='Form Builder',
        help_text='Name of the application'
    )
    site_description = models.TextField(
        blank=True,
        default='Build and manage forms',
        help_text='Description of the application'
    )
    
    # File upload settings
    max_file_upload_size = models.IntegerField(
        default=10,
        help_text='Maximum file upload size in MB'
    )
    allowed_file_types = models.CharField(
        max_length=500,
        default='jpg,jpeg,png,gif,webp,pdf,mp4,webm,mov',
        help_text='Comma-separated list of allowed file extensions'
    )
    
    # Session settings
    session_timeout = models.IntegerField(
        default=1440,
        help_text='Session timeout in minutes (default: 24 hours)'
    )
    
    # Email notification defaults
    default_from_name = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Default sender name for notification emails'
    )
    default_from_email = models.EmailField(
        max_length=255,
        blank=True,
        default='',
        help_text='Default sender email for notifications (falls back to system EMAIL_HOST_USER)'
    )
    
    # Metadata
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'system_settings'
        verbose_name = 'System Settings'
        verbose_name_plural = 'System Settings'

    def __str__(self):
        return f'System Settings ({self.site_name})'
    
    @classmethod
    def get_settings(cls):
        """
        Get the singleton SystemSettings instance.
        
        Creates default instance if it doesn't exist.
        
        @return: SystemSettings instance.
        """
        settings, created = cls.objects.get_or_create(pk=1)
        return settings
    
    @classmethod
    def is_public_registration_enabled(cls):
        """
        Check if public registration is enabled.
        
        @return: Boolean indicating if registration is enabled.
        """
        settings = cls.get_settings()
        return settings.allow_public_registration


class DefaultBackgroundImage(BaseModel):
    """Default background images available to all form designers"""
    name = models.CharField(max_length=255, help_text='Display name for this background image')
    image = models.ImageField(upload_to='backgrounds/defaults/', help_text='Background image file')
    is_active = models.BooleanField(default=True, help_text='Whether this image is available for use')
    sort_order = models.IntegerField(default=0, help_text='Display order (lower numbers appear first)')
    uploaded_by = models.ForeignKey(
        django_settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_backgrounds',
        help_text='Admin who uploaded this image'
    )

    class Meta:
        db_table = 'default_background_images'
        ordering = ['sort_order', 'name']
        verbose_name = 'Default Background Image'
        verbose_name_plural = 'Default Background Images'
        indexes = [
            models.Index(fields=['is_active', 'sort_order']),
        ]

    def __str__(self):
        return self.name
    
    @property
    def preview_url(self):
        """Get the URL for the background image"""
        if self.image:
            return self.image.url
        return None


class Theme(BaseModel):
    """
    UI Theme configurations with extensible JSON color schemes.
    
    Color scheme structure:
    {
        "background": "#0F172A",
        "text": "#E2E8F0",
        "primary": "#2563eb",
        "primary_light": "#3b82f6",
        "secondary": "#94a3b8",
        "accent": "#10b981",
        "danger": "#ef4444",
        "card_bg": "#1e293b",
        "border": "#334155",
        "sidebar_bg": "#ffffff",
        "header_bg": "#ffffff",
        ... extensible for future colors
    }
    """
    name = models.CharField(max_length=100, unique=True, help_text="Theme display name")
    slug = models.SlugField(max_length=100, unique=True, help_text="URL-friendly theme identifier")
    description = models.TextField(blank=True, help_text="Brief description of the theme")
    
    # Theme color scheme stored as JSON
    colors = models.JSONField(
        default=dict,
        help_text="Color scheme as JSON object with color names and hex values"
    )
    
    # Theme metadata
    is_active = models.BooleanField(default=True, help_text="Whether theme can be selected")
    is_default = models.BooleanField(default=False, help_text="Default theme for new users")
    is_system = models.BooleanField(default=False, help_text="System theme (cannot be deleted)")
    
    # Display settings
    font_family = models.CharField(
        max_length=255,
        default="Inter",
        help_text="Primary font family for the theme"
    )
    
    # Custom CSS overrides (optional)
    custom_css = models.TextField(
        blank=True,
        help_text="Additional custom CSS to inject (advanced users)"
    )
    
    class Meta:
        db_table = 'themes'
        verbose_name = 'Theme'
        verbose_name_plural = 'Themes'
        ordering = ['-is_default', 'name']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        """Ensure only one default theme exists"""
        if self.is_default:
            Theme.objects.filter(is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)


class EmailTemplate(BaseModel):
    """
    Reusable HTML email template wrappers for notification emails.
    
    Templates contain a {email_content} merge tag that gets replaced with
    the notification message body at send time. Templates can be assigned
    to specific forms; forms without assigned templates only see the default.
    """
    name = models.CharField(
        max_length=255,
        help_text='Display name for this email template'
    )
    subject_prefix = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Optional prefix prepended to the email subject line'
    )
    html_content = models.TextField(
        help_text='Full HTML template. Use {email_content} where the notification body should be inserted.'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this template is available for use'
    )
    is_default = models.BooleanField(
        default=False,
        help_text='If true, this is the system-wide default template used when no other template is selected'
    )
    forms = models.ManyToManyField(
        'forms.Form',
        blank=True,
        related_name='email_templates',
        help_text='Forms that can use this template. Leave empty to make available to all forms.'
    )
    created_by = models.ForeignKey(
        django_settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_email_templates',
        help_text='Admin who created this template'
    )

    class Meta:
        db_table = 'email_templates'
        ordering = ['-is_default', 'name']
        verbose_name = 'Email Template'
        verbose_name_plural = 'Email Templates'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        """
        Ensure only one default email template exists.
        
        @return: None
        """
        if self.is_default:
            EmailTemplate.objects.filter(is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)

    def render(self, content):
        """
        Render the template by replacing {email_content} with the provided content.
        
        @param content: The email body HTML to inject into the template.
        @return: The fully rendered HTML string.
        """
        return self.html_content.replace('{email_content}', content)

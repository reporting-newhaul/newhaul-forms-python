# =============================================================================
# Form Builder - Default Background Images Model
# Created: 2026-01-08
# Description: Model for storing admin-uploaded default background images
# =============================================================================
"""
Default background images model for form themes.

Allows admins to upload a library of background images that can be
used by form designers in their theme customization.
"""

from django.db import models
from django.conf import settings
from apps.core.models import TimeStampedModel


class DefaultBackgroundImage(TimeStampedModel):
    """
    Default background image that can be used in form themes.
    
    Admins can upload background images that will be available to all
    form designers as quick-select options in the theme editor.
    
    Attributes:
        name: Display name for the image
        image: Uploaded image file
        preview_url: URL to the image
        uploaded_by: Admin user who uploaded the image
        is_active: Whether this image is available for selection
        sort_order: Display order in the gallery
    """
    
    name = models.CharField(
        max_length=255,
        help_text='Display name for this background image'
    )
    image = models.ImageField(
        upload_to='backgrounds/defaults/',
        help_text='Background image file'
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_backgrounds',
        help_text='Admin who uploaded this image'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this image is available for use'
    )
    sort_order = models.IntegerField(
        default=0,
        help_text='Display order (lower numbers appear first)'
    )
    
    class Meta:
        db_table = 'default_background_images'
        verbose_name = 'Default Background Image'
        verbose_name_plural = 'Default Background Images'
        ordering = ['sort_order', 'name']
        indexes = [
            models.Index(fields=['is_active', 'sort_order']),
        ]
    
    def __str__(self):
        """Return string representation."""
        return self.name
    
    @property
    def preview_url(self):
        """
        Get the URL for the image.
        
        @return: Full URL to the image file.
        """
        if self.image:
            return self.image.url
        return None


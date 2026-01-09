# =============================================================================
# Form Builder - Authentication Models
# Created: 2025-12-24
# Changes: Added PasswordResetToken model for forgot password functionality
# Description: Models for authentication-related data
# =============================================================================
"""
Authentication models.

Provides models for:
- Password reset tokens (forgot password flow)
"""

import secrets
from datetime import timedelta

from django.db import models
from django.utils import timezone
from django.conf import settings


class PasswordResetToken(models.Model):
    """
    Token for password reset (forgot password) functionality.
    
    Tokens expire after 24 hours and can only be used once.
    
    Attributes:
        user: The user this token belongs to.
        token: Unique token string (64 characters).
        created_at: When the token was created.
        expires_at: When the token expires (24 hours after creation).
        used_at: When the token was used (null if not used).
    """
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='password_reset_tokens',
        help_text='User this token belongs to'
    )
    token = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text='Unique reset token'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text='When the token was created'
    )
    expires_at = models.DateTimeField(
        help_text='When the token expires'
    )
    used_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When the token was used (null if unused)'
    )
    
    class Meta:
        db_table = 'password_reset_tokens'
        verbose_name = 'Password Reset Token'
        verbose_name_plural = 'Password Reset Tokens'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['token'], name='auth_token_idx'),
            models.Index(fields=['user', 'created_at'], name='auth_user_created_idx'),
        ]
    
    def __str__(self):
        """Return string representation."""
        status = 'used' if self.used_at else ('expired' if self.is_expired else 'valid')
        return f"Reset token for {self.user.email} ({status})"
    
    def save(self, *args, **kwargs):
        """
        Set expiration time on creation.
        
        @param args: Positional arguments.
        @param kwargs: Keyword arguments.
        """
        if not self.pk:
            # New token - set expiration to 24 hours from now
            if not self.expires_at:
                self.expires_at = timezone.now() + timedelta(hours=24)
            # Generate token if not provided
            if not self.token:
                self.token = self.generate_token()
        super().save(*args, **kwargs)
    
    @staticmethod
    def generate_token():
        """
        Generate a secure random token.
        
        @return: 64-character hex token string.
        """
        return secrets.token_hex(32)
    
    @property
    def is_expired(self):
        """
        Check if the token has expired.
        
        @return: True if token has expired.
        """
        return timezone.now() > self.expires_at
    
    @property
    def is_valid(self):
        """
        Check if the token is valid (not expired and not used).
        
        @return: True if token can be used.
        """
        return not self.is_expired and self.used_at is None
    
    def mark_used(self):
        """
        Mark the token as used.
        
        Sets used_at to current time.
        """
        self.used_at = timezone.now()
        self.save(update_fields=['used_at'])
    
    @classmethod
    def create_for_user(cls, user):
        """
        Create a new password reset token for a user.
        
        Invalidates any existing unused tokens for the user.
        
        @param user: User instance to create token for.
        @return: New PasswordResetToken instance.
        """
        # Invalidate existing unused tokens by marking them expired
        cls.objects.filter(
            user=user,
            used_at__isnull=True,
            expires_at__gt=timezone.now()
        ).update(expires_at=timezone.now())
        
        # Create new token
        return cls.objects.create(user=user)
    
    @classmethod
    def get_valid_token(cls, token_string):
        """
        Get a valid token by its string value.
        
        @param token_string: The token string to look up.
        @return: PasswordResetToken instance or None if not found/invalid.
        """
        try:
            token = cls.objects.get(token=token_string)
            if token.is_valid:
                return token
        except cls.DoesNotExist:
            pass
        return None
    
    @classmethod
    def cleanup_expired(cls):
        """
        Delete expired and used tokens older than 7 days.
        
        Should be run periodically to clean up old tokens.
        
        @return: Number of deleted tokens.
        """
        cutoff = timezone.now() - timedelta(days=7)
        deleted, _ = cls.objects.filter(
            models.Q(expires_at__lt=cutoff) | models.Q(used_at__lt=cutoff)
        ).delete()
        return deleted


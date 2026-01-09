# =============================================================================
# Form Builder - User Model
# Updated: 2025-12-24
# Changes: Added must_change_password field for admin password reset flow
# Description: Custom User model with role-based access control
# =============================================================================
"""
Custom User model for Form Builder.

Implements the role-based access control defined in the PRD:
- Admin: Full access to everything
- Designer: Create/edit forms
- Viewer: Read-only access to shared responses
- Responder: Complete forms only
"""

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models
from django.utils import timezone


class UserRole(models.TextChoices):
    """User role choices matching the PRD specification."""
    
    ADMIN = 'admin', 'Admin'
    DESIGNER = 'designer', 'Form Designer'
    VIEWER = 'viewer', 'Viewer'
    RESPONDER = 'responder', 'Responder'


class UserManager(BaseUserManager):
    """
    Custom user manager for the User model.
    
    Provides helper methods for creating users and superusers.
    """
    
    def create_user(self, email, username, password=None, **extra_fields):
        """
        Create and save a regular user.
        
        @param email: User's email address (required).
        @param username: User's username (required).
        @param password: User's password.
        @param extra_fields: Additional fields for the user.
        @return: Created User instance.
        @raises ValueError: If email or username is not provided.
        """
        if not email:
            raise ValueError('Users must have an email address')
        if not username:
            raise ValueError('Users must have a username')
        
        email = self.normalize_email(email)
        extra_fields.setdefault('role', UserRole.RESPONDER)
        extra_fields.setdefault('is_active', True)
        
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, username, password=None, **extra_fields):
        """
        Create and save a superuser.
        
        @param email: User's email address (required).
        @param username: User's username (required).
        @param password: User's password.
        @param extra_fields: Additional fields for the user.
        @return: Created User instance with admin privileges.
        """
        extra_fields.setdefault('role', UserRole.ADMIN)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, username, password, **extra_fields)
    
    def get_by_natural_key(self, username):
        """
        Get user by username (case-insensitive).
        
        @param username: Username to look up.
        @return: User instance.
        """
        return self.get(username__iexact=username)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model for Form Builder.
    
    Uses email as the primary identifier with username as display name.
    Implements role-based access control with four roles:
    admin, designer, viewer, responder.
    
    Attributes:
        email: Primary email address (unique, used for login).
        username: Display username (unique).
        first_name: User's first name.
        last_name: User's last name.
        role: User's role (admin, designer, viewer, responder).
        is_active: Whether the user account is active.
        is_staff: Whether the user can access Django admin.
        date_joined: Timestamp when user was created.
        last_login: Timestamp of last login.
    """
    
    email = models.EmailField(
        max_length=254,
        unique=True,
        db_index=True,
        help_text='Primary email address for login and notifications'
    )
    username = models.CharField(
        max_length=150,
        unique=True,
        db_index=True,
        help_text='Unique username for display'
    )
    first_name = models.CharField(
        max_length=150,
        blank=True,
        help_text="User's first name"
    )
    last_name = models.CharField(
        max_length=150,
        blank=True,
        help_text="User's last name"
    )
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.RESPONDER,
        db_index=True,
        help_text='User role for access control'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this user account is active'
    )
    is_staff = models.BooleanField(
        default=False,
        help_text='Whether the user can access the admin site'
    )
    must_change_password = models.BooleanField(
        default=False,
        help_text='Whether user must change password on next login (set by admin reset)'
    )
    date_joined = models.DateTimeField(
        default=timezone.now,
        help_text='Timestamp when user was created'
    )
    
    # Profile fields (optional)
    avatar_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        help_text='URL to user avatar image'
    )
    timezone = models.CharField(
        max_length=50,
        default='UTC',
        help_text="User's preferred timezone"
    )
    
    objects = UserManager()
    
    USERNAME_FIELD = 'username'
    EMAIL_FIELD = 'email'
    REQUIRED_FIELDS = ['email']
    
    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-date_joined']
    
    def __str__(self):
        """Return string representation of user."""
        return self.username
    
    def get_full_name(self):
        """
        Return the user's full name.
        
        @return: Full name or username if no name set.
        """
        full_name = f'{self.first_name} {self.last_name}'.strip()
        return full_name or self.username
    
    def get_short_name(self):
        """
        Return the user's first name or username.
        
        @return: First name or username if no first name set.
        """
        return self.first_name or self.username
    
    @property
    def is_admin(self):
        """
        Check if user has admin role.
        
        @return: True if user is an admin.
        """
        return self.role == UserRole.ADMIN
    
    @property
    def is_designer(self):
        """
        Check if user has designer role.
        
        @return: True if user is a designer.
        """
        return self.role == UserRole.DESIGNER
    
    @property
    def is_viewer(self):
        """
        Check if user has viewer role.
        
        @return: True if user is a viewer.
        """
        return self.role == UserRole.VIEWER
    
    @property
    def is_responder(self):
        """
        Check if user has responder role.
        
        @return: True if user is a responder.
        """
        return self.role == UserRole.RESPONDER
    
    def can_create_forms(self):
        """
        Check if user can create forms.
        
        @return: True if user can create forms (admin or designer).
        """
        return self.role in [UserRole.ADMIN, UserRole.DESIGNER]
    
    def can_manage_users(self):
        """
        Check if user can manage other users.
        
        @return: True if user can manage users (admin only).
        """
        return self.role == UserRole.ADMIN
    
    def can_manage_datasources(self):
        """
        Check if user can manage data sources.
        
        @return: True if user can manage data sources (admin only).
        """
        return self.role == UserRole.ADMIN

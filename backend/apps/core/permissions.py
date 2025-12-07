# =============================================================================
# Form Builder - Custom Permissions
# Created: 2025-12-07
# Description: Role-based permissions for the Form Builder API
# =============================================================================
"""
Custom permission classes for role-based access control.

Implements the permission model defined in the PRD:
- Admin: Full access to everything
- Designer: Create/edit own forms + shared forms
- Viewer: Read-only access to shared responses
- Responder: Complete forms only
"""

from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdmin(BasePermission):
    """
    Permission check for admin users only.
    
    Allows access only to users with the 'admin' role.
    """
    
    message = 'Admin access required.'
    
    def has_permission(self, request, view):
        """
        Check if user is an admin.
        
        @param request: The incoming request.
        @param view: The view being accessed.
        @return: True if user is admin, False otherwise.
        """
        return (
            request.user and
            request.user.is_authenticated and
            request.user.role == 'admin'
        )


class IsDesigner(BasePermission):
    """
    Permission check for designer users.
    
    Allows access to users with 'admin' or 'designer' role.
    """
    
    message = 'Designer or admin access required.'
    
    def has_permission(self, request, view):
        """
        Check if user is a designer or admin.
        
        @param request: The incoming request.
        @param view: The view being accessed.
        @return: True if user is designer or admin, False otherwise.
        """
        return (
            request.user and
            request.user.is_authenticated and
            request.user.role in ['admin', 'designer']
        )


class IsViewer(BasePermission):
    """
    Permission check for viewer users (read-only access).
    
    Allows read access to users with 'admin', 'designer', or 'viewer' role.
    """
    
    message = 'Viewer access required.'
    
    def has_permission(self, request, view):
        """
        Check if user has at least viewer permissions.
        
        @param request: The incoming request.
        @param view: The view being accessed.
        @return: True if user has viewer+ role, False otherwise.
        """
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Viewers can only perform safe methods (GET, HEAD, OPTIONS)
        if request.user.role == 'viewer':
            return request.method in SAFE_METHODS
        
        # Admins and designers have full access
        return request.user.role in ['admin', 'designer']


class IsOwnerOrAdmin(BasePermission):
    """
    Object-level permission to allow owners or admins to access.
    
    Assumes the model has an 'owner' or 'user' field.
    """
    
    message = 'You must be the owner or an admin to perform this action.'
    
    def has_object_permission(self, request, view, obj):
        """
        Check if user owns the object or is an admin.
        
        @param request: The incoming request.
        @param view: The view being accessed.
        @param obj: The object being accessed.
        @return: True if user is owner or admin, False otherwise.
        """
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Admins have full access
        if request.user.role == 'admin':
            return True
        
        # Check ownership (try both 'owner' and 'user' fields)
        owner = getattr(obj, 'owner', None) or getattr(obj, 'user', None)
        return owner == request.user


class IsFormOwnerOrShared(BasePermission):
    """
    Permission for form access based on ownership or sharing.
    
    Allows access if:
    - User is admin
    - User owns the form
    - Form is shared with the user (respects share permission level)
    """
    
    message = 'You do not have access to this form.'
    
    def has_object_permission(self, request, view, obj):
        """
        Check form access permissions.
        
        @param request: The incoming request.
        @param view: The view being accessed.
        @param obj: The form object being accessed.
        @return: True if user has access, False otherwise.
        """
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Admins have full access
        if request.user.role == 'admin':
            return True
        
        # Owner has full access
        if obj.owner == request.user:
            return True
        
        # Check if form is shared with user
        from apps.forms.models import FormShare
        share = FormShare.objects.filter(
            form=obj,
            user=request.user
        ).first()
        
        if share:
            # For safe methods, view permission is enough
            if request.method in SAFE_METHODS:
                return True
            # For write methods, need edit permission
            return share.permission == 'edit'
        
        return False


class IsPublicFormOrAuthenticated(BasePermission):
    """
    Permission for form submission.
    
    Allows access if:
    - Form is public
    - Form is internal and user is authenticated
    - Form is restricted and user has specific access
    """
    
    def has_object_permission(self, request, view, obj):
        """
        Check form submission permissions.
        
        @param request: The incoming request.
        @param view: The view being accessed.
        @param obj: The form object being accessed.
        @return: True if user can submit the form, False otherwise.
        """
        # Public forms are accessible to everyone
        if obj.access_type == 'public':
            return True
        
        # Internal forms require authentication
        if obj.access_type == 'internal':
            return request.user and request.user.is_authenticated
        
        # Restricted forms require specific access
        if obj.access_type == 'restricted':
            if not request.user or not request.user.is_authenticated:
                return False
            
            # Check if user has explicit access
            from apps.forms.models import FormShare
            return FormShare.objects.filter(
                form=obj,
                user=request.user
            ).exists()
        
        return False


class AllowAny(BasePermission):
    """
    Allow any access (no authentication required).
    
    Use for public endpoints like form submission.
    """
    
    def has_permission(self, request, view):
        """Always allow access."""
        return True

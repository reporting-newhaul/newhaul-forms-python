# =============================================================================
# Form Builder - Session Authentication Provider
# Updated: 2025-12-24
# Changes: Added must_change_password flag in login response
# Description: Django session-based authentication provider
# =============================================================================
"""
Session-based authentication provider.

Uses Django's built-in session framework for authentication.
Suitable for traditional web applications with server-side rendering.
"""

from typing import Optional, Tuple, Dict, Any

from django.http import HttpRequest
from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token

from apps.users.models import User
from .base import BaseAuthProvider


class SessionAuthProvider(BaseAuthProvider):
    """
    Session-based authentication provider.
    
    Uses Django's session framework to maintain authentication state.
    Provides CSRF token in responses for form submissions.
    """
    
    provider_name = 'session'
    supports_refresh = False
    is_external = False
    
    def authenticate(self, request: HttpRequest, **credentials) -> Optional[User]:
        """
        Authenticate user with username/email and password.
        
        @param request: The HTTP request object.
        @param credentials: Must include 'username' (or 'email') and 'password'.
        @return: Authenticated User object or None.
        """
        username = credentials.get('username') or credentials.get('email')
        password = credentials.get('password')
        
        if not username or not password:
            return None
        
        # Django's authenticate function handles the actual authentication
        user = authenticate(request, username=username, password=password)
        
        if user is not None and user.is_active:
            return user
        
        return None
    
    def login(self, request: HttpRequest, user: User, **kwargs) -> Dict[str, Any]:
        """
        Create session for authenticated user.
        
        @param request: The HTTP request object.
        @param user: The authenticated User object.
        @param kwargs: Additional options (remember_me, etc.).
        @return: Dictionary containing session info and CSRF token.
        """
        # Use Django's login to create session
        login(request, user)
        
        # Set session expiry based on remember_me
        remember_me = kwargs.get('remember_me', False)
        if remember_me:
            # Session persists for 30 days
            request.session.set_expiry(60 * 60 * 24 * 30)
        else:
            # Session expires when browser closes
            request.session.set_expiry(0)
        
        # Get CSRF token for subsequent requests
        csrf_token = get_token(request)
        
        return {
            'provider': self.provider_name,
            'csrf_token': csrf_token,
            'session_id': request.session.session_key,
            'must_change_password': user.must_change_password,
            'user': self.get_user_info(user),
        }
    
    def logout(self, request: HttpRequest, **kwargs) -> bool:
        """
        Destroy user session.
        
        @param request: The HTTP request object.
        @param kwargs: Additional options.
        @return: True if logout was successful.
        """
        try:
            logout(request)
            return True
        except Exception:
            return False
    
    def validate_request(self, request: HttpRequest) -> Tuple[Optional[User], Optional[str]]:
        """
        Validate request using session.
        
        @param request: The HTTP request object.
        @return: Tuple of (User or None, session_key or None).
        """
        user = getattr(request, 'user', None)
        
        if user is not None and user.is_authenticated and user.is_active:
            session_key = request.session.session_key
            return user, session_key
        
        return None, None

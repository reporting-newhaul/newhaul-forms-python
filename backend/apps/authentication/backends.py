# =============================================================================
# Form Builder - Authentication Backends
# Created: 2025-12-07
# Description: DRF authentication classes wrapping providers
# =============================================================================
"""
DRF authentication classes for Form Builder.

These classes integrate the authentication providers with Django REST Framework.
They handle extracting credentials from requests and validating authentication.
"""

from django.contrib.auth import get_user_model
from rest_framework import authentication, exceptions
from rest_framework_simplejwt.authentication import JWTAuthentication as BaseJWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

User = get_user_model()


class SessionAuthentication(authentication.SessionAuthentication):
    """
    Session-based authentication for DRF.
    
    Extends DRF's SessionAuthentication with custom error handling
    and integration with the authentication provider system.
    """
    
    def authenticate(self, request):
        """
        Authenticate using session.
        
        @param request: The HTTP request.
        @return: Tuple of (user, None) or None if not authenticated.
        """
        # Get the session-based user from the request
        user = getattr(request._request, 'user', None)
        
        if not user or not user.is_authenticated:
            return None
        
        if not user.is_active:
            raise exceptions.AuthenticationFailed('User account is disabled.')
        
        # Enforce CSRF for session auth (except for safe methods)
        self.enforce_csrf(request)
        
        return (user, None)
    
    def authenticate_header(self, request):
        """
        Return a string to be used as the value of the WWW-Authenticate header.
        
        @param request: The HTTP request.
        @return: Authentication header value.
        """
        return 'Session'


class JWTAuthentication(BaseJWTAuthentication):
    """
    JWT-based authentication for DRF.
    
    Extends simplejwt's JWTAuthentication with custom error handling
    and integration with the authentication provider system.
    """
    
    def authenticate(self, request):
        """
        Authenticate using JWT token from Authorization header.
        
        @param request: The HTTP request.
        @return: Tuple of (user, validated_token) or None.
        """
        header = self.get_header(request)
        
        if header is None:
            return None
        
        try:
            raw_token = self.get_raw_token(header)
        except exceptions.AuthenticationFailed:
            # Malformed Authorization header (e.g. missing token after "Bearer")
            # Return None to fall through to other auth backends (e.g. session)
            return None
        
        if raw_token is None:
            return None
        
        try:
            validated_token = self.get_validated_token(raw_token)
        except TokenError as e:
            raise exceptions.AuthenticationFailed(str(e))
        except InvalidToken as e:
            raise exceptions.AuthenticationFailed(str(e))
        
        user = self.get_user(validated_token)
        
        if not user.is_active:
            raise exceptions.AuthenticationFailed('User account is disabled.')
        
        return (user, validated_token)
    
    def authenticate_header(self, request):
        """
        Return the WWW-Authenticate header value.
        
        @param request: The HTTP request.
        @return: Authentication header value.
        """
        return 'Bearer realm="api"'


class EmailOrUsernameBackend:
    """
    Authentication backend that allows login with email or username.
    
    Used by Django's authenticate() function.
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        """
        Authenticate user by email or username.
        
        @param request: The HTTP request.
        @param username: Username or email.
        @param password: Password.
        @param kwargs: Additional arguments.
        @return: User object or None.
        """
        if username is None or password is None:
            return None
        
        try:
            # Try to find user by username first
            user = User.objects.get(username__iexact=username)
        except User.DoesNotExist:
            try:
                # Try to find by email
                user = User.objects.get(email__iexact=username)
            except User.DoesNotExist:
                # Run the default password hasher to prevent timing attacks
                User().set_password(password)
                return None
        
        if user.check_password(password) and user.is_active:
            return user
        
        return None
    
    def get_user(self, user_id):
        """
        Get user by ID.
        
        @param user_id: User's primary key.
        @return: User object or None.
        """
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None

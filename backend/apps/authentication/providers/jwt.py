# =============================================================================
# Form Builder - JWT Authentication Provider
# Updated: 2025-12-24
# Changes: Added must_change_password flag in login response
# Description: JWT token-based authentication provider
# =============================================================================
"""
JWT-based authentication provider.

Uses djangorestframework-simplejwt for token generation and validation.
Suitable for API-first applications and mobile clients.
"""

from typing import Optional, Tuple, Dict, Any

from django.http import HttpRequest
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken

from apps.users.models import User
from .base import BaseAuthProvider


class JWTAuthProvider(BaseAuthProvider):
    """
    JWT-based authentication provider.
    
    Uses access and refresh tokens for stateless authentication.
    Access tokens are short-lived, refresh tokens are long-lived.
    """
    
    provider_name = 'jwt'
    supports_refresh = True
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
        Generate JWT tokens for authenticated user.
        
        @param request: The HTTP request object.
        @param user: The authenticated User object.
        @param kwargs: Additional options.
        @return: Dictionary containing access and refresh tokens.
        """
        # Generate token pair
        refresh = RefreshToken.for_user(user)
        
        # Add custom claims
        refresh['username'] = user.username
        refresh['email'] = user.email
        refresh['role'] = user.role
        
        return {
            'provider': self.provider_name,
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'Bearer',
            'expires_in': int(refresh.access_token.lifetime.total_seconds()),
            'must_change_password': user.must_change_password,
            'user': self.get_user_info(user),
        }
    
    def logout(self, request: HttpRequest, **kwargs) -> bool:
        """
        Blacklist refresh token to invalidate session.
        
        @param request: The HTTP request object.
        @param kwargs: Should include 'refresh_token' to blacklist.
        @return: True if logout was successful.
        """
        refresh_token = kwargs.get('refresh_token')
        
        if not refresh_token:
            # No token provided, but we can still return success
            # as the client should discard their tokens
            return True
        
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return True
        except TokenError:
            # Token was already invalid or blacklisted
            return True
        except Exception:
            return False
    
    def validate_request(self, request: HttpRequest) -> Tuple[Optional[User], Optional[str]]:
        """
        Validate request using JWT token from Authorization header.
        
        @param request: The HTTP request object.
        @return: Tuple of (User or None, access_token or None).
        """
        # This is handled by the JWTAuthentication class in backends.py
        # This method is here for interface consistency
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        
        if not auth_header.startswith('Bearer '):
            return None, None
        
        token = auth_header[7:]  # Remove 'Bearer ' prefix
        
        # Token validation is handled by DRF's authentication classes
        user = getattr(request, 'user', None)
        
        if user is not None and user.is_authenticated and user.is_active:
            return user, token
        
        return None, None
    
    def refresh_token(self, request: HttpRequest, **kwargs) -> Optional[Dict[str, Any]]:
        """
        Refresh access token using refresh token.
        
        @param request: The HTTP request object.
        @param kwargs: Should include 'refresh_token'.
        @return: Dictionary containing new access token.
        """
        refresh_token_str = kwargs.get('refresh_token')
        
        if not refresh_token_str:
            return None
        
        try:
            refresh = RefreshToken(refresh_token_str)
            
            # Get user from token
            user_id = refresh.get('user_id')
            user = User.objects.get(id=user_id)
            
            if not user.is_active:
                return None
            
            # Generate new access token
            return {
                'provider': self.provider_name,
                'access_token': str(refresh.access_token),
                'refresh_token': str(refresh),  # Rotated refresh token
                'token_type': 'Bearer',
                'expires_in': int(refresh.access_token.lifetime.total_seconds()),
            }
            
        except (TokenError, InvalidToken, User.DoesNotExist):
            return None

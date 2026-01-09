# =============================================================================
# Form Builder - Base Authentication Provider
# Updated: 2025-12-24
# Changes: Added must_change_password to user info for admin password reset flow
# Description: Abstract base class for authentication providers
# =============================================================================
"""
Abstract base class for authentication providers.

All authentication providers (Session, JWT, SAML, OIDC) must inherit
from this class and implement the required methods.

This enables easy addition of new authentication methods (SSO) in the future
without changing the core authentication logic.
"""

from abc import ABC, abstractmethod
from typing import Optional, Tuple, Dict, Any

from django.http import HttpRequest
from apps.users.models import User


class BaseAuthProvider(ABC):
    """
    Abstract base class for authentication providers.
    
    All authentication providers must implement these methods to provide
    a consistent interface for authentication operations.
    """
    
    # Provider identifier (e.g., 'session', 'jwt', 'saml', 'oidc')
    provider_name: str = 'base'
    
    # Whether this provider supports token refresh
    supports_refresh: bool = False
    
    # Whether this provider requires external identity provider
    is_external: bool = False
    
    @abstractmethod
    def authenticate(self, request: HttpRequest, **credentials) -> Optional[User]:
        """
        Authenticate a user with the provided credentials.
        
        @param request: The HTTP request object.
        @param credentials: Authentication credentials (varies by provider).
        @return: Authenticated User object or None if authentication fails.
        """
        pass
    
    @abstractmethod
    def login(self, request: HttpRequest, user: User, **kwargs) -> Dict[str, Any]:
        """
        Perform login for an authenticated user.
        
        Creates session/token and returns authentication response data.
        
        @param request: The HTTP request object.
        @param user: The authenticated User object.
        @param kwargs: Additional provider-specific options.
        @return: Dictionary containing authentication tokens/data.
        """
        pass
    
    @abstractmethod
    def logout(self, request: HttpRequest, **kwargs) -> bool:
        """
        Perform logout for the current user.
        
        Invalidates session/token and cleans up authentication state.
        
        @param request: The HTTP request object.
        @param kwargs: Additional provider-specific options.
        @return: True if logout was successful.
        """
        pass
    
    @abstractmethod
    def validate_request(self, request: HttpRequest) -> Tuple[Optional[User], Optional[str]]:
        """
        Validate an incoming request and extract the authenticated user.
        
        @param request: The HTTP request object.
        @return: Tuple of (User or None, authentication token or None).
        """
        pass
    
    def refresh_token(self, request: HttpRequest, **kwargs) -> Optional[Dict[str, Any]]:
        """
        Refresh authentication token (if supported by provider).
        
        @param request: The HTTP request object.
        @param kwargs: Additional provider-specific options.
        @return: Dictionary containing new tokens or None if not supported.
        """
        if not self.supports_refresh:
            return None
        raise NotImplementedError(
            f"Provider {self.provider_name} supports refresh but doesn't implement refresh_token()"
        )
    
    def get_login_url(self, request: HttpRequest, **kwargs) -> Optional[str]:
        """
        Get external login URL for SSO providers.
        
        @param request: The HTTP request object.
        @param kwargs: Additional provider-specific options.
        @return: External login URL or None for local authentication.
        """
        if not self.is_external:
            return None
        raise NotImplementedError(
            f"External provider {self.provider_name} must implement get_login_url()"
        )
    
    def handle_callback(self, request: HttpRequest, **kwargs) -> Optional[User]:
        """
        Handle callback from external identity provider (SSO).
        
        @param request: The HTTP request object.
        @param kwargs: Additional provider-specific options.
        @return: Authenticated User object or None.
        """
        if not self.is_external:
            return None
        raise NotImplementedError(
            f"External provider {self.provider_name} must implement handle_callback()"
        )
    
    def get_user_info(self, user: User) -> Dict[str, Any]:
        """
        Get user information for authentication response.
        
        @param user: The authenticated User object.
        @return: Dictionary containing user information.
        """
        return {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'full_name': user.get_full_name(),
            'role': user.role,
            'is_active': user.is_active,
            'must_change_password': user.must_change_password,
        }

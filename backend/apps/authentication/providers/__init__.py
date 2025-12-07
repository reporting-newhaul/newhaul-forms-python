# =============================================================================
# Form Builder - Authentication Providers Package
# Created: 2025-12-07
# Description: Pluggable authentication provider implementations
# =============================================================================
"""
Authentication providers for Form Builder.

Available providers:
- SessionAuthProvider: Django session-based authentication
- JWTAuthProvider: JWT token-based authentication
- (Future) SAMLAuthProvider: SAML-based SSO authentication
- (Future) OIDCAuthProvider: OpenID Connect SSO authentication
"""

from .base import BaseAuthProvider
from .session import SessionAuthProvider
from .jwt import JWTAuthProvider

__all__ = [
    'BaseAuthProvider',
    'SessionAuthProvider',
    'JWTAuthProvider',
]

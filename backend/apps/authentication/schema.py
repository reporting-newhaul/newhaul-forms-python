# =============================================================================
# Form Builder - OpenAPI Schema Extensions
# Created: 2025-12-07
# Description: drf-spectacular extensions for custom authentication backends
# =============================================================================
"""
OpenAPI schema extensions for custom authentication backends.

Registers our custom JWT and Session authentication classes with drf-spectacular
so it can generate proper API documentation.
"""

from drf_spectacular.extensions import OpenApiAuthenticationExtension


class JWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """OpenAPI extension for JWT authentication."""
    
    target_class = 'apps.authentication.backends.JWTAuthentication'
    name = 'jwtAuth'
    
    def get_security_definition(self, auto_schema):
        return {
            'type': 'http',
            'scheme': 'bearer',
            'bearerFormat': 'JWT',
            'description': 'JWT token authentication. Use format: Bearer <token>'
        }


class SessionAuthenticationScheme(OpenApiAuthenticationExtension):
    """OpenAPI extension for Session authentication."""
    
    target_class = 'apps.authentication.backends.SessionAuthentication'
    name = 'sessionAuth'
    
    def get_security_definition(self, auto_schema):
        return {
            'type': 'apiKey',
            'in': 'cookie',
            'name': 'sessionid',
            'description': 'Session-based authentication using cookies'
        }

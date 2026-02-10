# =============================================================================
# Custom Throttling Classes
# Created: 2026-01-15
# Description: Custom DRF throttle classes with staff/superuser exemptions
# =============================================================================
"""
Custom throttling classes for Django REST Framework.
"""

from rest_framework.throttling import UserRateThrottle, AnonRateThrottle


class AdminExemptUserRateThrottle(UserRateThrottle):
    """
    Rate throttle that exempts staff and superusers from rate limiting.
    
    Regular authenticated users are still subject to the configured
    'user' rate limit (e.g., 1000/hour), but staff and superusers
    have unlimited access.
    
    Usage:
        REST_FRAMEWORK = {
            'DEFAULT_THROTTLE_CLASSES': [
                'apps.core.throttling.AdminExemptUserRateThrottle',
            ],
        }
    """
    
    def allow_request(self, request, view):
        """
        Check if the request should be allowed.
        
        @param request: The HTTP request object
        @param view: The view being accessed
        @return: True if allowed, False if throttled
        """
        # Bypass throttling for staff and superusers
        if request.user and request.user.is_authenticated:
            if request.user.is_staff or request.user.is_superuser:
                return True
        
        # Apply normal throttling for regular users
        return super().allow_request(request, view)


class StrictAnonRateThrottle(AnonRateThrottle):
    """
    Stricter anonymous rate throttle with no exemptions.
    
    Applies to all unauthenticated requests based on IP address.
    Useful for preventing abuse from public form submissions.
    """
    
    def allow_request(self, request, view):
        """
        Check if the anonymous request should be allowed.
        
        @param request: The HTTP request object
        @param view: The view being accessed
        @return: True if allowed, False if throttled
        """
        return super().allow_request(request, view)

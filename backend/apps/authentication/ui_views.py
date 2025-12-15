# =============================================================================
# Form Builder - Authentication UI Views
# Updated: 2025-12-08
# Changes: 
# - Added "next" parameter handling for post-login redirect with security
# - Enhanced logout to clear sessionStorage tokens before redirect
# Description: Django views for rendering authentication UI pages
# =============================================================================
"""
UI views for authentication pages.

These views render HTML templates for login, register, etc.
"""

from django.shortcuts import render, redirect
from django.contrib.auth import logout as auth_logout
from django.utils.http import url_has_allowed_host_and_scheme


def _get_safe_redirect_url(request, default='/'):
    """
    Safely get and validate the redirect URL from request parameters.
    
    Prevents open redirect vulnerabilities by validating the URL is safe.
    
    @param request: The HTTP request object.
    @param default: Default URL if no valid "next" parameter exists.
    @return: Validated redirect URL.
    """
    next_url = request.GET.get('next', default)
    
    # Validate the URL to prevent open redirect attacks
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        return next_url
    
    return default


def login_view(request):
    """
    Render the login page.
    
    Handles the "next" query parameter to redirect users to their intended
    destination after successful login. If no "next" parameter is provided,
    defaults to the dashboard (root "/").
    
    Security: Validates the "next" URL to prevent open redirect vulnerabilities.
    
    @param request: The HTTP request object.
    @return: Rendered login template with next parameter in context.
    """
    from apps.settings.models import SystemSettings
    
    # Get and validate the "next" parameter from query string
    next_url = _get_safe_redirect_url(request)
    
    # Redirect if already logged in
    if request.user.is_authenticated:
        return redirect(next_url)
    
    # Check if registration is enabled
    registration_enabled = SystemSettings.is_public_registration_enabled()
    
    return render(request, 'auth/login.html', {
        'next': next_url,
        'registration_enabled': registration_enabled
    })


def register_view(request):
    """
    Render the registration page.
    
    Shows registration form if enabled, otherwise shows disabled message.
    
    @param request: The HTTP request object.
    @return: Rendered registration template.
    """
    from apps.settings.models import SystemSettings
    
    # Check if registration is enabled
    registration_enabled = SystemSettings.is_public_registration_enabled()
    
    return render(request, 'auth/register.html', {
        'registration_enabled': registration_enabled
    })


def logout_view(request):
    """
    Logout user and redirect to login page.
    
    Clears the user's session and redirects to the login page.
    Preserves the "next" parameter if present for post-login redirect.
    Also clears sessionStorage tokens via JavaScript.
    
    @param request: The HTTP request object.
    @return: Redirect to login page or HTML with JS to clear sessionStorage.
    """
    from django.http import HttpResponse
    
    # Get and validate next URL before logout
    next_url = _get_safe_redirect_url(request)
    
    # Logout (clears Django session)
    auth_logout(request)
    
    # Return HTML that clears sessionStorage and redirects
    redirect_url = f'/login/?next={next_url}' if next_url and next_url != '/' else '/login/'
    
    return HttpResponse(f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Logging out...</title>
        </head>
        <body>
            <script>
                // Clear JWT tokens from sessionStorage
                sessionStorage.removeItem('access_token');
                sessionStorage.removeItem('refresh_token');
                
                // Redirect to login
                window.location.href = '{redirect_url}';
            </script>
            <p>Logging out...</p>
        </body>
        </html>
    """)

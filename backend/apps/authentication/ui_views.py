# =============================================================================
# Form Builder - Authentication UI Views
# Updated: 2025-12-24
# Changes: 
# - Added forgot password and password reset views
# - Added force password change view
# Description: Django views for rendering authentication UI pages
# =============================================================================
"""
UI views for authentication pages.

These views render HTML templates for login, register, forgot password, etc.
"""

from django.shortcuts import render, redirect
from django.contrib.auth import logout as auth_logout
from django.utils.http import url_has_allowed_host_and_scheme

from .models import PasswordResetToken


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


def forgot_password_view(request):
    """
    Render the forgot password page.
    
    Allows users to request a password reset email.
    
    @param request: The HTTP request object.
    @return: Rendered forgot password template.
    """
    # Redirect if already logged in
    if request.user.is_authenticated:
        return redirect('/')
    
    return render(request, 'auth/forgot_password.html')


def password_reset_view(request, token):
    """
    Render the password reset page.
    
    Validates the token and shows the password reset form if valid.
    
    @param request: The HTTP request object.
    @param token: The password reset token from the URL.
    @return: Rendered password reset template.
    """
    # Redirect if already logged in
    if request.user.is_authenticated:
        return redirect('/')
    
    # Validate token
    token_obj = PasswordResetToken.get_valid_token(token)
    
    return render(request, 'auth/password_reset.html', {
        'token': token,
        'token_valid': token_obj is not None,
        'user_email': token_obj.user.email if token_obj else None
    })


def force_password_change_view(request):
    """
    Render the force password change page.
    
    Shown to users who must change their password (admin reset).
    Requires authentication.
    
    @param request: The HTTP request object.
    @return: Rendered force password change template or redirect.
    """
    # Must be logged in
    if not request.user.is_authenticated:
        return redirect('/login/?next=/change-password/')
    
    # If user doesn't need to change password, redirect to dashboard
    if not request.user.must_change_password:
        return redirect('/')
    
    return render(request, 'auth/force_password_change.html')

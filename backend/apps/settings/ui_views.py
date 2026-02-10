# =============================================================================
# Form Builder - Settings UI Views
# Updated: 2026-02-10
# Changes: Added email templates management page view
# Description: Django views for rendering settings, user management, and email templates UI
# =============================================================================
"""
UI views for settings and user management pages.

These views render HTML templates for:
- System settings management (admin only)
- User management (admin only)
- Email templates management (admin only)
"""

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages


@login_required
def settings_page(request):
    """
    Render the system settings page.
    
    Only accessible to admin users. Redirects non-admin users to dashboard
    with an error message.
    
    @param request: The HTTP request object.
    @return: Rendered settings template or redirect to dashboard.
    """
    if not request.user.is_admin:
        messages.error(request, 'Admin access required. You do not have permission to access system settings.')
        return redirect('dashboard')
    
    return render(request, 'settings/settings.html')


@login_required
def users_management(request):
    """
    Render the users management page.
    
    Only accessible to admin users. Redirects non-admin users to dashboard
    with an error message.
    
    @param request: The HTTP request object.
    @return: Rendered users management template or redirect to dashboard.
    """
    if not request.user.is_admin:
        messages.error(request, 'Admin access required. You do not have permission to manage users.')
        return redirect('dashboard')
    
    return render(request, 'settings/users.html')


@login_required
def email_templates_page(request):
    """
    Render the email templates management page.
    
    Only accessible to admin users. Redirects non-admin users to dashboard
    with an error message.
    
    @param request: The HTTP request object.
    @return: Rendered email templates template or redirect to dashboard.
    """
    if not request.user.is_admin:
        messages.error(request, 'Admin access required. You do not have permission to manage email templates.')
        return redirect('dashboard')
    
    return render(request, 'settings/email_templates.html')

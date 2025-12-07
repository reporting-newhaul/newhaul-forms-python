# =============================================================================
# Form Builder - Authentication UI Views
# Created: 2025-12-07
# Description: Django views for rendering authentication UI pages
# =============================================================================
"""
UI views for authentication pages.

These views render HTML templates for login, register, etc.
"""

from django.shortcuts import render, redirect
from django.contrib.auth import logout as auth_logout


def login_view(request):
    """
    Render the login page.
    
    @param request: The HTTP request object.
    @return: Rendered login template.
    """
    # Redirect if already logged in (check for token in localStorage via JS)
    return render(request, 'auth/login.html')


def register_view(request):
    """
    Render the registration page.
    
    @param request: The HTTP request object.
    @return: Rendered registration template.
    """
    return render(request, 'auth/register.html')


def logout_view(request):
    """
    Logout user and redirect to login page.
    
    @param request: The HTTP request object.
    @return: Redirect to login page.
    """
    auth_logout(request)
    return redirect('login')

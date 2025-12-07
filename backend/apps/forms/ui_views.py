# =============================================================================
# Form Builder - UI Views
# Created: 2025-12-07
# Description: Django views for rendering form builder UI templates
# =============================================================================
"""
UI views for the form builder interface.

These views render HTML templates for the form builder frontend.
API endpoints are handled separately in views.py.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods

from .models import Form


@login_required
def dashboard(request):
    """
    Dashboard view - redirects to forms list.
    
    @param request: The HTTP request object.
    @return: Redirect to forms list.
    """
    return redirect('form-list')


@login_required
def form_list(request):
    """
    Display list of forms owned by or shared with the current user.
    
    @param request: The HTTP request object.
    @return: Rendered forms list template.
    """
    return render(request, 'forms/list.html')


@login_required
def form_create(request):
    """
    Create a new form - renders the builder with no form ID.
    
    @param request: The HTTP request object.
    @return: Rendered form builder template for new form.
    """
    return render(request, 'forms/builder.html', {
        'form_id': 'null'
    })


@login_required
def form_edit(request, form_id):
    """
    Edit an existing form.
    
    @param request: The HTTP request object.
    @param form_id: The ID of the form to edit.
    @return: Rendered form builder template.
    """
    # Verify form exists and user has access
    form = get_object_or_404(Form, id=form_id)
    
    # Check ownership or share access
    if form.owner != request.user:
        # Check if shared with user
        if not form.shares.filter(user=request.user).exists():
            return redirect('form-list')
    
    return render(request, 'forms/builder.html', {
        'form_id': form_id
    })


@login_required  
def form_preview(request, form_id):
    """
    Preview a form (full-page preview).
    
    @param request: The HTTP request object.
    @param form_id: The ID of the form to preview.
    @return: Rendered form preview template.
    """
    form = get_object_or_404(Form, id=form_id)
    
    return render(request, 'forms/preview.html', {
        'form_id': form_id,
        'form': form
    })


def public_form(request, slug):
    """
    Public form view for respondents.
    
    @param request: The HTTP request object.
    @param slug: The form's unique slug.
    @return: Rendered public form template.
    """
    form = get_object_or_404(Form, slug=slug, status='published')
    
    # Check if form is accepting responses
    if not form.is_accepting_responses:
        return render(request, 'forms/closed.html', {'form': form})
    
    return render(request, 'forms/public.html', {
        'form_id': form.id,
        'form': form
    })

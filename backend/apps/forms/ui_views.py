# =============================================================================
# Form Builder - UI Views
# Updated: 2025-12-14
# Description: Django views for rendering form builder UI templates
# Changes: 
# - Added role-based access control for Viewers and Responders
# - Implemented access_type enforcement (public/internal/restricted) for form submissions
# - Added authentication requirement for internal forms
# - Added responder whitelist checking for restricted forms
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
    Dashboard view with overview statistics.
    
    @param request: The HTTP request object.
    @return: Rendered dashboard template.
    """
    return render(request, 'dashboard.html')


@login_required
def form_list(request):
    """
    Display list of forms owned by or shared with the current user.
    
    - Admins: See all forms
    - Designers: See own forms + shared forms
    - Viewers: See only shared forms (read-only)
    - Responders: Redirected (they use public links)
    
    @param request: The HTTP request object.
    @return: Rendered forms list template or redirect.
    """
    from django.contrib import messages
    
    # Responders don't have a forms list (they use public links)
    if request.user.role == 'responder':
        messages.info(request, 'To complete forms, use the public form links provided to you.')
        return redirect('dashboard')
    
    return render(request, 'forms/list.html')


@login_required
def form_create(request):
    """
    Create a new form - renders the builder with no form ID.
    
    Only accessible to Admins and Designers. Viewers and Responders
    are redirected to dashboard with an error message.
    
    @param request: The HTTP request object.
    @return: Rendered form builder template for new form or redirect.
    """
    from django.contrib import messages
    
    # Only admins and designers can create forms
    if request.user.role not in ['admin', 'designer']:
        messages.error(request, 'Only Admins and Designers can create forms.')
        return redirect('dashboard')
    
    return render(request, 'forms/builder.html', {
        'form_id': 'null'
    })


@login_required
def form_edit(request, form_id):
    """
    Edit an existing form.
    
    Only accessible to Admins and Designers (form owner or shared with edit permission).
    Viewers and Responders are redirected with an error message.
    
    @param request: The HTTP request object.
    @param form_id: The ID of the form to edit.
    @return: Rendered form builder template or redirect.
    """
    from django.contrib import messages
    
    # Verify form exists and user has access
    form = get_object_or_404(Form, id=form_id)
    
    # Viewers and Responders cannot edit forms
    if request.user.role in ['viewer', 'responder']:
        messages.error(request, 'You do not have permission to edit forms. Viewers have read-only access.')
        return redirect('dashboard')
    
    # Check ownership or share access for designers
    if form.owner != request.user and request.user.role != 'admin':
        # Check if shared with user with edit permission
        share = form.shares.filter(user=request.user, permission='edit').first()
        if not share:
            messages.error(request, 'You do not have edit access to this form.')
            return redirect('forms-list')
    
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
    
    Enforces access control based on form's access_type:
    - public: Anyone can access
    - internal: Only authenticated users
    - restricted: Only specific users (in allowed responders list)
    
    @param request: The HTTP request object.
    @param slug: The form's unique slug.
    @return: Rendered public form template or access denied page.
    """
    from django.contrib import messages
    from django.urls import reverse
    
    # Get form by slug (don't filter by status yet)
    form = get_object_or_404(Form, slug=slug)
    
    # Check if form is published - show closed page for archived/draft forms
    if form.status != 'published':
        return render(request, 'forms/closed.html', {
            'form': form,
            'reason': 'archived' if form.status == 'archived' else 'not_published'
        })
    
    # Check if form is accepting responses (date range, submission limit)
    if not form.is_accepting_responses:
        from django.utils import timezone
        now = timezone.now()
        
        # Determine specific reason
        if form.start_date and now < form.start_date:
            return render(request, 'forms/closed.html', {
                'form': form,
                'reason': 'not_started',
                'start_date': form.start_date
            })
        elif form.end_date and now > form.end_date:
            return render(request, 'forms/closed.html', {
                'form': form,
                'reason': 'ended',
                'end_date': form.end_date
            })
        else:
            # Submission limit or other reason
            return render(request, 'forms/closed.html', {'form': form, 'reason': 'closed'})
    
    # Check access based on access_type
    if form.access_type == 'internal':
        # Internal: Require authentication
        if not request.user.is_authenticated:
            messages.warning(request, 'This form requires you to be logged in.')
            return redirect(f"{reverse('login')}?next={request.path}")
    
    elif form.access_type == 'restricted':
        # Restricted: Check if user is in allowed responders list
        if not request.user.is_authenticated:
            messages.warning(request, 'This form requires you to be logged in.')
            return redirect(f"{reverse('login')}?next={request.path}")
        
        # Check if user is in allowed responders (permission='respond')
        from .models import FormShare
        has_respond_access = FormShare.objects.filter(
            form=form,
            user=request.user,
            permission='respond'
        ).exists()
        
        # Also allow form owner and admins
        is_owner_or_admin = (
            form.owner == request.user or 
            request.user.is_staff or 
            request.user.is_superuser
        )
        
        if not (has_respond_access or is_owner_or_admin):
            return render(request, 'forms/access_denied.html', {
                'form': form,
                'message': 'You do not have permission to access this form. Please contact the form owner if you believe this is an error.'
            })
    
    return render(request, 'forms/public.html', {
        'form_id': form.id,
        'form': form
    })


@login_required
def response_list(request, form_id):
    """
    Display list of responses for a form.
    
    Accessible to Admins, form Designers (owner or shared with edit), and Viewers (shared).
    Responders cannot access response lists.
    
    @param request: The HTTP request object.
    @param form_id: The ID of the form.
    @return: Rendered responses list template or redirect.
    """
    from django.contrib import messages
    
    # Responders cannot access response lists
    if request.user.role == 'responder':
        messages.error(request, 'You do not have permission to view responses.')
        return redirect('dashboard')
    
    form = get_object_or_404(Form, id=form_id)
    
    # Check access: Admin, owner, or shared with user
    has_access = False
    
    if request.user.role == 'admin':
        has_access = True
    elif form.owner == request.user:
        has_access = True
    else:
        # Viewers and designers with shared access can view responses
        has_access = form.shares.filter(user=request.user).exists()
    
    if not has_access:
        messages.error(request, 'You do not have access to responses for this form.')
        return redirect('dashboard')
    
    return render(request, 'responses/list.html', {
        'form_id': form_id,
        'form': form
    })


@login_required
def response_detail(request, form_id, response_id):
    """
    Display a single response with all answers.
    
    Accessible to Admins, form Designers (owner or shared), and Viewers (shared).
    Responders cannot access response details.
    
    @param request: The HTTP request object.
    @param form_id: The ID of the form.
    @param response_id: The ID of the response.
    @return: Rendered response detail template or redirect.
    """
    from django.contrib import messages
    
    # Responders cannot access response details
    if request.user.role == 'responder':
        messages.error(request, 'You do not have permission to view responses.')
        return redirect('dashboard')
    
    form = get_object_or_404(Form, id=form_id)
    
    # Check access: Admin, owner, or shared with user
    has_access = False
    
    if request.user.role == 'admin':
        has_access = True
    elif form.owner == request.user:
        has_access = True
    else:
        # Viewers and designers with shared access can view responses
        has_access = form.shares.filter(user=request.user).exists()
    
    if not has_access:
        messages.error(request, 'You do not have access to responses for this form.')
        return redirect('dashboard')
    
    return render(request, 'responses/detail.html', {
        'form_id': form_id,
        'response_id': response_id,
        'form': form
    })


@login_required
def analytics_overview(request):
    """
    Display analytics overview for all forms.
    
    Only accessible to Admins and Designers (own forms).
    Viewers and Responders are redirected with an error message.
    
    @param request: The HTTP request object.
    @return: Rendered analytics overview template or redirect.
    """
    from django.contrib import messages
    
    # Viewers and Responders cannot access analytics
    if request.user.role in ['viewer', 'responder']:
        messages.error(request, 'Analytics access is not available for your role.')
        return redirect('dashboard')
    
    return render(request, 'analytics/overview.html')


@login_required
def analytics_dashboard(request, form_id):
    """
    Display analytics dashboard for a specific form.
    
    Accessible to Admins and form Designers (owner or shared with edit).
    Viewers and Responders are redirected with an error message.
    
    @param request: The HTTP request object.
    @param form_id: The ID of the form.
    @return: Rendered analytics dashboard template or redirect.
    """
    from django.contrib import messages
    
    # Viewers and Responders cannot access analytics
    if request.user.role in ['viewer', 'responder']:
        messages.error(request, 'Analytics access is not available for your role.')
        return redirect('dashboard')
    
    form = get_object_or_404(Form, id=form_id)
    
    # Check access: Admin or owner or shared with edit permission
    has_access = False
    
    if request.user.role == 'admin':
        has_access = True
    elif form.owner == request.user:
        has_access = True
    else:
        # Only designers with edit permission can access analytics
        has_access = form.shares.filter(user=request.user, permission='edit').exists()
    
    if not has_access:
        messages.error(request, 'You do not have access to analytics for this form.')
        return redirect('dashboard')
    
    return render(request, 'responses/analytics.html', {
        'form_id': form_id,
        'form': form
    })

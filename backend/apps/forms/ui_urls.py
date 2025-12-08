# =============================================================================
# Form Builder - UI URL Configuration
# Created: 2025-12-07
# Description: URL routes for form builder UI pages
# =============================================================================
"""
URL configuration for form builder UI pages.

These routes serve HTML templates for the form builder interface.
API endpoints are configured in urls.py.
"""

from django.urls import path
from . import ui_views

urlpatterns = [
    # Dashboard
    path('', ui_views.dashboard, name='dashboard'),
    
    # Forms list
    path('forms/', ui_views.form_list, name='forms-list'),
    
    # Create new form
    path('forms/new/', ui_views.form_create, name='forms-create'),
    
    # Edit form
    path('forms/<int:form_id>/edit/', ui_views.form_edit, name='forms-edit'),
    
    # Preview form
    path('forms/<int:form_id>/preview/', ui_views.form_preview, name='forms-preview'),
    
    # Public form (for respondents)
    path('f/<slug:slug>/', ui_views.public_form, name='public-form'),
]

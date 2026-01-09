# =============================================================================
# Form Builder - UI URL Configuration
# Updated: 2026-01-08
# Description: URL routes for form builder UI pages
# Changes: 
# - Added form import/export admin page (2026-01-08)
# - Added global analytics overview route (2025-12-08)
# =============================================================================
"""
URL configuration for form builder UI pages.

These routes serve HTML templates for the form builder interface.
API endpoints are configured in urls.py.
"""

from django.urls import path
from . import ui_views
from . import import_export_views

urlpatterns = [
    # Dashboard
    path('', ui_views.dashboard, name='dashboard'),
    
    # Analytics overview (all forms)
    path('analytics/', ui_views.analytics_overview, name='analytics-overview'),
    
    # Import/Export (Admin only)
    path('admin/import-export/', import_export_views.FormImportExportView.as_view(), name='forms-import-export'),
    
    # Forms list
    path('forms/', ui_views.form_list, name='forms-list'),
    
    # Create new form
    path('forms/new/', ui_views.form_create, name='forms-create'),
    
    # Edit form
    path('forms/<int:form_id>/edit/', ui_views.form_edit, name='forms-edit'),
    
    # Preview form
    path('forms/<int:form_id>/preview/', ui_views.form_preview, name='forms-preview'),
    
    # Responses management
    path('forms/<int:form_id>/responses/', ui_views.response_list, name='responses-list'),
    path('forms/<int:form_id>/responses/<int:response_id>/', ui_views.response_detail, name='response-detail'),
    
    # Analytics for specific form
    path('forms/<int:form_id>/analytics/', ui_views.analytics_dashboard, name='analytics-dashboard'),
    
    # Public form (for respondents)
    path('f/<slug:slug>/', ui_views.public_form, name='public-form'),
]

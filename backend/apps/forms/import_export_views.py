# =============================================================================
# Form Builder - Import/Export Views
# Created: 2026-01-08
# Description: Admin views for importing and exporting forms as JSON
# =============================================================================
"""
Form Import/Export Views.

Provides admin interface for:
- Exporting forms to JSON (with all related data)
- Importing forms from JSON files
- Bulk export/import operations
"""

from django.views.generic import TemplateView
from django.contrib.auth.mixins import UserPassesTestMixin


class FormImportExportView(UserPassesTestMixin, TemplateView):
    """
    Admin page for form import/export operations.
    
    Allows administrators to:
    - Export individual forms or bulk export
    - Import forms from JSON files
    - View export history
    - Manage form templates
    """
    template_name = 'forms/import_export.html'
    
    def test_func(self):
        """Only allow admin users to access this page."""
        return self.request.user.is_authenticated and self.request.user.role == 'admin'

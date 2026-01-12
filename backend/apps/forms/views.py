# =============================================================================
# Form Builder - Form Views
# Created: 2025-12-07
# Updated: 2026-01-12
# Changes:
# - Added comprehensive debug logging for question updates (2026-01-12)
#   * Logs received request data including config and datasource_column
#   * Logs saved question config after database update
#   * Helps diagnose datasource column save issues
# - Added import/export functionality for forms with full data (2026-01-08)
# - Added BuilderMediaUploadView for image/video uploads in form builder with image resizing
# - Added deadlock retry logic to reorder endpoints with select_for_update() and exponential backoff
# - Fixed race condition in _create_version using select_for_update, Max aggregation, and retry logic
# Description: API views for forms, sections, questions, shares, versions, import/export
# =============================================================================
"""
Form management API views.

Provides ViewSets for:
- Form CRUD with publish/archive actions
- Section management with reordering
- Question management with reordering
- Form sharing
- Version history (undo/redo)
- Media uploads for content blocks with automatic image resizing
"""

import os
import uuid
import hashlib
from io import BytesIO
from PIL import Image
from django.conf import settings
from django.db import transaction
from django.db.models import Q
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.core.permissions import IsDesigner, IsFormOwnerOrShared
from apps.core.mixins import SuccessResponseMixin, OrderingMixin
from .import_export_api import FormImportExportMixin
from .models import (
    Form, FormSection, Question, QuestionOption,
    FormShare, FormVersion, FormStatus
)
from .serializers import (
    FormListSerializer, FormDetailSerializer,
    FormCreateSerializer, FormUpdateSerializer, FormPublishSerializer,
    FormSectionSerializer, FormSectionCreateSerializer, SectionReorderSerializer,
    QuestionSerializer, QuestionCreateSerializer, QuestionReorderSerializer,
    FormShareSerializer, FormShareCreateSerializer,
    FormVersionSerializer, FormVersionCreateSerializer
)


class FormViewSet(SuccessResponseMixin, OrderingMixin, FormImportExportMixin, viewsets.ModelViewSet):
    """
    ViewSet for Form CRUD operations.
    
    Endpoints:
        GET    /api/forms/              - List user's forms
        POST   /api/forms/              - Create new form
        GET    /api/forms/{id}/         - Get form details
        PUT    /api/forms/{id}/         - Update form
        PATCH  /api/forms/{id}/         - Partial update
        DELETE /api/forms/{id}/         - Delete form
        POST   /api/forms/{id}/publish/ - Publish form
        POST   /api/forms/{id}/archive/ - Archive form
        POST   /api/forms/{id}/duplicate/ - Duplicate form
        GET    /api/forms/{id}/export/  - Export form definition
    """
    
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        """
        Viewers can only list and retrieve (read-only).
        Designers and Admins can create, update, delete.
        """
        if self.action in ['list', 'retrieve']:
            # Viewers, Designers, and Admins can view
            return [IsAuthenticated()]
        else:
            # Only Designers and Admins can modify
            return [IsAuthenticated(), IsDesigner()]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'mode', 'access_type']
    search_fields = ['title', 'description']
    ordering_fields = ['title', 'created_at', 'updated_at', 'status']
    ordering = ['-updated_at']
    
    def get_queryset(self):
        """
        Return forms owned by user or shared with user.
        
        @return: QuerySet of accessible forms with response count.
        """
        from django.db.models import Count
        
        user = self.request.user
        
        if user.role == 'admin':
            queryset = Form.objects.all()
        else:
            queryset = Form.objects.filter(
                Q(owner=user) | Q(shares__user=user)
            ).distinct()
        
        # Add response count annotation
        return queryset.annotate(response_count=Count('responses'))
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'list':
            return FormListSerializer
        if self.action == 'create':
            return FormCreateSerializer
        if self.action in ['update', 'partial_update']:
            return FormUpdateSerializer
        if self.action == 'publish':
            return FormPublishSerializer
        return FormDetailSerializer
    
    def get_permissions(self):
        """Return permissions based on action."""
        if self.action in ['retrieve']:
            return [IsAuthenticated(), IsFormOwnerOrShared()]
        return super().get_permissions()
    
    def list(self, request, *args, **kwargs):
        """List forms with pagination."""
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            # get_paginated_response already wraps in success/data format
            return self.paginator.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data={'results': serializer.data, 'count': len(serializer.data)})
    
    def retrieve(self, request, *args, **kwargs):
        """Get form details with sections and questions."""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return self.success_response(data=serializer.data)
    
    def create(self, request, *args, **kwargs):
        """Create a new form."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        form = serializer.save()
        
        # Create initial version
        self._create_version(form, request.user, 'Initial creation')
        
        return self.created_response(
            data=FormDetailSerializer(form).data,
            message='Form created successfully.'
        )
    
    def update(self, request, *args, **kwargs):
        """Update a form."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        form = serializer.save()
        
        # Create version on update
        self._create_version(form, request.user, 'Form updated')
        
        return self.success_response(
            data=FormDetailSerializer(form).data,
            message='Form updated successfully.'
        )
    
    def destroy(self, request, *args, **kwargs):
        """Delete a form."""
        instance = self.get_object()
        instance.delete()
        return self.no_content_response()
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """
        Publish a form.
        
        Changes status to 'published' and optionally sets date range.
        """
        form = self.get_object()
        serializer = FormPublishSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        form.status = FormStatus.PUBLISHED
        if serializer.validated_data.get('start_date'):
            form.start_date = serializer.validated_data['start_date']
        if serializer.validated_data.get('end_date'):
            form.end_date = serializer.validated_data['end_date']
        form.save()
        
        self._create_version(form, request.user, 'Form published')
        
        return self.success_response(
            data=FormDetailSerializer(form).data,
            message='Form published successfully.'
        )
    
    @action(detail=True, methods=['post'])
    def archive(self, request, pk=None):
        """Archive a form (close for submissions)."""
        form = self.get_object()
        form.status = FormStatus.ARCHIVED
        form.save()
        
        self._create_version(form, request.user, 'Form archived')
        
        return self.success_response(
            data=FormDetailSerializer(form).data,
            message='Form archived successfully.'
        )
    
    @action(detail=True, methods=['post'])
    def unpublish(self, request, pk=None):
        """Unpublish a form (return to draft)."""
        form = self.get_object()
        form.status = FormStatus.DRAFT
        form.save()
        
        return self.success_response(
            data=FormDetailSerializer(form).data,
            message='Form unpublished successfully.'
        )
    
    @action(detail=True, methods=['post'])
    def duplicate(self, request, pk=None):
        """
        Duplicate a form.
        
        Creates a copy of the form with all sections and questions.
        """
        original = self.get_object()
        
        with transaction.atomic():
            # Duplicate form
            new_form = Form.objects.create(
                owner=request.user,
                title=f"{original.title} (Copy)",
                description=original.description,
                mode=original.mode,
                status=FormStatus.DRAFT,
                access_type=original.access_type,
                theme_config=original.theme_config,
                welcome_screen=original.welcome_screen,
                thank_you_screen=original.thank_you_screen,
            )
            
            # Duplicate sections and questions
            for section in original.sections.all():
                new_section = FormSection.objects.create(
                    form=new_form,
                    title=section.title,
                    description=section.description,
                    mode=section.mode,
                    is_visible=section.is_visible,
                    order_index=section.order_index,
                )
                
                for question in section.questions.all():
                    new_question = Question.objects.create(
                        section=new_section,
                        type=question.type,
                        label=question.label,
                        description=question.description,
                        required=question.required,
                        config=question.config,
                        datasource_id=question.datasource_id,
                        is_visible=question.is_visible,
                        order_index=question.order_index,
                    )
                    
                    # Duplicate options
                    for option in question.options.all():
                        QuestionOption.objects.create(
                            question=new_question,
                            label=option.label,
                            value=option.value,
                            image_url=option.image_url,
                            order_index=option.order_index,
                        )
        
        return self.created_response(
            data=FormDetailSerializer(new_form).data,
            message='Form duplicated successfully.'
        )
    
    @action(detail=True, methods=['get'])
    def export(self, request, pk=None):
        """Export form definition as JSON."""
        form = self.get_object()
        serializer = FormDetailSerializer(form)
        return self.success_response(data=serializer.data)
    
    @action(detail=True, methods=['get'])
    def qrcode(self, request, pk=None):
        """
        Generate QR code for form URL.
        
        Query params:
            size: QR code size in pixels (default 200)
            format: Output format (png, svg)
        """
        from django.conf import settings
        import io
        import base64
        
        form = self.get_object()
        size = int(request.query_params.get('size', 200))
        output_format = request.query_params.get('format', 'png')
        
        # Generate form URL
        form_url = f"{getattr(settings, 'SITE_URL', request.build_absolute_uri('/'))}/f/{form.slug}"
        
        try:
            import qrcode
            from qrcode.image.svg import SvgImage
            
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=2,
            )
            qr.add_data(form_url)
            qr.make(fit=True)
            
            if output_format == 'svg':
                img = qr.make_image(image_factory=SvgImage)
                buffer = io.BytesIO()
                img.save(buffer)
                buffer.seek(0)
                
                from django.http import HttpResponse
                return HttpResponse(buffer.getvalue(), content_type='image/svg+xml')
            else:
                img = qr.make_image(fill_color='black', back_color='white')
                img = img.resize((size, size))
                buffer = io.BytesIO()
                img.save(buffer, format='PNG')
                buffer.seek(0)
                
                # Return as base64 or image
                if request.query_params.get('base64', 'false').lower() == 'true':
                    b64 = base64.b64encode(buffer.getvalue()).decode()
                    return self.success_response(data={
                        'url': form_url,
                        'qrcode': f'data:image/png;base64,{b64}',
                        'size': size
                    })
                else:
                    from django.http import HttpResponse
                    return HttpResponse(buffer.getvalue(), content_type='image/png')
        
        except ImportError:
            return self.error_response(
                message='QR code generation requires qrcode library. Install with: pip install qrcode[pil]',
                status_code=status.HTTP_501_NOT_IMPLEMENTED
            )
    
    @action(detail=True, methods=['get'])
    def embed(self, request, pk=None):
        """
        Get embed options for the form.
        
        Returns iframe, modal, and drawer embed codes.
        """
        from django.conf import settings
        
        form = self.get_object()
        site_url = getattr(settings, 'SITE_URL', request.build_absolute_uri('/').rstrip('/'))
        form_url = f"{site_url}/f/{form.slug}"
        
        # iframe embed
        iframe_code = f'<iframe src="{form_url}" width="100%" height="600" frameborder="0" style="border: none;"></iframe>'
        
        # Modal embed (with button trigger)
        modal_code = f'''<button onclick="openFormModal()" class="form-builder-btn">Open Form</button>
<div id="form-modal" style="display:none; position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.5); z-index:9999;">
  <div style="position:absolute; top:50%; left:50%; transform:translate(-50%,-50%); width:90%; max-width:600px; height:80%; background:white; border-radius:8px; overflow:hidden;">
    <button onclick="closeFormModal()" style="position:absolute; top:10px; right:10px; background:none; border:none; font-size:24px; cursor:pointer;">&times;</button>
    <iframe src="{form_url}" width="100%" height="100%" frameborder="0"></iframe>
  </div>
</div>
<script>
function openFormModal() {{ document.getElementById('form-modal').style.display = 'block'; }}
function closeFormModal() {{ document.getElementById('form-modal').style.display = 'none'; }}
</script>'''
        
        # Drawer/Slide-in embed
        drawer_code = f'''<button onclick="openFormDrawer()" class="form-builder-btn">Open Form</button>
<div id="form-drawer" style="display:none; position:fixed; top:0; right:0; width:400px; max-width:100%; height:100%; background:white; box-shadow:-4px 0 10px rgba(0,0,0,0.1); z-index:9999; transition:transform 0.3s;">
  <button onclick="closeFormDrawer()" style="position:absolute; top:10px; right:10px; background:none; border:none; font-size:24px; cursor:pointer;">&times;</button>
  <iframe src="{form_url}" width="100%" height="100%" frameborder="0"></iframe>
</div>
<script>
function openFormDrawer() {{ document.getElementById('form-drawer').style.display = 'block'; }}
function closeFormDrawer() {{ document.getElementById('form-drawer').style.display = 'none'; }}
</script>'''
        
        # Popup embed
        popup_code = f'''<button onclick="window.open('{form_url}', 'formPopup', 'width=600,height=700,scrollbars=yes')">Open Form</button>'''
        
        return self.success_response(data={
            'form_url': form_url,
            'iframe': {
                'code': iframe_code,
                'description': 'Embed form directly in your page'
            },
            'modal': {
                'code': modal_code,
                'description': 'Open form in a centered modal dialog'
            },
            'drawer': {
                'code': drawer_code,
                'description': 'Slide-in form panel from the right'
            },
            'popup': {
                'code': popup_code,
                'description': 'Open form in a new popup window'
            }
        })

    @action(detail=True, methods=['get'], permission_classes=[])
    def public(self, request, pk=None):
        """
        Get public form data for respondents.
        
        This endpoint processes authentication but doesn't require it by default.
        Enforces access_type restrictions:
        - public: Anyone can access (no auth required)
        - internal: Only authenticated users
        - restricted: Only specific users (in allowed responders list)
        """
        try:
            form = Form.objects.get(pk=pk)
        except Form.DoesNotExist:
            return Response(
                {'success': False, 'error': {'code': 'not_found', 'message': 'Form not found'}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check form status
        if form.status == FormStatus.ARCHIVED:
            return Response(
                {'success': False, 'error': {'code': 'form_archived', 'message': 'This form has been archived and is no longer accepting responses.'}},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if form.status != FormStatus.PUBLISHED:
            return Response(
                {'success': False, 'error': {'code': 'form_not_published', 'message': 'This form is not yet published.'}},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Check if form is accepting responses (date range, submission limit)
        if not form.is_accepting_responses:
            return Response(
                {'success': False, 'error': {'code': 'form_closed', 'message': 'This form is no longer accepting responses.'}},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Enforce access_type restrictions
        if form.access_type == 'internal':
            # Internal: Require authentication
            if not request.user.is_authenticated:
                return Response(
                    {'success': False, 'error': {'code': 'authentication_required', 'message': 'This form requires you to be logged in.'}},
                    status=status.HTTP_401_UNAUTHORIZED
                )
        
        elif form.access_type == 'restricted':
            # Restricted: Check if user is in allowed responders list
            if not request.user.is_authenticated:
                return Response(
                    {'success': False, 'error': {'code': 'authentication_required', 'message': 'This form requires you to be logged in.'}},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            # Check if user is in allowed responders (permission='respond')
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
                return Response(
                    {'success': False, 'error': {'code': 'access_denied', 'message': 'You do not have permission to access this form.'}},
                    status=status.HTTP_403_FORBIDDEN
                )
        
        serializer = FormDetailSerializer(form)
        return self.success_response(data=serializer.data)
    
    def _create_version(self, form, user, description=''):
        """
        Create a version snapshot of the form with race condition handling.
        
        @param form: Form instance.
        @param user: User creating the version.
        @param description: Version description.
        """
        from django.db import IntegrityError
        from django.db.models import Max
        import time
        
        # Retry up to 3 times if we hit a duplicate version number
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with transaction.atomic():
                    # Lock all versions for this form to get accurate max
                    # This prevents race conditions when multiple saves happen simultaneously
                    form.versions.select_for_update().exists()
                    
                    # Get next version number using aggregation (more reliable)
                    max_version = form.versions.aggregate(Max('version_number'))['version_number__max']
                    version_number = (max_version + 1) if max_version is not None else 1
                    
                    # Create snapshot
                    snapshot = FormDetailSerializer(form).data
                    
                    FormVersion.objects.create(
                        form=form,
                        version_number=version_number,
                        snapshot=snapshot,
                        created_by=user,
                        description=description
                    )
                    
                return  # Success, exit function
                
            except IntegrityError as e:
                if attempt < max_retries - 1 and 'Duplicate entry' in str(e):
                    # Another request created the same version number, retry
                    time.sleep(0.05 * (2 ** attempt))  # 50ms, 100ms, 200ms
                    continue
                else:
                    # Out of retries or different error - just log and continue
                    # Don't fail the whole save just because version creation failed
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.warning(f"Failed to create version for form {form.id}: {e}")
                    return


class FormSectionViewSet(SuccessResponseMixin, OrderingMixin, viewsets.ModelViewSet):
    """
    ViewSet for Form Section management.
    
    Nested under forms: /api/forms/{form_id}/sections/
    
    Endpoints:
        GET    /api/forms/{form_id}/sections/           - List sections
        POST   /api/forms/{form_id}/sections/           - Create section
        GET    /api/sections/{id}/                      - Get section
        PUT    /api/sections/{id}/                      - Update section
        DELETE /api/sections/{id}/                      - Delete section
        POST   /api/forms/{form_id}/sections/reorder/   - Reorder sections
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    
    def get_queryset(self):
        """Return sections for the specified form."""
        form_id = self.kwargs.get('form_pk')
        if form_id:
            return FormSection.objects.filter(form_id=form_id)
        return FormSection.objects.all()
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action in ['create', 'update', 'partial_update']:
            return FormSectionCreateSerializer
        if self.action == 'reorder':
            return SectionReorderSerializer
        return FormSectionSerializer
    
    def list(self, request, form_pk=None):
        """List sections for a form."""
        queryset = self.get_queryset().order_by('order_index')
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request, form_pk=None):
        """Create a new section."""
        form = Form.objects.get(pk=form_pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Always calculate the next order_index to avoid duplicates
        from django.db.models import Max
        max_order = form.sections.aggregate(
            max_order=Max('order_index')
        )['max_order']
        # Use explicit None check since 0 is falsy
        next_order = (max_order + 1) if max_order is not None else 0
        serializer.validated_data['order_index'] = next_order
        
        section = serializer.save(form=form)
        
        return self.created_response(
            data=FormSectionSerializer(section).data,
            message='Section created successfully.'
        )
    
    def retrieve(self, request, pk=None, form_pk=None):
        """Get section details."""
        section = self.get_object()
        serializer = FormSectionSerializer(section)
        return self.success_response(data=serializer.data)
    
    def update(self, request, pk=None, form_pk=None, partial=False):
        """Update a section."""
        section = self.get_object()
        serializer = self.get_serializer(section, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=FormSectionSerializer(section).data,
            message='Section updated successfully.'
        )
    
    def destroy(self, request, pk=None, form_pk=None):
        """Delete a section."""
        section = self.get_object()
        section.delete()
        return self.no_content_response()
    
    @action(detail=False, methods=['post'])
    def reorder(self, request, form_pk=None):
        """Reorder sections within a form with deadlock retry."""
        serializer = SectionReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        section_ids = serializer.validated_data['section_ids']
        
        # Retry logic for deadlock handling
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with transaction.atomic():
                    # Lock rows in a consistent order (by ID) to prevent deadlocks
                    FormSection.objects.filter(
                        id__in=section_ids,
                        form_id=form_pk
                    ).select_for_update().order_by('id').exists()
                    
                    # Batch update - more efficient than looping
                    # First, set all to high temporary values
                    for index, section_id in enumerate(section_ids):
                        FormSection.objects.filter(
                            id=section_id,
                            form_id=form_pk
                        ).update(order_index=10000 + index)
                    
                    # Then, set to final values
                    for index, section_id in enumerate(section_ids):
                        FormSection.objects.filter(
                            id=section_id,
                            form_id=form_pk
                        ).update(order_index=index)
                
                return self.success_response(message='Sections reordered successfully.')
                
            except Exception as e:
                if attempt < max_retries - 1 and 'Deadlock' in str(e):
                    # Wait briefly before retrying (exponential backoff)
                    import time
                    time.sleep(0.1 * (2 ** attempt))
                    continue
                else:
                    # Re-raise if not a deadlock or out of retries
                    raise
        
        return self.success_response(message='Sections reordered successfully.')


class QuestionViewSet(SuccessResponseMixin, OrderingMixin, viewsets.ModelViewSet):
    """
    ViewSet for Question management.
    
    Nested under sections: /api/sections/{section_id}/questions/
    
    Endpoints:
        GET    /api/sections/{section_id}/questions/         - List questions
        POST   /api/sections/{section_id}/questions/         - Create question
        GET    /api/questions/{id}/                          - Get question
        PUT    /api/questions/{id}/                          - Update question
        DELETE /api/questions/{id}/                          - Delete question
        POST   /api/sections/{section_id}/questions/reorder/ - Reorder questions
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    
    def get_queryset(self):
        """Return questions for the specified section."""
        section_id = self.kwargs.get('section_pk')
        # For single-object operations (update, delete, retrieve), don't filter by section
        # This allows moving questions between sections
        if section_id and self.action in ['list', 'create']:
            return Question.objects.filter(section_id=section_id)
        return Question.objects.all()
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action in ['create', 'update', 'partial_update']:
            return QuestionCreateSerializer
        if self.action == 'reorder':
            return QuestionReorderSerializer
        return QuestionSerializer
    
    def list(self, request, form_pk=None, section_pk=None):
        """List questions for a section."""
        queryset = self.get_queryset().order_by('order_index')
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request, form_pk=None, section_pk=None):
        """Create a new question."""
        section = FormSection.objects.get(pk=section_pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Always calculate the next order_index to avoid duplicates
        from django.db.models import Max
        max_order = section.questions.aggregate(
            max_order=Max('order_index')
        )['max_order']
        # Use explicit None check since 0 is falsy
        next_order = (max_order + 1) if max_order is not None else 0
        serializer.validated_data['order_index'] = next_order
        
        question = serializer.save(section=section)
        
        return self.created_response(
            data=QuestionSerializer(question).data,
            message='Question created successfully.'
        )
    
    def retrieve(self, request, pk=None, form_pk=None, section_pk=None):
        """Get question details."""
        question = self.get_object()
        serializer = QuestionSerializer(question)
        return self.success_response(data=serializer.data)
    
    def update(self, request, pk=None, form_pk=None, section_pk=None, partial=False):
        """Update a question."""
        import logging
        logger = logging.getLogger(__name__)
        question = self.get_object()
        logger.info(f"🔄 [Question Update] Q{pk} - Received data: {request.data}")
        logger.info(f"🔍 [Question Update] Q{pk} - Config in request: {request.data.get('config', {})}")
        logger.info(f"🔍 [Question Update] Q{pk} - datasource_column: {request.data.get('config', {}).get('datasource_column')}")
        serializer = self.get_serializer(question, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        
        # If section_pk is provided and different from current, move to new section
        if section_pk and str(question.section_id) != str(section_pk):
            new_section = FormSection.objects.get(pk=section_pk)
            serializer.save(section=new_section)
        else:
            serializer.save()
        
        # Refresh from DB to get updated data
        question.refresh_from_db()
        logger.info(f"✅ [Question Update] Q{pk} - After save config: {question.config}")
        logger.info(f"✅ [Question Update] Q{pk} - After save datasource_column: {question.config.get('datasource_column')}")
        
        return self.success_response(
            data=QuestionSerializer(question).data,
            message='Question updated successfully.'
        )
    
    def destroy(self, request, pk=None, form_pk=None, section_pk=None):
        """Delete a question."""
        question = self.get_object()
        question.delete()
        return self.no_content_response()
    
    @action(detail=False, methods=['post'])
    def reorder(self, request, form_pk=None, section_pk=None):
        """Reorder questions within a section with deadlock retry."""
        serializer = QuestionReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        question_ids = serializer.validated_data['question_ids']
        
        # Retry logic for deadlock handling
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with transaction.atomic():
                    # Lock rows in a consistent order (by ID) to prevent deadlocks
                    Question.objects.filter(
                        id__in=question_ids,
                        section_id=section_pk
                    ).select_for_update().order_by('id').exists()
                    
                    # Batch update - more efficient than looping
                    # First, set all to high temporary values
                    for index, question_id in enumerate(question_ids):
                        Question.objects.filter(
                            id=question_id,
                            section_id=section_pk
                        ).update(order_index=10000 + index)
                    
                    # Then, set to final values
                    for index, question_id in enumerate(question_ids):
                        Question.objects.filter(
                            id=question_id,
                            section_id=section_pk
                        ).update(order_index=index)
                
                return self.success_response(message='Questions reordered successfully.')
                
            except Exception as e:
                if attempt < max_retries - 1 and 'Deadlock' in str(e):
                    # Wait briefly before retrying (exponential backoff)
                    import time
                    time.sleep(0.1 * (2 ** attempt))
                    continue
                else:
                    # Re-raise if not a deadlock or out of retries
                    raise
        
        return self.success_response(message='Questions reordered successfully.')


class FormShareViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for Form Share management.
    
    Nested under forms: /api/forms/{form_id}/shares/
    
    Endpoints:
        GET    /api/forms/{form_id}/shares/     - List shares
        POST   /api/forms/{form_id}/shares/     - Share form with user
        DELETE /api/forms/{form_id}/shares/{id}/ - Remove share
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    
    def get_queryset(self):
        """Return shares for the specified form."""
        form_id = self.kwargs.get('form_pk')
        if form_id:
            return FormShare.objects.filter(form_id=form_id)
        return FormShare.objects.none()
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'create':
            return FormShareCreateSerializer
        return FormShareSerializer
    
    def get_serializer_context(self):
        """Add form to serializer context."""
        context = super().get_serializer_context()
        form_pk = self.kwargs.get('form_pk')
        if form_pk:
            context['form'] = Form.objects.get(pk=form_pk)
        return context
    
    def list(self, request, form_pk=None):
        """List shares for a form."""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request, form_pk=None):
        """Share form with a user."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        share = serializer.save()
        
        return self.created_response(
            data=FormShareSerializer(share).data,
            message='Form shared successfully.'
        )
    
    def destroy(self, request, pk=None, form_pk=None):
        """Remove a share."""
        share = self.get_object()
        share.delete()
        return self.no_content_response()


class FormVersionViewSet(SuccessResponseMixin, viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for Form Version history (undo/redo).
    
    Nested under forms: /api/forms/{form_id}/versions/
    
    Endpoints:
        GET  /api/forms/{form_id}/versions/         - List versions
        GET  /api/forms/{form_id}/versions/{id}/    - Get version
        POST /api/forms/{form_id}/versions/{id}/restore/ - Restore version
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    serializer_class = FormVersionSerializer
    
    def get_queryset(self):
        """Return versions for the specified form."""
        form_id = self.kwargs.get('form_pk')
        if form_id:
            return FormVersion.objects.filter(form_id=form_id)
        return FormVersion.objects.none()
    
    def list(self, request, form_pk=None):
        """List versions for a form."""
        queryset = self.get_queryset().order_by('-version_number')[:50]
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def retrieve(self, request, pk=None, form_pk=None):
        """Get version details."""
        version = self.get_object()
        serializer = self.get_serializer(version)
        return self.success_response(data=serializer.data)
    
    @action(detail=True, methods=['post'])
    def restore(self, request, pk=None, form_pk=None):
        """
        Restore form to a previous version.
        
        Restores the form state from the version snapshot.
        """
        version = self.get_object()
        form = Form.objects.get(pk=form_pk)
        snapshot = version.snapshot
        
        with transaction.atomic():
            # Update form fields
            form.title = snapshot.get('title', form.title)
            form.description = snapshot.get('description', form.description)
            form.mode = snapshot.get('mode', form.mode)
            form.theme_config = snapshot.get('theme_config', form.theme_config)
            form.welcome_screen = snapshot.get('welcome_screen', form.welcome_screen)
            form.thank_you_screen = snapshot.get('thank_you_screen', form.thank_you_screen)
            form.save()
            
            # Delete current sections and questions
            form.sections.all().delete()
            
            # Restore sections and questions from snapshot
            for section_data in snapshot.get('sections', []):
                section = FormSection.objects.create(
                    form=form,
                    title=section_data.get('title', ''),
                    description=section_data.get('description', ''),
                    mode=section_data.get('mode', 'traditional'),
                    is_visible=section_data.get('is_visible', True),
                    order_index=section_data.get('order_index', 0),
                )
                
                for question_data in section_data.get('questions', []):
                    question = Question.objects.create(
                        section=section,
                        type=question_data.get('type'),
                        label=question_data.get('label', ''),
                        description=question_data.get('description', ''),
                        required=question_data.get('required', False),
                        config=question_data.get('config', {}),
                        datasource_id=question_data.get('datasource_id'),
                        is_visible=question_data.get('is_visible', True),
                        order_index=question_data.get('order_index', 0),
                    )
                    
                    for option_data in question_data.get('options', []):
                        QuestionOption.objects.create(
                            question=question,
                            label=option_data.get('label', ''),
                            value=option_data.get('value', ''),
                            image_url=option_data.get('image_url'),
                            order_index=option_data.get('order_index', 0),
                        )
            
            # Create new version for the restore action
            last_version = form.versions.order_by('-version_number').first()
            new_version_number = (last_version.version_number + 1) if last_version else 1
            
            FormVersion.objects.create(
                form=form,
                version_number=new_version_number,
                snapshot=FormDetailSerializer(form).data,
                created_by=request.user,
                description=f'Restored to version {version.version_number}'
            )
        
        return self.success_response(
            data=FormDetailSerializer(form).data,
            message=f'Form restored to version {version.version_number}.'
        )


class BuilderMediaUploadView(APIView):
    """
    Upload endpoint for builder media (images, videos).
    
    Used by the form builder for content block media uploads.
    Does not require a form slug since it's for building forms, not responses.
    Automatically resizes images to optimize storage and performance.
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    parser_classes = [MultiPartParser, FormParser]
    
    def _resize_image(self, image_file, max_dimension=1200):
        """
        Resize an image to fit within max_dimension while maintaining aspect ratio.
        
        Args:
            image_file: The uploaded file
            max_dimension: Maximum width or height in pixels
            
        Returns:
            BytesIO object containing the resized image
        """
        try:
            # Open image
            img = Image.open(image_file)
            
            # Convert RGBA to RGB if necessary (for JPEG compatibility)
            if img.mode in ('RGBA', 'LA', 'P'):
                # Create a white background
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = background
            
            # Get original dimensions
            width, height = img.size
            
            # Calculate new dimensions maintaining aspect ratio
            if width > max_dimension or height > max_dimension:
                if width > height:
                    new_width = max_dimension
                    new_height = int((max_dimension / width) * height)
                else:
                    new_height = max_dimension
                    new_width = int((max_dimension / height) * width)
                
                # Resize with high-quality resampling
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Save to BytesIO
            output = BytesIO()
            # Use JPEG for better compression, quality 85 is a good balance
            img.save(output, format='JPEG', quality=85, optimize=True)
            output.seek(0)
            
            return output, 'jpg'
            
        except Exception as e:
            # If resizing fails, return original
            image_file.seek(0)
            return image_file, image_file.name.rsplit('.', 1)[-1].lower()
    
    def post(self, request):
        """Upload an image or video file with automatic resizing for images."""
        file = request.FILES.get('file')
        media_type = request.data.get('type', 'image')  # 'image' or 'video'
        
        if not file:
            return Response(
                {'success': False, 'message': 'No file provided'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate file type
        ext = file.name.rsplit('.', 1)[-1].lower() if '.' in file.name else ''
        
        if media_type == 'image':
            allowed_extensions = ['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg']
            max_size = 5 * 1024 * 1024  # 5MB
        elif media_type == 'video':
            allowed_extensions = ['mp4', 'webm', 'ogg', 'mov', 'avi']
            max_size = 50 * 1024 * 1024  # 50MB
        else:
            return Response(
                {'success': False, 'message': 'Invalid media type'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if ext not in allowed_extensions:
            return Response(
                {'success': False, 'message': f'File type .{ext} is not allowed. Allowed: {", ".join(allowed_extensions)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if file.size > max_size:
            return Response(
                {'success': False, 'message': f'File size exceeds maximum of {max_size // (1024 * 1024)}MB'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Generate unique filename
        file_uuid = uuid.uuid4()
        
        # Create upload directory
        upload_dir = os.path.join(settings.MEDIA_ROOT, 'builder', media_type)
        os.makedirs(upload_dir, exist_ok=True)
        
        # Process image (resize) or save video directly
        if media_type == 'image' and ext not in ['svg', 'gif']:  # Don't resize SVG or GIF
            processed_file, final_ext = self._resize_image(file, max_dimension=1200)
            stored_filename = f"{file_uuid}.{final_ext}"
        else:
            processed_file = file
            stored_filename = f"{file_uuid}.{ext}"
        
        # Save file
        file_path = os.path.join('builder', media_type, stored_filename)
        full_path = os.path.join(settings.MEDIA_ROOT, file_path)
        
        md5 = hashlib.md5()
        final_size = 0
        
        with open(full_path, 'wb') as dest:
            if hasattr(processed_file, 'chunks'):
                # Django UploadedFile
                for chunk in processed_file.chunks():
                    md5.update(chunk)
                    dest.write(chunk)
                    final_size += len(chunk)
            else:
                # BytesIO from resize
                content = processed_file.read()
                md5.update(content)
                dest.write(content)
                final_size = len(content)
        
        # Return file URL
        file_url = f"{settings.MEDIA_URL}{file_path}".replace('\\', '/')
        
        return Response({
            'success': True,
            'message': f'{media_type.capitalize()} uploaded successfully',
            'data': {
                'url': file_url,
                'filename': file.name,
                'size': final_size,
                'checksum': md5.hexdigest()
            }
        }, status=status.HTTP_201_CREATED)

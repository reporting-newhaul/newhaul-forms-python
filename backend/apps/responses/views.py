# =============================================================================
# Form Builder - Response Views
# Created: 2025-12-07
# Description: API views for form responses and file uploads
# =============================================================================
"""
Response collection API views.

Provides ViewSets for:
- Form response submission (public)
- Response listing and management (authenticated)
- File uploads
- Draft/resume functionality
"""

import hashlib
import os
import uuid
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.core.mixins import SuccessResponseMixin
from apps.core.permissions import IsDesigner, IsAdmin
from apps.forms.models import Form, FormStatus
from .models import FormResponse, ResponseAnswer, FileUpload, ResponseStatus
from .serializers import (
    FormResponseListSerializer,
    FormResponseDetailSerializer,
    FormResponseSubmitSerializer,
    FormResponseDraftSerializer,
    FileUploadSerializer,
)


class FormResponseViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for form response management.
    
    For form designers/admins to view and manage responses.
    
    Endpoints:
        GET    /api/forms/{form_id}/responses/     - List responses
        GET    /api/responses/{id}/                - Get response details
        DELETE /api/responses/{id}/                - Delete response
        GET    /api/responses/{id}/export/         - Export single response
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status']
    ordering_fields = ['created_at', 'submitted_at']
    ordering = ['-submitted_at']
    
    def get_queryset(self):
        """Return responses for forms owned by the user."""
        user = self.request.user
        
        # Filter by form_id if in nested route
        form_pk = self.kwargs.get('form_pk')
        
        queryset = FormResponse.objects.select_related('form', 'respondent')
        
        if form_pk:
            queryset = queryset.filter(form_id=form_pk)
        
        # Admin can see all, designers only their forms
        if user.role != 'admin':
            queryset = queryset.filter(form__owner=user)
        
        return queryset
    
    def get_serializer_class(self):
        if self.action == 'list':
            return FormResponseListSerializer
        return FormResponseDetailSerializer
    
    def list(self, request, *args, **kwargs):
        """List responses with pagination."""
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            # Wrap pagination in success response format
            paginated_data = self.paginator.get_paginated_response(serializer.data).data
            return self.success_response(data=paginated_data)
        
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data={'results': serializer.data, 'count': len(serializer.data)})
    
    def retrieve(self, request, *args, **kwargs):
        """Get response details with all answers."""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return self.success_response(data=serializer.data)
    
    def destroy(self, request, *args, **kwargs):
        """Delete a response."""
        instance = self.get_object()
        instance.delete()
        return self.no_content_response()
    
    @action(detail=True, methods=['get'])
    def export(self, request, pk=None):
        """Export single response as JSON."""
        instance = self.get_object()
        serializer = FormResponseDetailSerializer(instance)
        return self.success_response(data=serializer.data)


class PublicFormSubmitView(SuccessResponseMixin, APIView):
    """
    Public endpoint for form submission.
    
    Allows anyone to submit responses to published forms.
    No authentication required for public forms.
    
    Endpoints:
        POST /api/forms/{form_id}/submit/           - Submit response
        POST /api/forms/{form_id}/draft/            - Save draft
        GET  /api/forms/{form_id}/resume/{token}/   - Resume draft
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    def post(self, request, form_id):
        """
        Submit a complete form response.
        
        @param request: The HTTP request object.
        @param form_id: ID of the form to submit to.
        @return: Response with submission confirmation.
        """
        # Get the form
        form = get_object_or_404(Form, id=form_id)
        
        # Check if form is accepting responses
        if form.status != FormStatus.PUBLISHED:
            return Response(
                {
                    'success': False,
                    'error': {
                        'code': 'form_not_published',
                        'message': 'This form is not accepting responses.'
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not form.is_accepting_responses:
            return Response(
                {
                    'success': False,
                    'error': {
                        'code': 'form_closed',
                        'message': 'This form is no longer accepting responses.'
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate and save
        serializer = FormResponseSubmitSerializer(
            data=request.data,
            context={'form': form, 'request': request}
        )
        serializer.is_valid(raise_exception=True)
        response_obj = serializer.save()
        
        return self.created_response(
            data={
                'response_id': response_obj.id,
                'submitted_at': response_obj.submitted_at.isoformat(),
            },
            message='Response submitted successfully.'
        )


class PublicFormDraftView(SuccessResponseMixin, APIView):
    """
    Public endpoint for saving draft responses.
    
    Allows saving partial progress without full validation.
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    def post(self, request, form_id):
        """
        Save a draft response.
        
        @param request: The HTTP request object.
        @param form_id: ID of the form.
        @return: Response with resume token.
        """
        form = get_object_or_404(Form, id=form_id, status=FormStatus.PUBLISHED)
        
        resume_token = request.data.get('resume_token', '')
        
        serializer = FormResponseDraftSerializer(
            data=request.data,
            context={
                'form': form,
                'request': request,
                'resume_token': resume_token
            }
        )
        serializer.is_valid(raise_exception=True)
        response_obj = serializer.save()
        
        return self.success_response(
            data={
                'resume_token': response_obj.resume_token,
                'saved_at': response_obj.updated_at.isoformat(),
            },
            message='Draft saved successfully.'
        )


class PublicFormResumeView(SuccessResponseMixin, APIView):
    """
    Public endpoint for resuming draft responses.
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    def get(self, request, form_id, token):
        """
        Get a draft response by resume token.
        
        @param request: The HTTP request object.
        @param form_id: ID of the form.
        @param token: Resume token.
        @return: Response with saved answers.
        """
        form = get_object_or_404(Form, id=form_id)
        
        try:
            response = FormResponse.objects.get(
                form=form,
                resume_token=token,
                status__in=[ResponseStatus.DRAFT, ResponseStatus.PARTIAL]
            )
        except FormResponse.DoesNotExist:
            return Response(
                {
                    'success': False,
                    'error': {
                        'code': 'not_found',
                        'message': 'No draft found with this token.'
                    }
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Build answers dict
        answers = {}
        for answer in response.answers.all():
            if answer.values:
                answers[answer.question_id] = answer.values
            else:
                answers[answer.question_id] = answer.value
        
        return self.success_response(
            data={
                'resume_token': response.resume_token,
                'answers': answers,
                'metadata': response.metadata,
                'started_at': response.created_at.isoformat(),
            }
        )


class FileUploadView(SuccessResponseMixin, APIView):
    """
    Endpoint for file uploads during form submission.
    
    Files are uploaded immediately and associated with responses later.
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request, form_id):
        """
        Upload a file.
        
        @param request: The HTTP request object.
        @param form_id: ID of the form.
        @return: Response with file metadata.
        """
        form = get_object_or_404(Form, id=form_id, status=FormStatus.PUBLISHED)
        
        file = request.FILES.get('file')
        question_id = request.data.get('question_id')
        
        if not file:
            return Response(
                {
                    'success': False,
                    'error': {
                        'code': 'no_file',
                        'message': 'No file provided.'
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check file size
        max_size = getattr(settings, 'MAX_FILE_SIZE', 5 * 1024 * 1024)  # 5MB default
        if file.size > max_size:
            return Response(
                {
                    'success': False,
                    'error': {
                        'code': 'file_too_large',
                        'message': f'File size exceeds maximum of {max_size // (1024 * 1024)}MB.'
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check file extension
        ext = file.name.rsplit('.', 1)[-1].lower() if '.' in file.name else ''
        allowed_extensions = getattr(
            settings, 
            'ALLOWED_FILE_EXTENSIONS', 
            ['jpg', 'jpeg', 'png', 'gif', 'pdf', 'doc', 'docx', 'xls', 'xlsx']
        )
        
        if ext not in allowed_extensions:
            return Response(
                {
                    'success': False,
                    'error': {
                        'code': 'invalid_file_type',
                        'message': f'File type .{ext} is not allowed.'
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Generate unique filename
        file_uuid = uuid.uuid4()
        stored_filename = f"{file_uuid}.{ext}"
        
        # Create subdirectory based on form ID
        upload_dir = os.path.join(settings.MEDIA_ROOT, 'responses', str(form_id))
        os.makedirs(upload_dir, exist_ok=True)
        
        file_path = os.path.join('responses', str(form_id), stored_filename)
        full_path = os.path.join(settings.MEDIA_ROOT, file_path)
        
        # Calculate checksum and save file
        md5 = hashlib.md5()
        with open(full_path, 'wb') as dest:
            for chunk in file.chunks():
                md5.update(chunk)
                dest.write(chunk)
        
        # Create file record
        upload = FileUpload.objects.create(
            question_id=question_id if question_id else None,
            uploaded_by=request.user if request.user.is_authenticated else None,
            original_filename=file.name,
            stored_filename=stored_filename,
            file_path=file_path,
            file_size=file.size,
            mime_type=file.content_type or 'application/octet-stream',
            checksum=md5.hexdigest()
        )
        
        return self.created_response(
            data=FileUploadSerializer(upload).data,
            message='File uploaded successfully.'
        )

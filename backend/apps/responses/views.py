# =============================================================================
# Form Builder - Response Views
# Updated: 2025-12-08
# Changes: Fixed analytics endpoint to return submitted_count, fixed dropoff structure
# =============================================================================
"""
Response management API views.

Provides ViewSets for:
- Response listing and management
- Export to CSV, XLSX, JSON
- Analytics and charts
- Drop-off analysis
"""

import csv
import hashlib
import json
import os
import uuid
from io import BytesIO, StringIO
from datetime import timedelta
from collections import Counter

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.http import HttpResponse
from django.db.models import Count, Avg, F, Q
from django.db.models.functions import TruncDate, TruncHour
from django.utils import timezone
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
from apps.forms.models import Form, FormStatus, Question, QuestionType
from .models import FormResponse, ResponseAnswer, FileUpload, ResponseStatus
from .serializers import (
    FormResponseListSerializer,
    FormResponseDetailSerializer,
    FormResponseSubmitSerializer,
    FormResponseDraftSerializer,
    FormResponseEditSerializer,
    FileUploadSerializer,
)


class FormResponseViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for form response management.
    
    For form designers/admins to view and manage responses.
    
    Endpoints:
        GET    /api/forms/{form_id}/responses/          - List responses
        GET    /api/responses/{id}/                     - Get response details
        PATCH  /api/responses/{id}/                     - Edit response (admin)
        DELETE /api/responses/{id}/                     - Delete response
        GET    /api/forms/{form_id}/responses/export/csv/   - Export CSV
        GET    /api/forms/{form_id}/responses/export/xlsx/  - Export Excel
        GET    /api/forms/{form_id}/responses/export/json/  - Export JSON
        GET    /api/forms/{form_id}/responses/analytics/    - Get analytics
        GET    /api/forms/{form_id}/responses/dropoff/      - Drop-off analysis
        GET    /api/forms/{form_id}/responses/charts/       - Question charts
    """
    
    permission_classes = [IsAuthenticated, IsDesigner]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status']
    ordering_fields = ['created_at', 'submitted_at']
    ordering = ['-submitted_at']
    
    def get_queryset(self):
        """Return responses for forms owned by the user."""
        user = self.request.user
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
        if self.action in ['update', 'partial_update']:
            return FormResponseEditSerializer
        return FormResponseDetailSerializer
    
    def list(self, request, *args, **kwargs):
        """List responses with pagination."""
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            # get_paginated_response already wraps in success/data format
            return self.paginator.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data={'results': serializer.data, 'count': len(serializer.data)})
    
    def retrieve(self, request, *args, **kwargs):
        """Get response details with all answers."""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return self.success_response(data=serializer.data)
    
    def update(self, request, pk=None, form_pk=None, partial=False):
        """Update/edit a response (admin only)."""
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=FormResponseDetailSerializer(instance).data,
            message='Response updated successfully.'
        )
    
    def destroy(self, request, *args, **kwargs):
        """Delete a response."""
        instance = self.get_object()
        instance.delete()
        return self.no_content_response()
    
    @action(detail=False, methods=['get'], url_path='export/csv')
    def export_csv(self, request, form_pk=None):
        """Export all responses as CSV."""
        form = get_object_or_404(Form, pk=form_pk)
        responses = self.get_queryset().filter(status=ResponseStatus.SUBMITTED)
        
        # Get all questions
        questions = Question.objects.filter(
            section__form=form
        ).exclude(
            type__in=[QuestionType.SECTION_HEADER, QuestionType.CONTENT_IMAGE, 
                      QuestionType.CONTENT_VIDEO, QuestionType.CONTENT_HTML]
        ).order_by('section__order_index', 'order_index')
        
        # Create CSV
        output = StringIO()
        writer = csv.writer(output)
        
        # Header row
        headers = ['Response ID', 'Submitted At', 'Respondent', 'IP Address']
        for q in questions:
            headers.append(q.label)
        writer.writerow(headers)
        
        # Data rows
        for resp in responses.prefetch_related('answers'):
            answers_dict = {a.question_id: a for a in resp.answers.all()}
            
            row = [
                str(resp.id),
                resp.submitted_at.isoformat() if resp.submitted_at else '',
                resp.respondent.email if resp.respondent else 'Anonymous',
                resp.ip_address or ''
            ]
            
            for q in questions:
                answer = answers_dict.get(q.id)
                if answer:
                    row.append(answer.display_value)
                else:
                    row.append('')
            
            writer.writerow(row)
        
        # Create response
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{form.title}_responses.csv"'
        return response
    
    @action(detail=False, methods=['get'], url_path='export/xlsx')
    def export_xlsx(self, request, form_pk=None):
        """Export all responses as Excel."""
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill
        except ImportError:
            return self.error_response(
                message='Excel export requires openpyxl. Install with: pip install openpyxl',
                status_code=status.HTTP_501_NOT_IMPLEMENTED
            )
        
        form = get_object_or_404(Form, pk=form_pk)
        responses = self.get_queryset().filter(status=ResponseStatus.SUBMITTED)
        
        # Get all questions
        questions = Question.objects.filter(
            section__form=form
        ).exclude(
            type__in=[QuestionType.SECTION_HEADER, QuestionType.CONTENT_IMAGE, 
                      QuestionType.CONTENT_VIDEO, QuestionType.CONTENT_HTML]
        ).order_by('section__order_index', 'order_index')
        
        # Create workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Responses'
        
        # Header row
        headers = ['Response ID', 'Submitted At', 'Respondent', 'IP Address']
        for q in questions:
            headers.append(q.label)
        
        # Style header
        header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
        header_font = Font(color='FFFFFF', bold=True)
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
        
        # Data rows
        for row_num, resp in enumerate(responses.prefetch_related('answers'), 2):
            answers_dict = {a.question_id: a for a in resp.answers.all()}
            
            ws.cell(row=row_num, column=1, value=str(resp.id))
            ws.cell(row=row_num, column=2, value=resp.submitted_at.isoformat() if resp.submitted_at else '')
            ws.cell(row=row_num, column=3, value=resp.respondent.email if resp.respondent else 'Anonymous')
            ws.cell(row=row_num, column=4, value=resp.ip_address or '')
            
            for col, q in enumerate(questions, 5):
                answer = answers_dict.get(q.id)
                ws.cell(row=row_num, column=col, value=answer.display_value if answer else '')
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            ws.column_dimensions[column_letter].width = min(max_length + 2, 50)
        
        # Create response
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{form.title}_responses.xlsx"'
        return response
    
    @action(detail=False, methods=['get'], url_path='export/json')
    def export_json(self, request, form_pk=None):
        """Export all responses as JSON."""
        responses = self.get_queryset().filter(status=ResponseStatus.SUBMITTED)
        serializer = FormResponseDetailSerializer(responses, many=True)
        
        response = HttpResponse(
            json.dumps(serializer.data, indent=2),
            content_type='application/json'
        )
        response['Content-Disposition'] = f'attachment; filename="responses.json"'
        return response
    
    @action(detail=False, methods=['get'])
    def analytics(self, request, form_pk=None):
        """Get response analytics for a form."""
        form = get_object_or_404(Form, pk=form_pk)
        responses = self.get_queryset()
        
        # Basic counts
        total = responses.count()
        submitted = responses.filter(status=ResponseStatus.SUBMITTED).count()
        drafts = responses.filter(status__in=[ResponseStatus.DRAFT, ResponseStatus.PARTIAL]).count()
        
        # Completion rate
        completion_rate = (submitted / total * 100) if total > 0 else 0
        
        # Average completion time (seconds)
        submitted_responses = responses.filter(
            status=ResponseStatus.SUBMITTED,
            submitted_at__isnull=False
        )
        avg_time = None
        if submitted_responses.exists():
            times = [r.completion_time for r in submitted_responses if r.completion_time]
            if times:
                avg_time = sum(times) / len(times)
        
        # Responses over time (last 30 days)
        thirty_days_ago = timezone.now() - timedelta(days=30)
        responses_by_day = responses.filter(
            created_at__gte=thirty_days_ago
        ).annotate(
            date=TruncDate('created_at')
        ).values('date').annotate(
            count=Count('id')
        ).order_by('date')
        
        # Peak hours
        responses_by_hour = responses.annotate(
            hour=TruncHour('created_at')
        ).values('hour').annotate(
            count=Count('id')
        ).order_by('-count')[:5]
        
        return self.success_response(data={
            'total_responses': total,
            'submitted_count': submitted,
            'drafts': drafts,
            'completion_rate': round(completion_rate, 1),
            'avg_completion_time': round(avg_time, 1) if avg_time else None,
            'responses_by_day': list(responses_by_day),
            'peak_hours': list(responses_by_hour)
        })
    
    @action(detail=False, methods=['get'])
    def dropoff(self, request, form_pk=None):
        """
        Analyze where users abandon the form.
        
        Shows which questions have the highest drop-off rate.
        """
        form = get_object_or_404(Form, pk=form_pk)
        
        # Get all questions
        questions = Question.objects.filter(
            section__form=form
        ).exclude(
            type__in=[QuestionType.SECTION_HEADER, QuestionType.CONTENT_IMAGE,
                      QuestionType.CONTENT_VIDEO, QuestionType.CONTENT_HTML]
        ).order_by('section__order_index', 'order_index')
        
        # Count answers per question
        total_responses = self.get_queryset().count()
        
        dropoff_data = []
        prev_answered = total_responses
        
        for q in questions:
            answered = ResponseAnswer.objects.filter(
                question=q,
                response__form=form
            ).exclude(value='', values=[]).count()
            
            dropoff = prev_answered - answered if prev_answered > 0 else 0
            dropoff_rate = (dropoff / prev_answered * 100) if prev_answered > 0 else 0
            
            dropoff_data.append({
                'question_id': q.id,
                'question_label': q.label,
                'question_type': q.type,
                'answered_count': answered,
                'dropoff_count': dropoff,
                'dropoff_rate': round(dropoff_rate, 1)
            })
            
            prev_answered = answered
        
        return self.success_response(data={
            'dropoff': {
                'total_started': total_responses,
                'questions': dropoff_data
            }
        })
    
    @action(detail=False, methods=['get'])
    def charts(self, request, form_pk=None):
        """
        Get chart data for choice-based questions.
        
        Returns aggregated counts for radio, checkbox, dropdown questions.
        """
        form = get_object_or_404(Form, pk=form_pk)
        
        # Get choice questions
        choice_types = [
            QuestionType.RADIO, QuestionType.CHECKBOX,
            QuestionType.DROPDOWN, QuestionType.IMAGE_CHOICE
        ]
        
        questions = Question.objects.filter(
            section__form=form,
            type__in=choice_types
        ).order_by('section__order_index', 'order_index')
        
        charts_data = []
        
        for q in questions:
            answers = ResponseAnswer.objects.filter(
                question=q,
                response__form=form,
                response__status=ResponseStatus.SUBMITTED
            )
            
            # Count values
            value_counts = Counter()
            for answer in answers:
                if answer.values:
                    for v in answer.values:
                        value_counts[str(v)] += 1
                elif answer.value:
                    value_counts[answer.value] += 1
            
            # Build chart data
            labels = list(value_counts.keys())
            data = list(value_counts.values())
            
            charts_data.append({
                'question_id': q.id,
                'question_label': q.label,
                'question_type': q.type,
                'chart_type': 'pie' if q.type == QuestionType.RADIO else 'bar',
                'labels': labels,
                'data': data,
                'total': sum(data)
            })
        
        return self.success_response(data=charts_data)


class PublicFormSubmitView(SuccessResponseMixin, APIView):
    """
    Public endpoint for form submission.
    
    Supports optional authentication for internal/restricted forms.
    Uses SessionAuthentication to work with Django session from the UI.
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []  # Will check auth manually in post() method
    
    def post(self, request, slug):
        """Submit a complete form response."""
        from apps.forms.models import FormShare
        
        form = get_object_or_404(Form, slug=slug)
        
        if form.status != FormStatus.PUBLISHED:
            return Response(
                {'success': False, 'error': {'code': 'form_not_published', 'message': 'This form is not accepting responses.'}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not form.is_accepting_responses:
            return Response(
                {'success': False, 'error': {'code': 'form_closed', 'message': 'This form is no longer accepting responses.'}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check access control
        if form.access_type == 'internal':
            if not request.user or not request.user.is_authenticated:
                return Response(
                    {'success': False, 'error': {'code': 'authentication_required', 'message': 'This form requires authentication.'}},
                    status=status.HTTP_401_UNAUTHORIZED
                )
        
        elif form.access_type == 'restricted':
            if not request.user or not request.user.is_authenticated:
                return Response(
                    {'success': False, 'error': {'code': 'authentication_required', 'message': 'This form requires authentication.'}},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            # Check if user has respond permission
            has_respond_access = FormShare.objects.filter(
                form=form,
                user=request.user,
                permission='respond'
            ).exists()
            
            is_owner_or_admin = (
                form.owner == request.user or 
                request.user.is_staff or 
                request.user.is_superuser
            )
            
            if not (has_respond_access or is_owner_or_admin):
                return Response(
                    {'success': False, 'error': {'code': 'access_denied', 'message': 'You do not have permission to submit to this form.'}},
                    status=status.HTTP_403_FORBIDDEN
                )
        
        serializer = FormResponseSubmitSerializer(data=request.data, context={'form': form, 'request': request})
        serializer.is_valid(raise_exception=True)
        response_obj = serializer.save()
        
        return self.created_response(
            data={'response_id': response_obj.id, 'submitted_at': response_obj.submitted_at.isoformat()},
            message='Response submitted successfully.'
        )


class PublicFormDraftView(SuccessResponseMixin, APIView):
    """Public endpoint for saving draft responses."""
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    def post(self, request, slug):
        """Save a draft response."""
        form = get_object_or_404(Form, slug=slug, status=FormStatus.PUBLISHED)
        resume_token = request.data.get('resume_token', '')
        
        serializer = FormResponseDraftSerializer(
            data=request.data,
            context={'form': form, 'request': request, 'resume_token': resume_token}
        )
        serializer.is_valid(raise_exception=True)
        response_obj = serializer.save()
        
        return self.success_response(
            data={'resume_token': response_obj.resume_token, 'saved_at': response_obj.updated_at.isoformat()},
            message='Draft saved successfully.'
        )


class PublicFormResumeView(SuccessResponseMixin, APIView):
    """Public endpoint for resuming draft responses."""
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    def get(self, request, slug, token):
        """Get a draft response by resume token."""
        form = get_object_or_404(Form, slug=slug)
        
        try:
            response = FormResponse.objects.get(
                form=form, resume_token=token,
                status__in=[ResponseStatus.DRAFT, ResponseStatus.PARTIAL]
            )
        except FormResponse.DoesNotExist:
            return Response(
                {'success': False, 'error': {'code': 'not_found', 'message': 'No draft found with this token.'}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        answers = {}
        for answer in response.answers.all():
            answers[answer.question_id] = answer.values if answer.values else answer.value
        
        return self.success_response(data={
            'resume_token': response.resume_token,
            'answers': answers,
            'metadata': response.metadata,
            'started_at': response.created_at.isoformat()
        })


class FileUploadView(SuccessResponseMixin, APIView):
    """Endpoint for file uploads during form submission."""
    
    permission_classes = [AllowAny]
    authentication_classes = []
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request, slug):
        """Upload a file."""
        form = get_object_or_404(Form, slug=slug, status=FormStatus.PUBLISHED)
        
        file = request.FILES.get('file')
        question_id = request.data.get('question_id')
        
        if not file:
            return Response(
                {'success': False, 'error': {'code': 'no_file', 'message': 'No file provided.'}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        max_size = getattr(settings, 'MAX_FILE_SIZE', 5 * 1024 * 1024)
        if file.size > max_size:
            return Response(
                {'success': False, 'error': {'code': 'file_too_large', 'message': f'File size exceeds maximum of {max_size // (1024 * 1024)}MB.'}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        ext = file.name.rsplit('.', 1)[-1].lower() if '.' in file.name else ''
        allowed_extensions = getattr(settings, 'ALLOWED_FILE_EXTENSIONS', ['jpg', 'jpeg', 'png', 'gif', 'pdf', 'doc', 'docx', 'xls', 'xlsx'])
        
        if ext not in allowed_extensions:
            return Response(
                {'success': False, 'error': {'code': 'invalid_file_type', 'message': f'File type .{ext} is not allowed.'}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        file_uuid = uuid.uuid4()
        stored_filename = f"{file_uuid}.{ext}"
        upload_dir = os.path.join(settings.MEDIA_ROOT, 'responses', str(form.id))
        os.makedirs(upload_dir, exist_ok=True)
        
        file_path = os.path.join('responses', str(form.id), stored_filename)
        full_path = os.path.join(settings.MEDIA_ROOT, file_path)
        
        md5 = hashlib.md5()
        with open(full_path, 'wb') as dest:
            for chunk in file.chunks():
                md5.update(chunk)
                dest.write(chunk)
        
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
        
        return self.created_response(data=FileUploadSerializer(upload).data, message='File uploaded successfully.')

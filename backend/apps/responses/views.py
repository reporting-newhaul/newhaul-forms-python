# =============================================================================
# Form Builder - Response Views
# Updated: 2026-02-16
# Changes:
# - Added required file upload validation in finalize endpoint (2026-02-16)
#   * Checks that all required file_upload questions have uploaded files
#   * Returns 400 error with missing file names if validation fails
#   * Closes backend gap where file_upload required check was skipped at submit time
# - Added view-config endpoint for customisable response list columns per form (2026-02-10)
#   * GET /api/forms/{id}/responses/view-config/ returns saved config + available questions
#   * PATCH /api/forms/{id}/responses/view-config/ saves column configuration
#   * Modified list endpoint to prefetch answers and include answer_previews
# - Allow viewers with shared form access to view responses (2026-02-09)
#   * Changed FormResponseViewSet permission from IsDesigner to IsViewer
#   * Updated get_queryset to include forms shared with user (view/edit)
# - Added smart empty value filtering for database actions (2026-01-15)
#   * Automatically skips empty strings/None values during INSERT/UPDATE
#   * Prevents errors when inserting "" into INT/DATE columns
#   * Configurable per field via skip_if_empty (default: true)
#   * Fixes issue with conditionally hidden fields submitting empty values
# - Use stored display_label for PDF export instead of datasource lookup (2026-01-11)
#   * PDF export now checks display_label field first (captured at submission)
#   * Falls back to get_option_label_for_pdf only for old data
#   * Prevents "No match found" errors when datasource filters out historical values
# - Made finalize endpoint non-blocking using background threads (2026-01-11)
#   * Notifications, webhooks, and database actions now run in background
#   * User sees confirmation immediately (~10ms) instead of waiting 7+ seconds
#   * Background processing logged with [FINALIZE-BG] prefix for tracking
# - Added comprehensive timing logs for submission performance debugging (2026-01-11)
#   * Tracks validation, save, notifications, webhooks, and database actions timing
#   * Logs total backend processing time for each submission
# - Enhanced webhook payload with field names and labels for readability (2026-01-08)
# - Added database action execution for form submissions (2026-01-08)
# - Fixed field name slugification to match form builder logic (2026-01-08)
# - Added resend-notification endpoint to resend a notification from logs (2025-12-29)
# - Added finalize endpoint to trigger notifications after file uploads (2025-12-29)
# - Moved notification/webhook processing to finalize for forms with file uploads
# - Added answer content search via 'search' query param (2025-12-28)
# - Added advanced filtering: date range (date_from/date_to) and respondent search (2025-12-28)
# - Added PDF export endpoint for individual responses (2025-12-23)
# - Fixed analytics endpoint to return submitted_count, fixed dropoff structure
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
import logging
import os
import re
import uuid
from io import BytesIO, StringIO
from datetime import timedelta
from collections import Counter

logger = logging.getLogger(__name__)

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
from rest_framework.authentication import SessionAuthentication
from rest_framework.parsers import MultiPartParser, FormParser
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.core.mixins import SuccessResponseMixin
from apps.core.permissions import IsDesigner, IsViewer, IsAdmin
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

# Database Actions imports
from apps.database_actions.models import FormDatabaseAction, DatabaseActionLog
from apps.datasources.connection_manager import get_connection_manager
import time


def get_option_label_for_pdf(question, value: str) -> str:
    """
    Get the display label for a question option value in PDF exports.
    
    For select-type questions (dropdown, radio, checkbox, image_choice),
    this maps the stored value to its display label.
    For dropdown_dynamic, queries the datasource to get the label.
    
    @param question: Question instance
    @param value: The stored value
    @return: Formatted string showing label instead of value
    """
    if not question:
        return str(value)
    
    # Only process select-type questions
    select_types = ['dropdown', 'dropdown_dynamic', 'dropdown_cascade', 'radio', 'checkbox', 'image_choice']
    if question.type not in select_types:
        return str(value)
    
    # For dropdown_dynamic and dropdown_cascade, try to fetch from datasource
    if question.type in ['dropdown_dynamic', 'dropdown_cascade']:
        logger.info(f"[PDF_LABEL] Question {question.id} is {question.type}, attempting datasource lookup")
        try:
            from apps.datasources.connection_manager import get_connection_manager
            from apps.datasources.models import DataSource
            from apps.datasources.engine import DataSourceEngine
            
            # Get datasource_id from question
            datasource_id = question.datasource_id
            logger.info(f"[PDF_LABEL] Datasource ID: {datasource_id}")
            
            if datasource_id:
                datasource = DataSource.objects.get(id=datasource_id, is_active=True)
                logger.info(f"[PDF_LABEL] Loaded datasource: {datasource.name}")
                
                # Use DataSourceEngine to fetch data (already formatted with 'value' and 'label' keys)
                engine = DataSourceEngine(datasource)
                results = engine.fetch_options()
                logger.info(f"[PDF_LABEL] Fetched {len(results)} options from datasource")
                
                # Find the option with matching value
                for idx, option in enumerate(results):
                    option_value = str(option.get('value', ''))
                    option_label = str(option.get('label', ''))
                    
                    if idx < 3:  # Log first 3 options for debugging
                        logger.info(f"[PDF_LABEL] Option {idx}: value={option_value} (type: {type(option.get('value'))}), label={option_label}")
                    
                    if option_value == str(value):
                        logger.info(f"[PDF_LABEL] ✅ MATCH FOUND! Value '{value}' maps to label '{option_label}'")
                        if option_label and option_label != option_value:
                            # Return label with value in italics brackets
                            return f"{option_label} <i>({option_value})</i>"
                        return option_value
                
                # No match found in datasource - return value as-is for dynamic dropdowns
                logger.warning(f"[PDF_LABEL] ❌ No match found for value '{value}' (type: {type(value)}) in {len(results)} rows")
                logger.warning(f"[PDF_LABEL] Searched value types - Looking for: '{str(value)}' | Sample option values: {[str(r.get('value')) for r in results[:5]]}")
                
                # Try to find if value exists with different comparison
                for option in results:
                    if str(option.get('value', '')).strip() == str(value).strip():
                        label = str(option.get('label', ''))
                        logger.info(f"[PDF_LABEL] ✅ MATCH with strip()! Value '{value}' maps to '{label}'")
                        return f"{label} <i>({value})</i>" if label != str(value) else str(value)
                
                return str(value)
            else:
                logger.warning(f"[PDF_LABEL] No datasource_id for question {question.id}")
                return str(value)
        except Exception as e:
            logger.error(f"[PDF_LABEL] ❌ ERROR fetching from datasource for question {question.id}: {e}", exc_info=True)
            # Fall through to check static options or return value
    
    # Get static options for this question
    try:
        from apps.forms.models import QuestionOption
        options = QuestionOption.objects.filter(question=question)
        
        # Build value -> label map
        option_map = {opt.value: opt.label for opt in options}
        
        # Find matching label
        if value in option_map:
            label = option_map[value]
            # If label exists and is different from value, show label with value in brackets
            if label and label != value:
                return f"{label} <i>({value})</i>"
            return str(value)
        else:
            return str(value)
    except Exception as e:
        logger.warning(f"Failed to get option label for question {question.id}: {e}")
        return str(value)


def _should_skip_empty_value(value, skip_if_empty=True):
    """
    Determine if a value should be skipped during database insertion.
    
    Handles empty strings, None, and whitespace-only strings.
    This prevents errors like inserting "" into integer columns.
    
    @param value: The value to check.
    @param skip_if_empty: Whether to skip empty values (default True).
    @return: True if value should be skipped, False otherwise.
    """
    if not skip_if_empty:
        return False
    
    # Skip None values
    if value is None:
        return True
    
    # Skip empty strings and whitespace-only strings
    if isinstance(value, str) and value.strip() == '':
        return True
    
    return False


def execute_database_actions(form, form_response):
    """
    Execute all assigned database actions for a form submission.
    
    @param form: Form instance.
    @param form_response: FormResponse instance with submission data.
    """
    # Get all active database actions for this form
    assignments = FormDatabaseAction.objects.filter(
        form=form,
        is_active=True,
        database_action__is_active=True
    ).select_related('database_action', 'database_action__datasource').order_by('execution_order')
    
    if not assignments.exists():
        return
    
    # Prepare form data from answers
    form_data = {}
    for answer in form_response.answers.all():
        if answer.question:
            # Use the same field_name logic as in the form builder (proper slugification)
            # Remove all non-alphanumeric chars (except underscore), then trim leading/trailing underscores
            if answer.question.label:
                field_name = answer.question.label.lower()
                field_name = re.sub(r'[^a-z0-9]+', '_', field_name)
                field_name = field_name.strip('_')
            else:
                field_name = f"field_{answer.question.id}"
            
            form_data[field_name] = answer.value
    
    # Execute each action
    for assignment in assignments:
        action = assignment.database_action
        start_time = time.time()
        
        logger.info(f"📊 [DB-ACTION] Executing action '{action.name}' (ID: {action.id}) for form '{form.title}'")
        
        try:
            # Check if datasource exists
            if not action.datasource:
                logger.warning(f"⚠️ [DB-ACTION] Action '{action.name}' failed: No database connection configured")
                DatabaseActionLog.objects.create(
                    form_database_action=assignment,
                    form_response=form_response,
                    status='failed',
                    error_message="No database connection configured",
                    execution_time_ms=int((time.time() - start_time) * 1000),
                    original_data=form_data
                )
                continue
            
            # Check execution conditions (form-specific)
            if assignment.execution_conditions:
                logger.info(f"🔍 [DB-ACTION] Evaluating {len(assignment.execution_conditions)} condition(s) with logic: {assignment.condition_logic}")
                from apps.database_actions.conditions import evaluate_conditions, ConditionError
                try:
                    conditions_result = evaluate_conditions(
                        assignment.execution_conditions,
                        form_data,
                        assignment.condition_logic
                    )
                    
                    logger.info(f"🔍 [DB-ACTION] Condition result: {conditions_result['result']}")
                    logger.info(f"🔍 [DB-ACTION] Condition details: {conditions_result.get('details', [])}")
                    
                    if not conditions_result['result']:
                        logger.info(f"⏭️ [DB-ACTION] Action '{action.name}' SKIPPED: Conditions not met")
                        DatabaseActionLog.objects.create(
                            form_database_action=assignment,
                            form_response=form_response,
                            status='skipped',
                            conditions_met=False,
                            condition_results=conditions_result,
                            error_message="Execution conditions not met",
                            execution_time_ms=int((time.time() - start_time) * 1000),
                            original_data=form_data
                        )
                        continue
                    else:
                        logger.info(f"✅ [DB-ACTION] Conditions met, proceeding with execution")
                except ConditionError as e:
                    logger.error(f"❌ [DB-ACTION] Condition evaluation error: {e}")
                    DatabaseActionLog.objects.create(
                        form_database_action=assignment,
                        form_response=form_response,
                        status='failed',
                        error_message=f"Condition evaluation error: {e}",
                        execution_time_ms=int((time.time() - start_time) * 1000),
                        original_data=form_data
                    )
                    continue
            else:
                logger.info(f"ℹ️ [DB-ACTION] No conditions set, executing unconditionally")
            
            # Prepare data mapping
            mapped_data = {}
            if assignment.field_mappings:
                for mapping in assignment.field_mappings:
                    db_column = mapping.get('db_column')
                    form_field = mapping.get('form_field')
                    
                    # Get skip_if_empty setting (default: True to prevent empty string errors)
                    skip_if_empty = mapping.get('skip_if_empty', True)
                    
                    if form_field in form_data:
                        field_value = form_data[form_field]
                        
                        # Skip empty values (prevents "" insertion into INT/DATE columns)
                        if not _should_skip_empty_value(field_value, skip_if_empty):
                            mapped_data[db_column] = field_value
            
            # Prepare WHERE clause data
            where_data = {}
            if action.operation_type in ['UPDATE', 'UPSERT'] and assignment.where_conditions:
                for condition in assignment.where_conditions:
                    column = condition.get('column')
                    operator = condition.get('operator', '=')
                    form_field = condition.get('field')
                    if form_field in form_data:
                        where_data[column] = {
                            'value': form_data[form_field],
                            'operator': operator
                        }
            
            # Build SQL query
            if action.operation_type == 'INSERT':
                if not mapped_data:
                    logger.warning(f"⚠️ [DB-ACTION] Action '{action.name}' failed: No data to insert (all fields empty/skipped)")
                    DatabaseActionLog.objects.create(
                        form_database_action=assignment,
                        form_response=form_response,
                        status='failed',
                        error_message="No data to insert",
                        execution_time_ms=int((time.time() - start_time) * 1000),
                        original_data=form_data
                    )
                    continue
                
                logger.info(f"💾 [DB-ACTION] INSERT operation: {len(mapped_data)} field(s) mapped")
                
                columns = ', '.join(mapped_data.keys())
                placeholders = ', '.join(['%s'] * len(mapped_data))
                sql = f"INSERT INTO {action.target_table} ({columns}) VALUES ({placeholders})"
                params = list(mapped_data.values())
                
            elif action.operation_type == 'UPDATE':
                if not mapped_data:
                    logger.warning(f"⚠️ [DB-ACTION] Action '{action.name}' failed: No data to update (all fields empty/skipped)")
                    DatabaseActionLog.objects.create(
                        form_database_action=assignment,
                        form_response=form_response,
                        status='failed',
                        error_message="No data to update",
                        execution_time_ms=int((time.time() - start_time) * 1000),
                        original_data=form_data
                    )
                    continue
                
                if not where_data:
                    logger.warning(f"⚠️ [DB-ACTION] Action '{action.name}' failed: WHERE conditions required for UPDATE but none provided")
                    DatabaseActionLog.objects.create(
                        form_database_action=assignment,
                        form_response=form_response,
                        status='failed',
                        error_message="WHERE conditions required for UPDATE but none provided",
                        execution_time_ms=int((time.time() - start_time) * 1000),
                        original_data=form_data
                    )
                    continue
                
                logger.info(f"💾 [DB-ACTION] UPDATE operation: {len(mapped_data)} field(s) to update, {len(where_data)} WHERE condition(s)")
                
                set_clause = ', '.join([f"{col} = %s" for col in mapped_data.keys()])
                where_clause = ' AND '.join([f"{col} {data['operator']} %s" for col, data in where_data.items()])
                sql = f"UPDATE {action.target_table} SET {set_clause} WHERE {where_clause}"
                params = list(mapped_data.values()) + [data['value'] for data in where_data.values()]
            
            else:
                logger.warning(f"⚠️ [DB-ACTION] Action '{action.name}' failed: Operation type '{action.operation_type}' not yet implemented")
                DatabaseActionLog.objects.create(
                    form_database_action=assignment,
                    form_response=form_response,
                    status='failed',
                    error_message=f"Operation type '{action.operation_type}' not yet implemented",
                    execution_time_ms=int((time.time() - start_time) * 1000),
                    original_data=form_data
                )
                continue
            
            # Execute query
            try:
                manager = get_connection_manager(action.datasource)
                
                with manager.get_connection() as connection:
                    cursor = connection.cursor()
                    cursor.execute(sql, params)
                    rows_affected = cursor.rowcount
                    connection.commit()
                    cursor.close()
                    
                    # Log success
                    exec_time = int((time.time() - start_time) * 1000)
                    logger.info(f"✅ [DB-ACTION] Action '{action.name}' SUCCESS: {rows_affected} row(s) affected in {exec_time}ms")
                    logger.info(f"📝 [DB-ACTION] SQL: {sql}")
                    
                    DatabaseActionLog.objects.create(
                        form_database_action=assignment,
                        form_response=form_response,
                        status='success',
                        sql_generated=sql,
                        rows_affected=rows_affected,
                        execution_time_ms=exec_time,
                        original_data=form_data,
                        transformed_data=mapped_data
                    )
                
            except Exception as db_error:
                import traceback
                exec_time = int((time.time() - start_time) * 1000)
                logger.error(f"❌ [DB-ACTION] Action '{action.name}' FAILED: {str(db_error)}")
                logger.error(f"📝 [DB-ACTION] SQL: {sql}")
                logger.error(f"📝 [DB-ACTION] Params: {params}")
                
                DatabaseActionLog.objects.create(
                    form_database_action=assignment,
                    form_response=form_response,
                    status='failed',
                    sql_generated=sql,
                    error_message=str(db_error),
                    error_details=traceback.format_exc(),
                    execution_time_ms=exec_time,
                    original_data=form_data,
                    transformed_data=mapped_data
                )
        
        except Exception as e:
            import traceback
            logger.error(f"❌ [DB-ACTION] Unexpected error executing action '{action.name}': {e}")
            logger.error(f"📝 [DB-ACTION] Traceback: {traceback.format_exc()}")
            DatabaseActionLog.objects.create(
                form_database_action=assignment,
                form_response=form_response,
                status='failed',
                error_message=str(e),
                error_details=traceback.format_exc(),
                execution_time_ms=int((time.time() - start_time) * 1000),
                original_data=form_data
            )


class FormResponseViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for form response management.
    
    For form designers/admins to view and manage responses.
    Viewers with shared form access can view responses (read-only).
    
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
    
    permission_classes = [IsAuthenticated, IsViewer]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['status']
    ordering_fields = ['id', 'created_at', 'submitted_at', 'status', 'respondent__email']
    ordering = ['-submitted_at']
    
    def get_queryset(self):
        """
        Return responses for forms owned by the user.
        
        Supports additional query parameters:
        - date_from: Filter responses submitted on or after this date (YYYY-MM-DD)
        - date_to: Filter responses submitted on or before this date (YYYY-MM-DD)
        - respondent: Search respondent by email (partial match)
        """
        user = self.request.user
        form_pk = self.kwargs.get('form_pk')
        
        queryset = FormResponse.objects.select_related('form', 'respondent')
        
        if form_pk:
            queryset = queryset.filter(form_id=form_pk)
        
        # Admin can see all; others see owned forms + forms shared with them
        if user.role != 'admin':
            queryset = queryset.filter(
                Q(form__owner=user) |
                Q(form__shares__user=user, form__shares__permission__in=['view', 'edit'])
            ).distinct()
        
        # Date range filtering
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if date_from:
            try:
                from datetime import datetime
                date_from_parsed = datetime.strptime(date_from, '%Y-%m-%d').date()
                # Filter by submitted_at or created_at for drafts
                queryset = queryset.filter(
                    Q(submitted_at__date__gte=date_from_parsed) |
                    Q(submitted_at__isnull=True, created_at__date__gte=date_from_parsed)
                )
            except ValueError:
                pass  # Invalid date format, skip filter
        
        if date_to:
            try:
                from datetime import datetime
                date_to_parsed = datetime.strptime(date_to, '%Y-%m-%d').date()
                queryset = queryset.filter(
                    Q(submitted_at__date__lte=date_to_parsed) |
                    Q(submitted_at__isnull=True, created_at__date__lte=date_to_parsed)
                )
            except ValueError:
                pass  # Invalid date format, skip filter
        
        # Respondent search (email/name partial match, or "anonymous" for null respondent)
        respondent = self.request.query_params.get('respondent')
        if respondent:
            # Check if searching for anonymous users
            if 'anon' in respondent.lower():
                queryset = queryset.filter(
                    Q(respondent__isnull=True) |
                    Q(respondent__email__icontains=respondent) |
                    Q(respondent__first_name__icontains=respondent) |
                    Q(respondent__last_name__icontains=respondent)
                )
            else:
                queryset = queryset.filter(
                    Q(respondent__email__icontains=respondent) |
                    Q(respondent__first_name__icontains=respondent) |
                    Q(respondent__last_name__icontains=respondent)
                )
        
        # Answer content search (searches across all answer values for this form)
        search = self.request.query_params.get('search')
        if search:
            import logging
            logger = logging.getLogger(__name__)
            
            # Get response IDs from the current queryset (already filtered by form and permissions)
            response_ids_in_scope = list(queryset.values_list('id', flat=True))
            logger.info(f"[SEARCH DEBUG] search='{search}', form_pk={form_pk}, response_ids_in_scope={response_ids_in_scope}")
            
            if response_ids_in_scope:
                # Search in value field (text answers) and question_label
                matching_answers = ResponseAnswer.objects.filter(
                    response_id__in=response_ids_in_scope
                ).filter(
                    Q(value__icontains=search) |
                    Q(question_label__icontains=search)
                )
                matching_response_ids = set(matching_answers.values_list('response_id', flat=True))
                logger.info(f"[SEARCH DEBUG] value/label matches: {matching_response_ids}")
                
                # Log all answers for debugging
                all_answers = ResponseAnswer.objects.filter(response_id__in=response_ids_in_scope)
                for ans in all_answers[:10]:  # Limit to first 10
                    logger.info(f"[SEARCH DEBUG] Answer id={ans.id}, response_id={ans.response_id}, value='{ans.value}', values={ans.values}, label='{ans.question_label}'")
                
                # Also check JSON 'values' field - iterate and check in Python
                # This handles checkbox arrays, matrix dicts, etc.
                answers_with_values = ResponseAnswer.objects.filter(
                    response_id__in=response_ids_in_scope
                ).exclude(values=[])
                
                search_lower = search.lower()
                for answer in answers_with_values:
                    # Convert values to string and check for match
                    values_str = str(answer.values).lower()
                    if search_lower in values_str:
                        matching_response_ids.add(answer.response_id)
                
                logger.info(f"[SEARCH DEBUG] final matching_response_ids: {matching_response_ids}")
                if matching_response_ids:
                    queryset = queryset.filter(id__in=list(matching_response_ids))
                    logger.info(f"[SEARCH DEBUG] queryset after filter: count={queryset.count()}, ids={list(queryset.values_list('id', flat=True))}")
                else:
                    logger.info(f"[SEARCH DEBUG] No matches found, returning empty queryset")
                    queryset = queryset.none()
            else:
                logger.info(f"[SEARCH DEBUG] No responses in scope for form {form_pk}")
                queryset = queryset.none()
        
        return queryset
    
    def get_serializer_class(self):
        if self.action == 'list':
            return FormResponseListSerializer
        if self.action in ['update', 'partial_update']:
            return FormResponseEditSerializer
        return FormResponseDetailSerializer
    
    def list(self, request, *args, **kwargs):
        """
        List responses with pagination.
        
        When the form has question columns configured in response_view_config,
        prefetches answers and passes question_column_ids to the serializer
        context so answer_previews are included in the response.
        
        @param request: The HTTP request object.
        @return: Paginated list of responses with optional answer previews.
        """
        queryset = self.filter_queryset(self.get_queryset())
        
        # Determine question columns from the form's view config
        form_pk = self.kwargs.get('form_pk')
        question_column_ids = []
        if form_pk:
            try:
                form = Form.objects.get(pk=form_pk)
                config = form.response_view_config or {}
                columns = config.get('columns', [])
                question_column_ids = [
                    col['question_id'] for col in columns
                    if col.get('type') == 'question' and col.get('visible', True) and col.get('question_id')
                ]
            except Form.DoesNotExist:
                pass
        
        # Prefetch answers for question columns to avoid N+1 queries
        if question_column_ids:
            from django.db.models import Prefetch
            queryset = queryset.prefetch_related(
                Prefetch(
                    'answers',
                    queryset=ResponseAnswer.objects.filter(question_id__in=question_column_ids)
                )
            )
        
        page = self.paginate_queryset(queryset)
        
        serializer_context = self.get_serializer_context()
        serializer_context['question_column_ids'] = question_column_ids
        
        if page is not None:
            serializer = self.get_serializer(page, many=True, context=serializer_context)
            # get_paginated_response already wraps in success/data format
            return self.paginator.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True, context=serializer_context)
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
    
    @action(detail=False, methods=['get', 'patch'], url_path='view-config')
    def view_config(self, request, form_pk=None):
        """
        Get or update the response list column configuration for a form.
        
        GET returns the saved column config plus available questions.
        PATCH saves a new column configuration.
        
        Config format:
        {
            "columns": [
                {"key": "id", "type": "system", "visible": true},
                {"key": "respondent", "type": "system", "visible": true},
                {"key": "status", "type": "system", "visible": true},
                {"key": "submitted_at", "type": "system", "visible": true},
                {"key": "completion_time", "type": "system", "visible": false},
                {"key": "question_42", "type": "question", "question_id": 42, "visible": true}
            ]
        }
        
        @param request: The HTTP request object.
        @param form_pk: The ID of the form.
        @return: JSON response with config and available questions.
        """
        form = get_object_or_404(Form, pk=form_pk)
        
        if request.method == 'GET':
            # Get saved config (or default)
            config = form.response_view_config or {}
            
            # Build available questions list
            questions = Question.objects.filter(
                section__form=form
            ).exclude(
                type__in=['section_header', 'content_image', 'content_video', 'content_html']
            ).select_related('section').order_by('section__order_index', 'order_index')
            
            available_questions = [
                {
                    'id': q.id,
                    'label': q.label,
                    'type': q.type,
                    'section_title': q.section.title,
                }
                for q in questions
            ]
            
            return self.success_response(data={
                'config': config,
                'available_questions': available_questions,
            })
        
        elif request.method == 'PATCH':
            config = request.data.get('config', {})
            form.response_view_config = config
            form.save(update_fields=['response_view_config'])
            
            return self.success_response(
                data={'config': config},
                message='View configuration saved.'
            )
    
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
    
    @action(detail=True, methods=['get'], url_path='export/pdf')
    def export_pdf(self, request, pk=None, form_pk=None):
        """
        Export a single response as PDF.
        
        @param request: HTTP request
        @param pk: Response primary key
        @param form_pk: Form primary key
        @return: PDF file response
        """
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
            from reportlab.lib.enums import TA_LEFT, TA_CENTER
        except ImportError:
            return self.error_response(
                message='PDF export requires reportlab. Install with: pip install reportlab',
                status_code=status.HTTP_501_NOT_IMPLEMENTED
            )
        
        form_response = self.get_object()
        form = form_response.form
        
        # Create PDF buffer
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch
        )
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'Title',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=12,
            textColor=colors.HexColor('#1e40af')
        )
        heading_style = ParagraphStyle(
            'Heading',
            parent=styles['Heading2'],
            fontSize=12,
            spaceBefore=16,
            spaceAfter=8,
            textColor=colors.HexColor('#374151')
        )
        normal_style = ParagraphStyle(
            'Normal',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=6
        )
        answer_style = ParagraphStyle(
            'Answer',
            parent=styles['Normal'],
            fontSize=10,
            leftIndent=12,
            textColor=colors.HexColor('#1f2937'),
            spaceAfter=12
        )
        meta_style = ParagraphStyle(
            'Meta',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#6b7280')
        )
        
        # Build PDF content
        story = []
        
        # Title
        story.append(Paragraph(form.title, title_style))
        story.append(Paragraph(f"Response #{form_response.id}", meta_style))
        story.append(Spacer(1, 0.25*inch))
        
        # Response metadata table
        submitted_at = form_response.submitted_at.strftime('%B %d, %Y at %I:%M %p') if form_response.submitted_at else 'N/A'
        respondent = form_response.respondent.email if form_response.respondent else 'Anonymous'
        duration = f"{int(form_response.completion_time)}s" if form_response.completion_time else 'N/A'
        
        meta_data = [
            ['Status:', form_response.status.title()],
            ['Respondent:', respondent],
            ['Submitted:', submitted_at],
            ['Duration:', duration],
            ['IP Address:', form_response.ip_address or 'N/A'],
        ]
        
        meta_table = Table(meta_data, colWidths=[1.5*inch, 4*inch])
        meta_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#6b7280')),
            ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#1f2937')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Answers section
        story.append(Paragraph("Responses", heading_style))
        
        # Prefetch question to avoid N+1 queries and ensure datasource_id is available
        answers = form_response.answers.select_related('question').all().order_by('question_order', 'id')
        
        for answer in answers:
            # Question label
            q_label = answer.question_label or (answer.question.label if answer.question else 'Deleted Question')
            q_type = answer.question_type or (answer.question.type if answer.question else 'unknown')
            
            # Format answer value based on type
            if q_type == 'signature' and answer.value:
                # Skip base64 signature data, just note it exists
                display_val = "[Signature captured]"
            elif q_type == 'file_upload':
                if answer.values:
                    display_val = ", ".join(str(v) for v in answer.values)
                elif answer.value:
                    display_val = answer.value
                else:
                    display_val = "[No file uploaded]"
            elif q_type == 'matrix':
                # Format matrix as readable list (Row: Selection)
                try:
                    # Get matrix data - could be in values (dict) or value (JSON string)
                    matrix_data = answer.values if answer.values else None
                    if not matrix_data and answer.value:
                        # Try parsing from value as JSON string
                        try:
                            matrix_data = json.loads(answer.value) if isinstance(answer.value, str) else answer.value
                        except (json.JSONDecodeError, TypeError):
                            matrix_data = None
                    
                    if matrix_data and isinstance(matrix_data, dict):
                        lines = []
                        for row_label, selection in matrix_data.items():
                            lines.append(f"• {row_label}: {selection}")
                        display_val = "<br/>".join(lines) if lines else "<i>No answer provided</i>"
                    elif matrix_data:
                        display_val = str(matrix_data)
                    else:
                        display_val = "<i>No answer provided</i>"
                except Exception:
                    display_val = str(answer.values or answer.value or "<i>No answer provided</i>")
            elif q_type == 'input_table':
                # Format input table as readable rows
                try:
                    # Get table data - could be in values (list) or value (JSON string)
                    table_data = answer.values if answer.values else None
                    if not table_data and answer.value:
                        try:
                            table_data = json.loads(answer.value) if isinstance(answer.value, str) else answer.value
                        except (json.JSONDecodeError, TypeError):
                            table_data = None
                    
                    if table_data and isinstance(table_data, list):
                        rows = []
                        for idx, row in enumerate(table_data, 1):
                            if isinstance(row, dict):
                                # Format each row's columns
                                cols = [f"{col}: {val}" for col, val in row.items() if val]
                                if cols:
                                    rows.append(f"• Row {idx}: {', '.join(cols)}")
                            elif row:
                                rows.append(f"• {row}")
                        display_val = "<br/>".join(rows) if rows else "<i>No answer provided</i>"
                    elif table_data:
                        display_val = str(table_data)
                    else:
                        display_val = "<i>No answer provided</i>"
                except Exception:
                    display_val = str(answer.values or answer.value or "<i>No answer provided</i>")
            elif q_type == 'checkbox':
                # Format checkbox as bullet list with labels
                try:
                    checkbox_data = answer.values if answer.values else None
                    if not checkbox_data and answer.value:
                        try:
                            checkbox_data = json.loads(answer.value) if isinstance(answer.value, str) else [answer.value]
                        except (json.JSONDecodeError, TypeError):
                            checkbox_data = [answer.value] if answer.value else None
                    
                    if checkbox_data and isinstance(checkbox_data, list):
                        # Get labels for each value
                        formatted_items = []
                        for v in checkbox_data:
                            label = get_option_label_for_pdf(answer.question, str(v))
                            formatted_items.append(f"• {label}")
                        display_val = "<br/>".join(formatted_items)
                    elif checkbox_data:
                        display_val = str(checkbox_data)
                    else:
                        display_val = "<i>No selections made</i>"
                except Exception:
                    display_val = str(answer.values or answer.value or "<i>No selections made</i>")
            elif q_type == 'slider':
                # Format slider with context
                if answer.value:
                    display_val = f"{answer.value}"
                else:
                    display_val = "<i>No rating provided</i>"
            elif q_type in ['dropdown', 'dropdown_dynamic', 'radio', 'image_choice']:
                # Format select-type questions with labels - use stored display_label first
                if answer.value:
                    if answer.display_label:
                        # Use stored label (preferred - captured at submission time)
                        display_val = f"{answer.display_label} <i>({answer.value})</i>"
                    elif answer.question:
                        # Fallback: lookup label (for old data before this feature)
                        label = get_option_label_for_pdf(answer.question, str(answer.value))
                        display_val = label
                    else:
                        # Question was deleted, just show value
                        display_val = str(answer.value)
                else:
                    display_val = "<i>No selection</i>"
            else:
                display_val = answer.display_value or answer.value or "<i>No answer provided</i>"
            
            # Add question and answer
            story.append(Paragraph(f"<b>{q_label}</b>", normal_style))
            story.append(Paragraph(display_val, answer_style))
        
        # Build PDF
        doc.build(story)
        
        # Create response
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="response_{form_response.id}.pdf"'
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
    
    @action(detail=False, methods=['get'], url_path='notification-logs')
    def notification_logs(self, request, form_pk=None):
        """
        Get notification logs for a form.
        
        Returns history of all notification attempts for this form.
        Query params:
        - status: Filter by status (sent, failed, skipped, pending)
        - response_id: Filter by specific response
        """
        from .models import NotificationLog
        from .serializers import NotificationLogListSerializer
        
        form = get_object_or_404(Form, pk=form_pk)
        
        # Check permission
        if form.owner != request.user and not request.user.is_staff:
            return Response(
                {'success': False, 'error': {'code': 'permission_denied', 'message': 'You do not have permission to view notification logs for this form.'}},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Build queryset
        queryset = NotificationLog.objects.filter(form=form).order_by('-created_at')
        
        # Apply filters
        status_filter = request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        response_id = request.query_params.get('response_id')
        if response_id:
            queryset = queryset.filter(response_id=response_id)
        
        # Paginate
        page_size = int(request.query_params.get('page_size', 50))
        page = int(request.query_params.get('page', 1))
        offset = (page - 1) * page_size
        
        total_count = queryset.count()
        logs = queryset[offset:offset + page_size]
        
        serializer = NotificationLogListSerializer(logs, many=True)
        
        return self.success_response(data={
            'results': serializer.data,
            'total': total_count,
            'page': page,
            'page_size': page_size,
            'total_pages': (total_count + page_size - 1) // page_size
        })
    
    @action(detail=False, methods=['post'], url_path='resend-notification/(?P<log_id>[^/.]+)')
    def resend_notification(self, request, form_pk=None, log_id=None):
        """
        Resend a specific notification.
        
        @param log_id: NotificationLog ID to resend
        @return: JSON response with result
        """
        from .models import NotificationLog
        from apps.core.notifications import send_notification
        
        form = get_object_or_404(Form, pk=form_pk)
        
        # Check permission
        if form.owner != request.user and not request.user.is_staff:
            return Response(
                {'success': False, 'error': {'code': 'permission_denied', 'message': 'You do not have permission to resend notifications for this form.'}},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Get the notification log
        try:
            log = NotificationLog.objects.get(id=log_id, form=form)
        except NotificationLog.DoesNotExist:
            return Response(
                {'success': False, 'error': {'code': 'not_found', 'message': 'Notification log not found.'}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get the original notification config
        notification_configs = form.notification_config or []
        notification_config = None
        
        # Try to find matching notification by name
        for nc in notification_configs:
            if nc.get('name') == log.notification_name:
                notification_config = nc
                break
        
        if not notification_config:
            # Create a basic config from the log metadata
            notification_config = {
                'name': log.notification_name,
                'send_to_type': log.metadata.get('send_to_type', 'email'),
                'send_to_email': ', '.join(log.recipients) if log.recipients else '',
                'from_name': '',
                'from_email': log.from_email,
                'reply_to': log.reply_to,
                'cc': ', '.join(log.metadata.get('cc', [])),
                'bcc': ', '.join(log.metadata.get('bcc', [])),
                'subject': log.subject,
                'message': '{all_fields}',
                'auto_format': log.metadata.get('auto_format', True),
                'attach_files': log.metadata.get('attach_files', False),
                'is_active': True
            }
        
        # Build answers dict from the response
        response_obj = log.response
        answers_dict = {}
        for answer in response_obj.answers.all():
            if answer.values:
                answers_dict[answer.question_id] = answer.values
            else:
                answers_dict[answer.question_id] = answer.value
        
        # Resend the notification
        try:
            result = send_notification(notification_config, form, response_obj, answers_dict)
            
            if result.get('success'):
                return self.success_response(
                    data={'log_id': result['log'].id},
                    message='Notification resent successfully.'
                )
            else:
                return Response(
                    {'success': False, 'error': {'code': 'send_failed', 'message': result['log'].error_message or 'Failed to send notification.'}},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        except Exception as e:
            logger.error(f"Failed to resend notification {log_id}: {e}")
            return Response(
                {'success': False, 'error': {'code': 'error', 'message': str(e)}},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class PublicFormSubmitView(SuccessResponseMixin, APIView):
    """
    Public endpoint for form submission.
    
    Supports optional authentication for internal/restricted forms.
    Uses SessionAuthentication to work with Django session from the UI.
    """
    
    permission_classes = [AllowAny]
    authentication_classes = [SessionAuthentication]  # Process session cookies for auth
    
    def post(self, request, slug):
        """Submit a complete form response."""
        import time
        from apps.forms.models import FormShare
        
        start_time = time.time()
        logger.info(f"📥 [SUBMIT] Starting submission for form slug: {slug}")
        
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
        
        validation_start = time.time()
        serializer = FormResponseSubmitSerializer(data=request.data, context={'form': form, 'request': request})
        serializer.is_valid(raise_exception=True)
        logger.info(f"⏱️ [SUBMIT] Validation took: {(time.time() - validation_start)*1000:.2f}ms")
        
        save_start = time.time()
        response_obj = serializer.save()
        logger.info(f"⏱️ [SUBMIT] Save to DB took: {(time.time() - save_start)*1000:.2f}ms")
        logger.info(f"✅ [SUBMIT] Response created with ID: {response_obj.id}")
        
        # Check if form has file upload questions - if so, frontend will call finalize endpoint
        # If no file uploads, process notifications/webhooks immediately
        has_file_uploads = form.sections.filter(
            questions__type='file_upload'
        ).exists()
        
        if not has_file_uploads:
            # No file uploads - process notifications and webhooks in background
            import threading
            
            def process_in_background():
                """Background thread for notifications/webhooks/database actions"""
                import django
                from django.db import connection
                
                # Ensure Django is ready in this thread
                if not django.apps.apps.ready:
                    django.setup()
                
                # Close any existing database connections (threads need their own)
                connection.close()
                
                bg_start = time.time()
                logger.info(f"🔄 [SUBMIT-BG] Background processing started for response {response_obj.id}")
                
                try:
                    self._process_notifications_and_webhooks(form, response_obj)
                    bg_time = (time.time() - bg_start) * 1000
                    logger.info(f"🎉 [SUBMIT-BG] Background processing completed in {bg_time:.2f}ms ({bg_time/1000:.2f}s)")
                except Exception as e:
                    logger.error(f"❌ [SUBMIT-BG] Background processing failed: {e}")
                finally:
                    connection.close()
            
            # Start background thread
            bg_thread = threading.Thread(target=process_in_background, daemon=True)
            bg_thread.start()
            logger.info(f"🚀 [SUBMIT] Background thread started for notifications/webhooks")
        
        total_time = (time.time() - start_time) * 1000
        logger.info(f"🎉 [SUBMIT] Total backend processing time: {total_time:.2f}ms ({total_time/1000:.2f}s)")
        logger.info(f"⚡ [SUBMIT] Returning to user (notifications/webhooks processing in background)")
        
        return self.created_response(
            data={
                'response_id': response_obj.id, 
                'submitted_at': response_obj.submitted_at.isoformat(),
                'needs_finalize': has_file_uploads
            },
            message='Response submitted successfully.'
        )
    
    def _process_notifications_and_webhooks(self, form, response_obj):
        """Process notifications and webhooks for a submitted response."""
        import time
        
        logger.info(f"📧 [NOTIFICATIONS] Starting processing for response {response_obj.id}")
        
        # Build answers dict for notifications and webhooks
        build_start = time.time()
        answers_dict = {}
        for answer in response_obj.answers.all():
            if answer.values:
                answers_dict[answer.question_id] = answer.values
            else:
                answers_dict[answer.question_id] = answer.value
        logger.info(f"⏱️ [NOTIFICATIONS] Building answers dict took: {(time.time() - build_start)*1000:.2f}ms")
        
        # Process email notifications
        try:
            from apps.core.notifications import process_form_notifications
            
            notif_start = time.time()
            notification_results = process_form_notifications(
                form=form,
                response=response_obj,
                answers=answers_dict,
                event='submission'
            )
            notif_time = (time.time() - notif_start) * 1000
            
            logger.info(f"⏱️ [NOTIFICATIONS] Email notifications took: {notif_time:.2f}ms")
            logger.info(f"✅ [NOTIFICATIONS] Results: {notification_results}")
            
        except Exception as e:
            logger.error(f"❌ [NOTIFICATIONS] Failed to process notifications for response {response_obj.id}: {e}")
        
        # Trigger webhooks
        try:
            from apps.webhooks.models import trigger_webhooks
            webhook_start = time.time()
            
            # Build enriched answers with field names/slugs
            enriched_answers = {}
            for answer in response_obj.answers.all():
                if answer.question:
                    # Generate field slug from label (same as form builder logic)
                    if answer.question.label:
                        field_slug = answer.question.label.lower()
                        field_slug = re.sub(r'[^a-z0-9]+', '_', field_slug)
                        field_slug = field_slug.strip('_')
                    else:
                        field_slug = f"field_{answer.question.id}"
                    
                    enriched_answers[str(answer.question.id)] = {
                        'field_name': field_slug,
                        'label': answer.question.label,
                        'value': answer.value
                    }
            
            webhook_data = {
                'response_id': response_obj.id,
                'submitted_at': response_obj.submitted_at.isoformat() if response_obj.submitted_at else None,
                'respondent': response_obj.respondent.email if response_obj.respondent else None,
                'answers': enriched_answers
            }
            
            trigger_webhooks(form, 'submission', webhook_data)
            webhook_time = (time.time() - webhook_start) * 1000
            logger.info(f"⏱️ [WEBHOOKS] Webhooks triggered in: {webhook_time:.2f}ms")
            logger.info(f"✅ [WEBHOOKS] Completed for response {response_obj.id}")
            
        except Exception as e:
            logger.error(f"❌ [WEBHOOKS] Failed to trigger webhooks for response {response_obj.id}: {e}")
        
        # Execute database actions
        try:
            db_action_start = time.time()
            execute_database_actions(form, response_obj)
            db_action_time = (time.time() - db_action_start) * 1000
            logger.info(f"⏱️ [DB_ACTIONS] Database actions took: {db_action_time:.2f}ms")
        except Exception as e:
            logger.error(f"❌ [DB_ACTIONS] Failed to execute database actions for response {response_obj.id}: {e}")


class PublicFormFinalizeView(SuccessResponseMixin, APIView):
    """
    Endpoint to finalize form submission after files are uploaded.
    
    This endpoint is called by the frontend after all files have been uploaded
    to trigger notifications and webhooks with complete file information.
    """
    
    permission_classes = [AllowAny]
    authentication_classes = [SessionAuthentication]
    
    def post(self, request, slug, response_id):
        """
        Finalize a form submission by triggering notifications and webhooks.
        
        @param request: HTTP request
        @param slug: Form slug
        @param response_id: Response ID to finalize
        @return: JSON response
        """
        import time
        finalize_start = time.time()
        logger.info(f"🏁 [FINALIZE] Starting finalization for response {response_id}")
        
        form = get_object_or_404(Form, slug=slug)
        
        try:
            response_obj = FormResponse.objects.get(
                id=response_id,
                form=form,
                status=ResponseStatus.SUBMITTED
            )
        except FormResponse.DoesNotExist:
            return Response(
                {'success': False, 'error': {'code': 'not_found', 'message': 'Response not found.'}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if already finalized (prevent duplicate notification sends)
        if response_obj.metadata.get('finalized'):
            logger.info(f"⚠️ [FINALIZE] Response {response_id} already finalized, skipping")
            return self.success_response(
                data={'response_id': response_obj.id, 'already_finalized': True},
                message='Response already finalized.'
            )
        
        # Validate required file uploads actually have files
        required_file_questions = Question.objects.filter(
            section__form=form,
            type=QuestionType.FILE_UPLOAD,
            required=True,
            is_visible=True
        )
        missing_files = []
        for question in required_file_questions:
            has_file = FileUpload.objects.filter(
                response=response_obj,
                question=question
            ).exists()
            if not has_file:
                missing_files.append(question.label)
        
        if missing_files:
            logger.warning(
                f"⚠️ [FINALIZE] Response {response_id} missing required files: {missing_files}"
            )
            return Response(
                {
                    'success': False,
                    'error': {
                        'code': 'missing_required_files',
                        'message': f"Required file(s) not uploaded: {', '.join(missing_files)}"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Build answers dict for notifications and webhooks
        build_start = time.time()
        answers_dict = {}
        for answer in response_obj.answers.all():
            if answer.values:
                answers_dict[answer.question_id] = answer.values
            else:
                answers_dict[answer.question_id] = answer.value
        logger.info(f"⏱️ [FINALIZE] Building answers dict took: {(time.time() - build_start)*1000:.2f}ms")
        
        # Process notifications, webhooks, and database actions in background thread
        import threading
        
        def process_in_background():
            """Background thread for notifications/webhooks/database actions"""
            import django
            from django.db import connection
            
            # Ensure Django is ready in this thread
            if not django.apps.apps.ready:
                django.setup()
            
            # Close any existing database connections (threads need their own)
            connection.close()
            
            thread_start = time.time()
            logger.info(f"🔄 [FINALIZE-BG] Background processing started for response {response_obj.id}")
            
            # Process email notifications
            try:
                from apps.core.notifications import process_form_notifications
                
                notif_start = time.time()
                notification_results = process_form_notifications(
                    form=form,
                    response=response_obj,
                    answers=answers_dict,
                    event='submission'
                )
                notif_time = (time.time() - notif_start) * 1000
                
                logger.info(f"⏱️ [FINALIZE-BG] Email notifications took: {notif_time:.2f}ms")
                logger.info(f"✅ [FINALIZE-BG] Notifications processed: {notification_results}")
                
            except Exception as e:
                logger.error(f"❌ [FINALIZE-BG] Failed to process notifications for response {response_obj.id}: {e}")
            
            # Trigger webhooks
            try:
                from apps.webhooks.models import trigger_webhooks
                
                webhook_start = time.time()
                
                # Build enriched answers with field names/slugs
                enriched_answers = {}
                for answer in response_obj.answers.all():
                    if answer.question:
                        # Generate field slug from label (same as form builder logic)
                        if answer.question.label:
                            field_slug = answer.question.label.lower()
                            field_slug = re.sub(r'[^a-z0-9]+', '_', field_slug)
                            field_slug = field_slug.strip('_')
                        else:
                            field_slug = f"field_{answer.question.id}"
                        
                        enriched_answers[str(answer.question.id)] = {
                            'field_name': field_slug,
                            'label': answer.question.label,
                            'value': answer.value
                        }
                
                # Include file info in webhook data
                file_info = []
                for file in response_obj.files.all():
                    file_info.append({
                        'id': str(file.id),
                        'filename': file.original_filename,
                        'size': file.file_size,
                        'mime_type': file.mime_type,
                        'url': file.file_url
                    })
                
                webhook_data = {
                    'response_id': response_obj.id,
                    'submitted_at': response_obj.submitted_at.isoformat() if response_obj.submitted_at else None,
                    'respondent': response_obj.respondent.email if response_obj.respondent else None,
                    'answers': enriched_answers,
                    'files': file_info
                }
                
                trigger_webhooks(form, 'submission', webhook_data)
                webhook_time = (time.time() - webhook_start) * 1000
                logger.info(f"⏱️ [FINALIZE-BG] Webhooks took: {webhook_time:.2f}ms")
                logger.info(f"✅ [FINALIZE-BG] Webhooks triggered for response {response_obj.id}")
                
            except Exception as e:
                logger.error(f"❌ [FINALIZE-BG] Failed to trigger webhooks for response {response_obj.id}: {e}")
            
            # Execute database actions
            try:
                db_action_start = time.time()
                execute_database_actions(form, response_obj)
                db_action_time = (time.time() - db_action_start) * 1000
                logger.info(f"⏱️ [FINALIZE-BG] Database actions took: {db_action_time:.2f}ms")
            except Exception as e:
                logger.error(f"❌ [FINALIZE-BG] Failed to execute database actions for response {response_obj.id}: {e}")
            
            # Close database connection
            connection.close()
            
            total_bg_time = (time.time() - thread_start) * 1000
            logger.info(f"🎉 [FINALIZE-BG] Background processing completed in {total_bg_time:.2f}ms ({total_bg_time/1000:.2f}s)")
        
        # Mark as finalized BEFORE background processing to prevent duplicate sends
        response_obj.metadata['finalized'] = True
        response_obj.save(update_fields=['metadata'])
        
        # Start background thread (daemon=True ensures it won't block server shutdown)
        bg_thread = threading.Thread(target=process_in_background, daemon=True)
        bg_thread.start()
        
        total_finalize_time = (time.time() - finalize_start) * 1000
        logger.info(f"🚀 [FINALIZE] Background thread started, returning to user in {total_finalize_time:.2f}ms")
        logger.info(f"⚡ [FINALIZE] User will see confirmation immediately (emails/webhooks processing in background)")
        
        return self.success_response(
            data={'response_id': response_obj.id, 'finalized': True},
            message='Response finalized successfully.'
        )


class PublicFormDraftView(SuccessResponseMixin, APIView):
    """Public endpoint for saving draft responses."""
    
    permission_classes = [AllowAny]
    authentication_classes = [SessionAuthentication]  # Process session cookies for auth
    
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
    authentication_classes = [SessionAuthentication]  # Process session cookies for auth
    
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
    """
    Endpoint for file uploads during form submission.
    
    Updated: 2026-02-09
    Changes: 
    - Improved permission handling with incremental directory creation and permission checks
    - Automatic permission fixing attempts for existing directories
    - Better error messages with specific fix instructions
    - Added comprehensive error handling and logging for debugging production issues
    - Added detailed logging at each step of the upload process
    - Added permission checks and clearer error messages
    - Added response_id support for organizing files in response-specific folders
    - Added question-specific file size and type validation
    - Added SessionAuthentication for authenticated uploads
    """
    
    permission_classes = [AllowAny]
    authentication_classes = [SessionAuthentication]  # Process session cookies for auth
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request, slug):
        """
        Upload a file.
        
        @param request: HTTP request with file, question_id, and optional response_id
        @param slug: Form slug
        @return: JSON response with file upload details
        """
        import traceback
        
        upload_start = time.time()
        logger.info(f"📤 [FILE-UPLOAD] Starting upload for form slug: {slug}")
        
        try:
            from apps.forms.models import Question
            
            # Step 1: Get form
            logger.info(f"📋 [FILE-UPLOAD] Looking up form: {slug}")
            try:
                form = Form.objects.get(slug=slug, status=FormStatus.PUBLISHED)
                logger.info(f"✅ [FILE-UPLOAD] Form found: ID={form.id}, Title={form.title}")
            except Form.DoesNotExist:
                logger.error(f"❌ [FILE-UPLOAD] Form not found or not published: {slug}")
                return Response(
                    {'success': False, 'error': {'code': 'form_not_found', 'message': 'Form not found or not published.'}},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Step 2: Get file from request
            file = request.FILES.get('file')
            question_id = request.data.get('question_id')
            response_id = request.data.get('response_id')
            
            logger.info(f"📦 [FILE-UPLOAD] Request data - question_id: {question_id}, response_id: {response_id}")
            logger.info(f"📦 [FILE-UPLOAD] FILES keys: {list(request.FILES.keys())}")
            
            if not file:
                logger.warning(f"⚠️ [FILE-UPLOAD] No file in request.FILES")
                return Response(
                    {'success': False, 'error': {'code': 'no_file', 'message': 'No file provided.'}},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            logger.info(f"📄 [FILE-UPLOAD] File received: name={file.name}, size={file.size} bytes, type={file.content_type}")
            
            # Step 3: Get question-specific config if available
            question_config = {}
            if question_id:
                try:
                    question = Question.objects.get(id=question_id)
                    question_config = question.config or {}
                    logger.info(f"⚙️ [FILE-UPLOAD] Question config loaded: {question_config}")
                except Question.DoesNotExist:
                    logger.warning(f"⚠️ [FILE-UPLOAD] Question not found: {question_id}")
                    pass
            
            # Step 4: Validate file size
            max_size_mb_raw = question_config.get('max_size', getattr(settings, 'MAX_FILE_SIZE_MB', 5))
            try:
                max_size_mb = int(max_size_mb_raw)
            except (ValueError, TypeError):
                max_size_mb = 5  # Default to 5MB if invalid
            max_size_bytes = max_size_mb * 1024 * 1024
            
            logger.info(f"📏 [FILE-UPLOAD] Max size: {max_size_mb}MB ({max_size_bytes} bytes), File size: {file.size} bytes")
            
            if file.size > max_size_bytes:
                logger.warning(f"⚠️ [FILE-UPLOAD] File too large: {file.size} > {max_size_bytes}")
                return Response(
                    {'success': False, 'error': {'code': 'file_too_large', 'message': f'File size exceeds maximum of {max_size_mb}MB.'}},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Step 5: Validate file type
            ext = file.name.rsplit('.', 1)[-1].lower() if '.' in file.name else ''
            logger.info(f"🔍 [FILE-UPLOAD] File extension: {ext}")
            
            question_allowed_types = question_config.get('allowed_types', None)
            
            if question_allowed_types:
                if isinstance(question_allowed_types, str):
                    allowed_types = [t.strip().lower().lstrip('.') for t in question_allowed_types.split(',')]
                else:
                    allowed_types = [t.strip().lower().lstrip('.') for t in question_allowed_types]
                
                allowed_extensions = [t for t in allowed_types if '/' not in t and t != '*']
                logger.info(f"✅ [FILE-UPLOAD] Question allowed extensions: {allowed_extensions}")
                
                if allowed_extensions and ext not in allowed_extensions:
                    logger.warning(f"⚠️ [FILE-UPLOAD] Invalid file type: .{ext} not in {allowed_extensions}")
                    return Response(
                        {'success': False, 'error': {
                            'code': 'invalid_file_type', 
                            'message': f'File type .{ext} is not allowed. Allowed types: {", ".join(allowed_extensions)}'
                        }},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            else:
                allowed_extensions = getattr(settings, 'ALLOWED_FILE_EXTENSIONS', ['jpg', 'jpeg', 'png', 'gif', 'pdf', 'doc', 'docx', 'xls', 'xlsx'])
                logger.info(f"✅ [FILE-UPLOAD] Global allowed extensions: {allowed_extensions}")
                
                if ext not in allowed_extensions:
                    logger.warning(f"⚠️ [FILE-UPLOAD] Invalid file type: .{ext} not in {allowed_extensions}")
                    return Response(
                        {'success': False, 'error': {'code': 'invalid_file_type', 'message': f'File type .{ext} is not allowed.'}},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Step 6: Validate and get response if provided
            response_obj = None
            if response_id:
                try:
                    response_obj = FormResponse.objects.get(id=response_id, form=form)
                    logger.info(f"✅ [FILE-UPLOAD] Response found: ID={response_obj.id}")
                except FormResponse.DoesNotExist:
                    logger.warning(f"⚠️ [FILE-UPLOAD] Response not found: {response_id}, will create folder without response subfolder")
                    pass
            
            # Step 7: Prepare file paths
            file_uuid = uuid.uuid4()
            stored_filename = f"{file_uuid}.{ext}"
            
            if response_obj:
                upload_dir = os.path.join(settings.MEDIA_ROOT, 'responses', str(form.id), str(response_obj.id))
                file_path = os.path.join('responses', str(form.id), str(response_obj.id), stored_filename)
            else:
                upload_dir = os.path.join(settings.MEDIA_ROOT, 'responses', str(form.id))
                file_path = os.path.join('responses', str(form.id), stored_filename)
            
            full_path = os.path.join(settings.MEDIA_ROOT, file_path)
            
            logger.info(f"📁 [FILE-UPLOAD] MEDIA_ROOT: {settings.MEDIA_ROOT}")
            logger.info(f"📁 [FILE-UPLOAD] Upload directory: {upload_dir}")
            logger.info(f"📁 [FILE-UPLOAD] Full file path: {full_path}")
            
            # Step 8: Check MEDIA_ROOT exists and is writable
            if not os.path.exists(settings.MEDIA_ROOT):
                logger.error(f"❌ [FILE-UPLOAD] MEDIA_ROOT does not exist: {settings.MEDIA_ROOT}")
                try:
                    os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
                    logger.info(f"✅ [FILE-UPLOAD] Created MEDIA_ROOT: {settings.MEDIA_ROOT}")
                except Exception as e:
                    logger.error(f"❌ [FILE-UPLOAD] Failed to create MEDIA_ROOT: {e}")
                    logger.error(f"📝 [FILE-UPLOAD] Traceback: {traceback.format_exc()}")
                    return Response(
                        {'success': False, 'error': {
                            'code': 'storage_error',
                            'message': f'Storage directory does not exist and could not be created. Path: {settings.MEDIA_ROOT}'
                        }},
                        status=status.HTTP_500_INTERNAL_SERVER_ERROR
                    )
            
            # Check if MEDIA_ROOT is writable
            if not os.access(settings.MEDIA_ROOT, os.W_OK):
                logger.error(f"❌ [FILE-UPLOAD] MEDIA_ROOT is not writable: {settings.MEDIA_ROOT}")
                import stat
                stat_info = os.stat(settings.MEDIA_ROOT)
                logger.error(f"📝 [FILE-UPLOAD] MEDIA_ROOT permissions: {oct(stat_info.st_mode)}")
                return Response(
                    {'success': False, 'error': {
                        'code': 'permission_error',
                        'message': f'Storage directory is not writable. Path: {settings.MEDIA_ROOT}'
                    }},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            # Step 9: Create upload directory with proper permissions
            logger.info(f"📁 [FILE-UPLOAD] Creating upload directory: {upload_dir}")
            try:
                # Check and create parent directories one by one to handle permissions
                # Normalize the path and build it up component by component
                normalized_path = os.path.normpath(upload_dir)
                path_parts = normalized_path.split(os.sep)
                
                # Build path incrementally, starting from root for absolute paths
                if os.path.isabs(normalized_path):
                    current_path = os.sep
                else:
                    current_path = ''
                
                for part in path_parts:
                    if not part or part == '.':  # Skip empty parts and current dir
                        continue
                    current_path = os.path.join(current_path, part) if current_path else part
                    
                    # Check if this path component exists
                    if not os.path.exists(current_path):
                        logger.info(f"📁 [FILE-UPLOAD] Creating directory: {current_path}")
                        try:
                            os.makedirs(current_path, mode=0o755, exist_ok=True)
                            logger.info(f"✅ [FILE-UPLOAD] Created: {current_path}")
                        except PermissionError as pe:
                            logger.error(f"❌ [FILE-UPLOAD] Permission denied creating: {current_path}")
                            logger.error(f"📝 [FILE-UPLOAD] Error: {pe}")
                            return Response(
                                {'success': False, 'error': {
                                    'code': 'permission_error',
                                    'message': f'Permission denied creating directory: {current_path}. The directory may have been created by a different user. Please fix permissions on the media directory.'
                                }},
                                status=status.HTTP_500_INTERNAL_SERVER_ERROR
                            )
                    else:
                        # Directory exists, check if writable
                        if not os.access(current_path, os.W_OK):
                            logger.warning(f"⚠️ [FILE-UPLOAD] Directory exists but not writable: {current_path}")
                            import stat
                            stat_info = os.stat(current_path)
                            logger.warning(f"📝 [FILE-UPLOAD] Current permissions: {oct(stat_info.st_mode)}, owner: {stat_info.st_uid}:{stat_info.st_gid}")
                            
                            # Try to fix permissions (this will fail if we're not the owner, but worth trying)
                            try:
                                os.chmod(current_path, 0o755)
                                logger.info(f"✅ [FILE-UPLOAD] Fixed permissions on: {current_path}")
                            except PermissionError:
                                logger.error(f"❌ [FILE-UPLOAD] Cannot fix permissions on: {current_path}")
                                return Response(
                                    {'success': False, 'error': {
                                        'code': 'permission_error',
                                        'message': f'Directory exists but is not writable: {current_path}. Please fix permissions on the media directory. Run: chmod -R 755 /app/media or chown -R formbuilder:formbuilder /app/media'
                                    }},
                                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                                )
                
                logger.info(f"✅ [FILE-UPLOAD] Upload directory ready: {upload_dir}")
            except OSError as e:
                logger.error(f"❌ [FILE-UPLOAD] Failed to create upload directory: {e}")
                logger.error(f"📝 [FILE-UPLOAD] Traceback: {traceback.format_exc()}")
                return Response(
                    {'success': False, 'error': {
                        'code': 'directory_creation_error',
                        'message': f'Failed to create upload directory. Path: {upload_dir}, Error: {str(e)}'
                    }},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            # Final check if upload directory is writable
            if not os.access(upload_dir, os.W_OK):
                logger.error(f"❌ [FILE-UPLOAD] Upload directory is not writable: {upload_dir}")
                import stat
                stat_info = os.stat(upload_dir)
                logger.error(f"📝 [FILE-UPLOAD] Upload directory permissions: {oct(stat_info.st_mode)}")
                return Response(
                    {'success': False, 'error': {
                        'code': 'permission_error',
                        'message': f'Upload directory is not writable. Path: {upload_dir}'
                    }},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            # Step 10: Write file to disk
            logger.info(f"💾 [FILE-UPLOAD] Writing file to: {full_path}")
            try:
                md5 = hashlib.md5()
                with open(full_path, 'wb') as dest:
                    chunk_count = 0
                    for chunk in file.chunks():
                        md5.update(chunk)
                        dest.write(chunk)
                        chunk_count += 1
                    logger.info(f"✅ [FILE-UPLOAD] File written successfully ({chunk_count} chunks)")
            except IOError as e:
                logger.error(f"❌ [FILE-UPLOAD] Failed to write file: {e}")
                logger.error(f"📝 [FILE-UPLOAD] Traceback: {traceback.format_exc()}")
                # Try to clean up partial file
                try:
                    if os.path.exists(full_path):
                        os.remove(full_path)
                        logger.info(f"🧹 [FILE-UPLOAD] Cleaned up partial file: {full_path}")
                except:
                    pass
                return Response(
                    {'success': False, 'error': {
                        'code': 'file_write_error',
                        'message': f'Failed to write file to disk. Path: {full_path}, Error: {str(e)}'
                    }},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            # Verify file was written
            if not os.path.exists(full_path):
                logger.error(f"❌ [FILE-UPLOAD] File does not exist after write: {full_path}")
                return Response(
                    {'success': False, 'error': {
                        'code': 'file_write_error',
                        'message': 'File was not written to disk.'
                    }},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            file_size_on_disk = os.path.getsize(full_path)
            logger.info(f"✅ [FILE-UPLOAD] File verified on disk: {file_size_on_disk} bytes (expected {file.size} bytes)")
            
            if file_size_on_disk != file.size:
                logger.warning(f"⚠️ [FILE-UPLOAD] File size mismatch: disk={file_size_on_disk}, expected={file.size}")
            
            # Step 11: Create database record
            logger.info(f"💾 [FILE-UPLOAD] Creating FileUpload database record")
            try:
                upload = FileUpload.objects.create(
                    response=response_obj,
                    question_id=question_id if question_id else None,
                    uploaded_by=request.user if request.user.is_authenticated else None,
                    original_filename=file.name,
                    stored_filename=stored_filename,
                    file_path=file_path,
                    file_size=file.size,
                    mime_type=file.content_type or 'application/octet-stream',
                    checksum=md5.hexdigest()
                )
                logger.info(f"✅ [FILE-UPLOAD] FileUpload record created: ID={upload.id}")
            except Exception as e:
                logger.error(f"❌ [FILE-UPLOAD] Failed to create FileUpload record: {e}")
                logger.error(f"📝 [FILE-UPLOAD] Traceback: {traceback.format_exc()}")
                # Try to clean up file
                try:
                    if os.path.exists(full_path):
                        os.remove(full_path)
                        logger.info(f"🧹 [FILE-UPLOAD] Cleaned up file after DB error: {full_path}")
                except:
                    pass
                return Response(
                    {'success': False, 'error': {
                        'code': 'database_error',
                        'message': f'Failed to save file record to database. Error: {str(e)}'
                    }},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            upload_time = (time.time() - upload_start) * 1000
            logger.info(f"🎉 [FILE-UPLOAD] Upload completed successfully in {upload_time:.2f}ms")
            
            return self.created_response(data=FileUploadSerializer(upload).data, message='File uploaded successfully.')
            
        except Exception as e:
            upload_time = (time.time() - upload_start) * 1000
            logger.error(f"❌ [FILE-UPLOAD] Unexpected error after {upload_time:.2f}ms: {e}")
            logger.error(f"📝 [FILE-UPLOAD] Traceback: {traceback.format_exc()}")
            return Response(
                {'success': False, 'error': {
                    'code': 'upload_error',
                    'message': f'An unexpected error occurred during file upload: {str(e)}'
                }},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

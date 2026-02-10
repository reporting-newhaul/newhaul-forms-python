# =============================================================================
# Form Builder - Response Serializers
# Created: 2025-12-07
# Updated: 2026-02-10
# Changes: 
# - Added answer_previews to FormResponseListSerializer for custom column display (2026-02-10)
#   * Returns a dict of question_id -> display_value for configured question columns
#   * Populated via serializer context from the viewset list method
# - Store display_label at submission time for select-type questions (2026-01-11)
#   * Added get_display_label_for_submission helper to fetch labels from datasources/options
#   * Updated FormResponseSubmitSerializer and FormResponseDraftSerializer to populate display_label
#   * display_label field now exposed in ResponseAnswerSerializer for frontend
#   * Solves issue where datasource filters hide historical values
# - Enhanced get_question_options to fetch datasource options for dropdown_dynamic (2026-01-11)
#   * Queries datasource to get available options for dropdown_dynamic/dropdown_cascade
#   * Enables proper label display in response views for dynamic dropdowns
# - Added NotificationLogSerializer for viewing notification logs (2025-12-29)
# - Conditional required validation via logic rules (2025-12-27)
#   * REQUIRE action makes optional questions required
#   * UNREQUIRE action makes required questions optional
#   * Both base required and logic-based required are enforced
# - Skip validation for hidden questions/sections (2025-12-27)
#   * Evaluates logic rules to determine which questions are hidden
#   * Respects is_visible property and show/hide logic rules
#   * Hidden questions are not validated as required
# - Added question_options and question_config to ResponseAnswerSerializer for response editing (2025-12-23)
# - Added server-side validation for date restrictions (weekdays, weekends, specific days, custom list) (2025-12-22)
#   * Specific days of week now supports multiple days (e.g., Mon, Wed, Fri)
# - Added server-side validation for time min/max restrictions (2025-12-22)
# - Added server-side validation for slider/scale min/max range (2025-12-22)
# - Removed URL validation as QuestionType.URL doesn't exist in model
# - Added matrix validation: required matrix questions validate all rows are answered (2025-12-15)
# Description: Serializers for form responses, answers, file uploads, and notification logs
# =============================================================================
"""
Serializers for response collection.

Provides serializers for:
- Response submission
- Answer validation
- File upload handling
- Response retrieval
- Notification logs
"""

from rest_framework import serializers
from django.utils import timezone
import logging

from apps.users.serializers import UserMinimalSerializer
from apps.forms.models import Form, Question, QuestionType, FormSection, QuestionOption
from apps.logic.models import evaluate_rules_for_form
from apps.datasources.models import DataSource
from apps.datasources.engine import DataSourceEngine
from .models import FormResponse, ResponseAnswer, FileUpload, ResponseStatus, NotificationLog, NotificationStatus

logger = logging.getLogger(__name__)


def get_display_label_for_submission(question, value):
    """
    Get display label for a question answer at submission time.
    
    @param question: Question instance
    @param value: Answer value (usually an ID for dynamic dropdowns)
    @return: Display label or None if not applicable
    """
    if not value or not question:
        return None
    
    q_type = question.type
    
    # Only process select-type questions that may have labels
    if q_type not in ['dropdown', 'dropdown_dynamic', 'dropdown_cascade', 'radio', 'image_choice']:
        return None
    
    # For dynamic dropdowns, query the datasource
    if q_type in ['dropdown_dynamic', 'dropdown_cascade'] and question.datasource_id:
        try:
            datasource = DataSource.objects.get(id=question.datasource_id)
            
            # Fetch options from datasource
            engine = DataSourceEngine(datasource)
            options = engine.fetch_options()
            
            # Find matching option
            value_str = str(value).strip()
            for option in options:
                if str(option.get('value', '')).strip() == value_str:
                    return option.get('label', '')
            
        except DataSource.DoesNotExist:
            logger.warning(f"Datasource {question.datasource_id} not found for question {question.id}")
        except Exception as e:
            logger.error(f"Error fetching label from datasource for question {question.id}: {e}")
    
    # For static dropdowns/radio/image_choice, query QuestionOption
    else:
        try:
            value_str = str(value).strip()
            option = QuestionOption.objects.filter(
                question=question,
                value=value_str
            ).first()
            
            if option:
                return option.label
                
        except Exception as e:
            logger.error(f"Error fetching static option for question {question.id}: {e}")
    
    return None


class ResponseAnswerSerializer(serializers.ModelSerializer):
    """Serializer for response answers."""
    
    question_id = serializers.IntegerField(source='question.id', read_only=True, allow_null=True)
    question_label = serializers.SerializerMethodField()
    question_type = serializers.SerializerMethodField()
    question_deleted = serializers.SerializerMethodField()
    question_options = serializers.SerializerMethodField()
    question_config = serializers.SerializerMethodField()
    display_value = serializers.CharField(read_only=True)
    
    class Meta:
        model = ResponseAnswer
        fields = [
            'id', 'question_id', 'question_label', 'question_type',
            'question_deleted', 'question_options', 'question_config',
            'value', 'values', 'display_value', 'display_label', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def get_question_label(self, obj):
        """Get label from question or stored value if question deleted."""
        if obj.question:
            return obj.question.label
        return obj.question_label or 'Deleted Question'
    
    def get_question_type(self, obj):
        """Get type from question or stored value if question deleted."""
        if obj.question:
            return obj.question.type
        return obj.question_type or 'unknown'
    
    def get_question_deleted(self, obj):
        """Indicate if the original question was deleted."""
        return obj.question is None
    
    def get_question_options(self, obj):
        """Get options for choice-type questions (for editing and display)."""
        import logging
        logger = logging.getLogger(__name__)
        
        if not obj.question:
            return []
        
        # For dropdown_dynamic and dropdown_cascade, fetch from datasource
        if obj.question.type in ['dropdown_dynamic', 'dropdown_cascade']:
            try:
                from apps.datasources.models import DataSource
                from apps.datasources.engine import DataSourceEngine
                
                datasource_id = obj.question.datasource_id
                
                if datasource_id:
                    datasource = DataSource.objects.get(id=datasource_id, is_active=True)
                    
                    # Use DataSourceEngine to fetch data (already formatted with 'value' and 'label' keys)
                    engine = DataSourceEngine(datasource)
                    results = engine.fetch_options()
                    
                    # Convert to frontend format (results already have 'value' and 'label')
                    options = []
                    for option in results:
                        options.append({
                            'id': None,
                            'label': option.get('label', ''),
                            'value': option.get('value', ''),
                            'image_url': None
                        })
                    
                    return options
            except Exception as e:
                logger.error(f"Error fetching options from datasource for question {obj.question.id}: {e}")
                # Fall through to return static options or empty
        
        # For static option questions, return QuestionOption records
        if hasattr(obj.question, 'options'):
            return [
                {
                    'id': opt.id, 
                    'label': opt.label, 
                    'value': opt.value or opt.label,
                    'image_url': opt.image_url or None  # For image_choice questions
                }
                for opt in obj.question.options.all()
            ]
        return []
    
    def get_question_config(self, obj):
        """Get question config for specialized rendering."""
        if obj.question:
            return obj.question.config or {}
        return {}


class ResponseAnswerCreateSerializer(serializers.Serializer):
    """Serializer for creating/updating answers during submission."""
    
    question_id = serializers.IntegerField()
    value = serializers.CharField(required=False, allow_blank=True, default='')
    values = serializers.ListField(
        child=serializers.JSONField(),
        required=False,
        default=list
    )


class FileUploadSerializer(serializers.ModelSerializer):
    """Serializer for file uploads."""
    
    file_url = serializers.CharField(read_only=True)
    is_image = serializers.BooleanField(read_only=True)
    extension = serializers.CharField(read_only=True)
    
    class Meta:
        model = FileUpload
        fields = [
            'id', 'original_filename', 'file_url', 'file_size',
            'mime_type', 'is_image', 'extension', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class FormResponseListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing responses.
    
    Supports answer_previews via serializer context for custom column display.
    When question_column_ids is passed in context, returns a dict of
    question_id -> display_value for each configured question column.
    """
    
    respondent = UserMinimalSerializer(read_only=True)
    form_title = serializers.CharField(source='form.title', read_only=True)
    completion_time = serializers.FloatField(read_only=True)
    answer_count = serializers.SerializerMethodField()
    answer_previews = serializers.SerializerMethodField()
    ip_address = serializers.CharField(read_only=True)
    
    class Meta:
        model = FormResponse
        fields = [
            'id', 'form', 'form_title', 'respondent', 'status',
            'submitted_at', 'created_at', 'completion_time', 'answer_count',
            'answer_previews', 'ip_address'
        ]
    
    def get_answer_count(self, obj):
        """
        Get the number of answers for this response.
        
        @param obj: FormResponse instance.
        @return: Integer count of answers.
        """
        return obj.answers.count()
    
    def get_answer_previews(self, obj):
        """
        Get answer display values for configured question columns.
        
        Uses prefetched answers when available. Returns a dict mapping
        question_id (as string) to the display value for that answer.
        
        @param obj: FormResponse instance.
        @return: Dict of question_id -> display_value.
        """
        question_ids = self.context.get('question_column_ids', [])
        if not question_ids:
            return {}
        
        # Use prefetched answers to avoid N+1 queries
        previews = {}
        for answer in obj.answers.all():
            q_id = answer.question_id
            if q_id in question_ids:
                # Prefer display_label, then display_value, then value
                display = answer.display_label or answer.display_value or answer.value or ''
                # For checkbox/multi-select, show comma-separated values
                if answer.values and isinstance(answer.values, list) and len(answer.values) > 0:
                    if answer.display_label:
                        display = answer.display_label
                    else:
                        display = ', '.join(str(v) for v in answer.values)
                previews[str(q_id)] = display
        
        return previews


class FormResponseDetailSerializer(serializers.ModelSerializer):
    """Serializer for response details with all answers."""
    
    respondent = UserMinimalSerializer(read_only=True)
    answers = ResponseAnswerSerializer(many=True, read_only=True)
    files = FileUploadSerializer(many=True, read_only=True)
    form_title = serializers.CharField(source='form.title', read_only=True)
    completion_time = serializers.FloatField(read_only=True)
    
    class Meta:
        model = FormResponse
        fields = [
            'id', 'form', 'form_title', 'respondent', 'status',
            'resume_token', 'submitted_at', 'ip_address', 'user_agent',
            'metadata', 'created_at', 'updated_at', 'completion_time',
            'answers', 'files'
        ]


class FormResponseSubmitSerializer(serializers.Serializer):
    """
    Serializer for submitting form responses.
    
    Handles both new submissions and updates to draft responses.
    """
    
    answers = ResponseAnswerCreateSerializer(many=True)
    metadata = serializers.JSONField(required=False, default=dict)
    resume_token = serializers.CharField(required=False, allow_blank=True)
    
    def validate_answers(self, answers):
        """Validate all answers, respecting logic rules for hidden questions/sections."""
        form = self.context.get('form')
        
        if not form:
            raise serializers.ValidationError("Form not found")
        
        # Get all questions for the form with their sections
        questions = {q.id: q for q in Question.objects.filter(section__form=form).select_related('section')}
        sections = {s.id: s for s in FormSection.objects.filter(form=form)}
        
        # Build answers dict for logic evaluation (question_id -> value)
        answers_dict = {}
        for answer in answers:
            q_id = answer.get('question_id')
            value = answer.get('value') or answer.get('values')
            if value:
                answers_dict[q_id] = value
        
        # Evaluate logic rules to determine hidden questions/sections
        logic_result = evaluate_rules_for_form(form, answers_dict)
        hidden_questions = set(logic_result.get('hidden_questions', []))
        shown_questions = set(logic_result.get('shown_questions', []))
        hidden_sections = set(logic_result.get('hidden_sections', []))
        shown_sections = set(logic_result.get('shown_sections', []))
        required_by_logic = set(logic_result.get('required_questions', []))
        optional_by_logic = set(logic_result.get('optional_questions', []))
        
        def is_question_required(question):
            """Check if a question is required (base required OR logic required)."""
            # Logic can make an optional question required
            if question.id in required_by_logic:
                return True
            # Logic can make a required question optional
            if question.id in optional_by_logic:
                return False
            # Fall back to base required setting
            return question.required
        
        def is_question_hidden(question):
            """Check if a question is hidden by initial state or logic."""
            section = question.section
            
            # Check if section is hidden
            section_initially_hidden = not section.is_visible
            section_hidden_by_logic = section.id in hidden_sections
            section_shown_by_logic = section.id in shown_sections
            
            if section_hidden_by_logic:
                return True
            if section_initially_hidden and not section_shown_by_logic:
                return True
            
            # Check if question is hidden
            question_initially_hidden = not question.is_visible
            question_hidden_by_logic = question.id in hidden_questions
            question_shown_by_logic = question.id in shown_questions
            
            if question_hidden_by_logic:
                return True
            if question_initially_hidden and not question_shown_by_logic:
                return True
            
            return False
        
        # Validate each answer
        errors = []
        for answer in answers:
            question_id = answer.get('question_id')
            
            if question_id not in questions:
                errors.append(f"Question {question_id} not found in this form")
                continue
            
            question = questions[question_id]
            
            # Skip validation for hidden questions
            if is_question_hidden(question):
                continue
            
            error = self._validate_answer(question, answer, is_question_required(question))
            if error:
                errors.append(error)
        
        # Check required questions (skip hidden ones, respect logic-based requirements)
        # Note: file_upload questions are validated separately since files are uploaded
        # after the response is created (to get the response_id for folder structure)
        answer_question_ids = {a['question_id'] for a in answers}
        for q_id, question in questions.items():
            # Skip hidden questions
            if is_question_hidden(question):
                continue
            
            # Check if required (base required OR logic-based required)
            if is_question_required(question) and q_id not in answer_question_ids:
                # Skip file_upload - files are uploaded after response creation
                if question.type == QuestionType.FILE_UPLOAD:
                    continue
                # Check if it's an input type question
                if question.is_input_type:
                    errors.append(f"'{question.label}' is required")
        
        if errors:
            raise serializers.ValidationError(errors)
        
        return answers
    
    def _validate_answer(self, question, answer, is_required=None):
        """
        Validate a single answer against question rules.
        
        @param question: Question model instance.
        @param answer: Answer data dict.
        @param is_required: Whether the question is required (includes logic-based).
                           If None, falls back to question.required.
        @return: Error message or None.
        """
        value = answer.get('value', '')
        values = answer.get('values', [])
        
        # Determine if required (use passed value or fall back to base required)
        required = is_required if is_required is not None else question.required
        
        # Check required
        if required:
            if not value and not values:
                return f"'{question.label}' is required"
        
        # Skip further validation if empty and not required
        if not value and not values:
            return None
        
        # Type-specific validation
        q_type = question.type
        config = question.config or {}
        
        # Email validation
        if q_type == QuestionType.EMAIL and value:
            import re
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, value):
                return f"'{question.label}' must be a valid email address"
        
        # Number validation
        if q_type == QuestionType.NUMBER and value:
            try:
                num = float(value)
                if 'min' in config and num < config['min']:
                    return f"'{question.label}' must be at least {config['min']}"
                if 'max' in config and num > config['max']:
                    return f"'{question.label}' must be at most {config['max']}"
            except ValueError:
                return f"'{question.label}' must be a valid number"
        
        # Phone validation
        if q_type == QuestionType.PHONE and value:
            import re
            phone_pattern = r'^[\d\s\-\+\(\)]{7,20}$'
            if not re.match(phone_pattern, value):
                return f"'{question.label}' must be a valid phone number"
        
        # Text length validation
        if q_type in [QuestionType.TEXT_SHORT, QuestionType.TEXT_LONG] and value:
            if 'min_length' in config and len(value) < config['min_length']:
                return f"'{question.label}' must be at least {config['min_length']} characters"
            if 'max_length' in config and len(value) > config['max_length']:
                return f"'{question.label}' must be at most {config['max_length']} characters"
        
        # Matrix validation - ensure all rows are answered if required
        if q_type == QuestionType.MATRIX and question.required and value:
            try:
                import json
                matrix_answer = json.loads(value)
                rows = config.get('rows', [])
                
                if rows and isinstance(matrix_answer, dict):
                    # Check that all rows have been answered
                    answered_rows = len(matrix_answer)
                    total_rows = len(rows)
                    
                    if answered_rows < total_rows:
                        return f"'{question.label}' requires all {total_rows} rows to be answered ({answered_rows} of {total_rows} completed)"
            except (json.JSONDecodeError, TypeError):
                return f"'{question.label}' has invalid matrix data"
        
        # Date validation
        if q_type == QuestionType.DATE and value:
            from datetime import datetime
            
            try:
                date_obj = datetime.strptime(value, '%Y-%m-%d').date()
                
                # Check min/max date
                if 'min_date' in config and config['min_date']:
                    min_date = datetime.strptime(config['min_date'], '%Y-%m-%d').date()
                    if date_obj < min_date:
                        return f"'{question.label}' must be {min_date.strftime('%B %d, %Y')} or later"
                
                if 'max_date' in config and config['max_date']:
                    max_date = datetime.strptime(config['max_date'], '%Y-%m-%d').date()
                    if date_obj > max_date:
                        return f"'{question.label}' must be {max_date.strftime('%B %d, %Y')} or earlier"
                
                # Check date restrictions
                restriction = config.get('date_restriction', '')
                
                if restriction == 'weekdays':
                    if date_obj.weekday() >= 5:  # Saturday=5, Sunday=6
                        return f"'{question.label}' must be a weekday (Monday-Friday)"
                
                elif restriction == 'weekends':
                    if date_obj.weekday() < 5:
                        return f"'{question.label}' must be a weekend day (Saturday-Sunday)"
                
                elif restriction == 'specific_day_of_week':
                    allowed_days = config.get('allowed_days_of_week', [])
                    if allowed_days:
                        day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
                        # Convert to list if single value
                        if not isinstance(allowed_days, list):
                            allowed_days = [allowed_days]
                        
                        # Convert allowed days to Python weekday format (0=Monday, 6=Sunday)
                        allowed_weekdays = []
                        for day in allowed_days:
                            # Input: 0=Sunday, 1=Monday, ..., 6=Saturday
                            # Python: 0=Monday, ..., 6=Sunday
                            weekday = 6 if int(day) == 0 else int(day) - 1
                            allowed_weekdays.append(weekday)
                        
                        if date_obj.weekday() not in allowed_weekdays:
                            # Build readable error message
                            day_labels = [day_names[wd] for wd in sorted(allowed_weekdays)]
                            if len(day_labels) == 1:
                                return f"'{question.label}' must be a {day_labels[0]}"
                            elif len(day_labels) == 2:
                                return f"'{question.label}' must be a {day_labels[0]} or {day_labels[1]}"
                            else:
                                last = day_labels.pop()
                                return f"'{question.label}' must be a {', '.join(day_labels)}, or {last}"
                
                elif restriction == 'specific_day_of_month':
                    allowed_days = config.get('allowed_days_of_month', '')
                    if allowed_days:
                        from calendar import monthrange
                        days_list = [d.strip() for d in str(allowed_days).split(',')]
                        last_day = monthrange(date_obj.year, date_obj.month)[1]
                        
                        is_allowed = False
                        for day_str in days_list:
                            if day_str == 'last' and date_obj.day == last_day:
                                is_allowed = True
                                break
                            try:
                                if int(day_str) == date_obj.day:
                                    is_allowed = True
                                    break
                            except ValueError:
                                continue
                        
                        if not is_allowed:
                            return f"'{question.label}' must be on day(s) {allowed_days} of the month"
                
                elif restriction == 'custom_list':
                    allowed_dates = config.get('allowed_dates', '')
                    if allowed_dates:
                        date_list = [d.strip() for d in str(allowed_dates).split(',')]
                        if value not in date_list:
                            return f"'{question.label}' is not an allowed date"
                
            except ValueError:
                return f"'{question.label}' must be a valid date in YYYY-MM-DD format"
        
        # Time validation
        if q_type == QuestionType.TIME and value:
            from datetime import datetime
            
            try:
                # Parse time value (HH:MM or HH:MM:SS)
                time_parts = value.split(':')
                if len(time_parts) >= 2:
                    time_obj = datetime.strptime(':'.join(time_parts[:3]), '%H:%M:%S' if len(time_parts) == 3 else '%H:%M').time()
                    
                    # Check min/max time
                    if 'min_time' in config and config['min_time']:
                        min_parts = config['min_time'].split(':')
                        min_time = datetime.strptime(':'.join(min_parts[:3]), '%H:%M:%S' if len(min_parts) == 3 else '%H:%M').time()
                        if time_obj < min_time:
                            return f"'{question.label}' must be {config['min_time']} or later"
                    
                    if 'max_time' in config and config['max_time']:
                        max_parts = config['max_time'].split(':')
                        max_time = datetime.strptime(':'.join(max_parts[:3]), '%H:%M:%S' if len(max_parts) == 3 else '%H:%M').time()
                        if time_obj > max_time:
                            return f"'{question.label}' must be {config['max_time']} or earlier"
            except ValueError:
                return f"'{question.label}' must be a valid time in HH:MM or HH:MM:SS format"
        
        # Slider/Scale validation (for min/max range)
        if q_type == QuestionType.SLIDER and value:
            try:
                num = float(value)
                min_val = config.get('min', 0)
                max_val = config.get('max', 100)
                
                if num < min_val or num > max_val:
                    return f"'{question.label}' must be between {min_val} and {max_val}"
            except ValueError:
                return f"'{question.label}' must be a valid number"
        
        return None
    
    def create(self, validated_data):
        """
        Create or update a form response.
        
        @param validated_data: Validated submission data.
        @return: FormResponse instance.
        """
        form = self.context['form']
        request = self.context['request']
        answers_data = validated_data.get('answers', [])
        metadata = validated_data.get('metadata', {})
        resume_token = validated_data.get('resume_token', '')
        
        # Try to find existing draft response
        response = None
        if resume_token:
            try:
                response = FormResponse.objects.get(
                    resume_token=resume_token,
                    form=form,
                    status__in=[ResponseStatus.DRAFT, ResponseStatus.PARTIAL]
                )
            except FormResponse.DoesNotExist:
                pass
        
        # Get client info
        ip_address = self._get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')[:500]
        
        if response:
            # Update existing response
            response.status = ResponseStatus.SUBMITTED
            response.submitted_at = timezone.now()
            response.ip_address = ip_address
            response.user_agent = user_agent
            response.metadata = {**response.metadata, **metadata}
            response.save()
            
            # Delete old answers and create new ones
            response.answers.all().delete()
        else:
            # Create new response
            response = FormResponse.objects.create(
                form=form,
                respondent=request.user if request.user.is_authenticated else None,
                status=ResponseStatus.SUBMITTED,
                submitted_at=timezone.now(),
                ip_address=ip_address,
                user_agent=user_agent,
                metadata=metadata
            )
        
        # Create answers
        questions_cache = {}
        for answer_data in answers_data:
            question_id = answer_data['question_id']
            value = answer_data.get('value', '')
            values = answer_data.get('values', [])
            
            # Fetch question if not cached
            if question_id not in questions_cache:
                try:
                    questions_cache[question_id] = Question.objects.get(id=question_id)
                except Question.DoesNotExist:
                    questions_cache[question_id] = None
            
            question = questions_cache[question_id]
            display_label = ''
            
            # Get display label for single-value select questions
            if question and value:
                display_label = get_display_label_for_submission(question, value) or ''
            
            ResponseAnswer.objects.create(
                response=response,
                question_id=question_id,
                value=value,
                values=values,
                display_label=display_label
            )
        
        return response
    
    def _get_client_ip(self, request):
        """Extract client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '127.0.0.1')


class FormResponseEditSerializer(serializers.ModelSerializer):
    """Serializer for editing responses (admin only)."""
    
    answers = ResponseAnswerCreateSerializer(many=True, required=False)
    
    class Meta:
        model = FormResponse
        fields = ['status', 'metadata', 'answers']
    
    def update(self, instance, validated_data):
        """
        Update a response and its answers.
        
        @param instance: FormResponse instance.
        @param validated_data: Validated data.
        @return: Updated FormResponse instance.
        """
        answers_data = validated_data.pop('answers', None)
        
        # Update response fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update answers if provided
        if answers_data is not None:
            for answer_data in answers_data:
                ResponseAnswer.objects.update_or_create(
                    response=instance,
                    question_id=answer_data['question_id'],
                    defaults={
                        'value': answer_data.get('value', ''),
                        'values': answer_data.get('values', [])
                    }
                )
        
        return instance


class FormResponseDraftSerializer(serializers.Serializer):
    """Serializer for saving draft/partial responses."""
    
    answers = ResponseAnswerCreateSerializer(many=True)
    metadata = serializers.JSONField(required=False, default=dict)
    
    def create(self, validated_data):
        """
        Create or update a draft response.
        
        @param validated_data: Validated draft data.
        @return: FormResponse instance.
        """
        form = self.context['form']
        request = self.context['request']
        resume_token = self.context.get('resume_token')
        answers_data = validated_data.get('answers', [])
        metadata = validated_data.get('metadata', {})
        
        # Try to find existing draft
        response = None
        if resume_token:
            try:
                response = FormResponse.objects.get(
                    resume_token=resume_token,
                    form=form,
                    status__in=[ResponseStatus.DRAFT, ResponseStatus.PARTIAL]
                )
            except FormResponse.DoesNotExist:
                pass
        
        if response:
            # Update existing draft
            response.status = ResponseStatus.PARTIAL
            response.metadata = {**response.metadata, **metadata}
            response.save()
        else:
            # Create new draft
            response = FormResponse.objects.create(
                form=form,
                respondent=request.user if request.user.is_authenticated else None,
                status=ResponseStatus.DRAFT,
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                metadata=metadata
            )
        
        # Update answers (upsert)
        questions_cache = {}
        for answer_data in answers_data:
            question_id = answer_data['question_id']
            value = answer_data.get('value', '')
            values = answer_data.get('values', [])
            
            # Fetch question if not cached
            if question_id not in questions_cache:
                try:
                    questions_cache[question_id] = Question.objects.get(id=question_id)
                except Question.DoesNotExist:
                    questions_cache[question_id] = None
            
            question = questions_cache[question_id]
            display_label = ''
            
            # Get display label for single-value select questions
            if question and value:
                display_label = get_display_label_for_submission(question, value) or ''
            
            ResponseAnswer.objects.update_or_create(
                response=response,
                question_id=question_id,
                defaults={
                    'value': value,
                    'values': values,
                    'display_label': display_label
                }
            )
        
        return response
    
    def _get_client_ip(self, request):
        """Extract client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '127.0.0.1')


class NotificationLogSerializer(serializers.ModelSerializer):
    """
    Serializer for notification log entries.
    
    Provides read-only access to notification delivery history
    for debugging and monitoring purposes.
    """
    
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_successful = serializers.BooleanField(read_only=True)
    recipient_count = serializers.IntegerField(read_only=True)
    form_title = serializers.CharField(source='form.title', read_only=True)
    response_id = serializers.IntegerField(source='response.id', read_only=True)
    
    class Meta:
        model = NotificationLog
        fields = [
            'id',
            'form',
            'form_title',
            'response',
            'response_id',
            'notification_name',
            'notification_event',
            'status',
            'status_display',
            'is_successful',
            'recipients',
            'recipient_count',
            'subject',
            'from_email',
            'reply_to',
            'error_message',
            'skip_reason',
            'sent_at',
            'retry_count',
            'metadata',
            'created_at',
        ]
        read_only_fields = fields


class NotificationLogListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for notification log listing.
    
    Excludes metadata and other large fields for performance.
    """
    
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    recipient_count = serializers.IntegerField(read_only=True)
    response_id = serializers.IntegerField(source='response.id', read_only=True)
    
    class Meta:
        model = NotificationLog
        fields = [
            'id',
            'response_id',
            'notification_name',
            'notification_event',
            'status',
            'status_display',
            'recipients',
            'recipient_count',
            'subject',
            'error_message',
            'skip_reason',
            'sent_at',
            'created_at',
        ]
        read_only_fields = fields

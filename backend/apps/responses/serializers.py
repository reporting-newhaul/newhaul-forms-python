# =============================================================================
# Form Builder - Response Serializers
# Created: 2025-12-07
# Updated: 2025-12-15
# Changes: 
# - Removed URL validation as QuestionType.URL doesn't exist in model
# - Added matrix validation: required matrix questions validate all rows are answered (2025-12-15)
# Description: Serializers for form responses, answers, and file uploads
# =============================================================================
"""
Serializers for response collection.

Provides serializers for:
- Response submission
- Answer validation
- File upload handling
- Response retrieval
"""

from rest_framework import serializers
from django.utils import timezone

from apps.users.serializers import UserMinimalSerializer
from apps.forms.models import Form, Question, QuestionType
from .models import FormResponse, ResponseAnswer, FileUpload, ResponseStatus


class ResponseAnswerSerializer(serializers.ModelSerializer):
    """Serializer for response answers."""
    
    question_id = serializers.IntegerField(write_only=True)
    question_label = serializers.CharField(source='question.label', read_only=True)
    question_type = serializers.CharField(source='question.type', read_only=True)
    display_value = serializers.CharField(read_only=True)
    
    class Meta:
        model = ResponseAnswer
        fields = [
            'id', 'question_id', 'question_label', 'question_type',
            'value', 'values', 'display_value', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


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
    """Serializer for listing responses."""
    
    respondent = UserMinimalSerializer(read_only=True)
    form_title = serializers.CharField(source='form.title', read_only=True)
    completion_time = serializers.FloatField(read_only=True)
    answer_count = serializers.SerializerMethodField()
    
    class Meta:
        model = FormResponse
        fields = [
            'id', 'form', 'form_title', 'respondent', 'status',
            'submitted_at', 'created_at', 'completion_time', 'answer_count'
        ]
    
    def get_answer_count(self, obj):
        return obj.answers.count()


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
        """Validate all answers."""
        form = self.context.get('form')
        
        if not form:
            raise serializers.ValidationError("Form not found")
        
        # Get all questions for the form
        questions = {q.id: q for q in Question.objects.filter(section__form=form)}
        
        # Validate each answer
        errors = []
        for answer in answers:
            question_id = answer.get('question_id')
            
            if question_id not in questions:
                errors.append(f"Question {question_id} not found in this form")
                continue
            
            question = questions[question_id]
            error = self._validate_answer(question, answer)
            if error:
                errors.append(error)
        
        # Check required questions
        answer_question_ids = {a['question_id'] for a in answers}
        for q_id, question in questions.items():
            if question.required and q_id not in answer_question_ids:
                # Check if it's an input type question
                if question.is_input_type:
                    errors.append(f"'{question.label}' is required")
        
        if errors:
            raise serializers.ValidationError(errors)
        
        return answers
    
    def _validate_answer(self, question, answer):
        """
        Validate a single answer against question rules.
        
        @param question: Question model instance.
        @param answer: Answer data dict.
        @return: Error message or None.
        """
        value = answer.get('value', '')
        values = answer.get('values', [])
        
        # Check required
        if question.required:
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
        for answer_data in answers_data:
            ResponseAnswer.objects.create(
                response=response,
                question_id=answer_data['question_id'],
                value=answer_data.get('value', ''),
                values=answer_data.get('values', [])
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
        for answer_data in answers_data:
            ResponseAnswer.objects.update_or_create(
                response=response,
                question_id=answer_data['question_id'],
                defaults={
                    'value': answer_data.get('value', ''),
                    'values': answer_data.get('values', [])
                }
            )
        
        return response
    
    def _get_client_ip(self, request):
        """Extract client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '127.0.0.1')

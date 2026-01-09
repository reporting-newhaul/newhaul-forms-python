# =============================================================================
# Form Builder - Form Serializers
# Updated: 2025-12-29
# Changes: 
# - Added confirmation_config field to serializers for submission confirmations (2025-12-29)
# - Added notification_config field to FormDetailSerializer and FormUpdateSerializer (2025-12-29)
# - Added logic_rules field to FormDetailSerializer for client-side logic evaluation
# - Fixed FormShareCreateSerializer to accept 'user' field instead of 'user_id'
# - Added user_permission field to FormListSerializer and FormDetailSerializer
# - Made QuestionOption label field optional (allow blank) for image_choice questions (2025-12-15)
# - Made QuestionOption image_url field optional (allow null/blank) for non-image_choice questions (2025-12-15)
# - Added 'admin' permission level for staff/superuser accounts (full access to all forms)
# - Added 'status' field to FormUpdateSerializer to allow status changes via PATCH
# - Made label field optional/blank for content block types (section_header, content_image, etc.) (2025-12-15)
# =============================================================================
"""
Serializers for form-related models.

Provides serializers for:
- Form CRUD operations
- Section management
- Question management
- Question options
- Form sharing
- Form versioning
- Logic rules (for public form)
"""

from rest_framework import serializers

from apps.users.serializers import UserMinimalSerializer
from apps.logic.serializers import LogicRulePublicSerializer
from .models import (
    Form, FormSection, Question, QuestionOption,
    FormShare, FormVersion, FormMode, FormStatus,
    FormAccessType, QuestionType
)


# =============================================================================
# Question Option Serializers
# =============================================================================

class QuestionOptionSerializer(serializers.ModelSerializer):
    """Serializer for question options."""
    
    class Meta:
        model = QuestionOption
        fields = ['id', 'label', 'value', 'image_url', 'order_index']
        read_only_fields = ['id']


class QuestionOptionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating question options."""
    
    label = serializers.CharField(required=False, allow_blank=True, default='')
    image_url = serializers.CharField(required=False, allow_blank=True, allow_null=True, default='')
    
    class Meta:
        model = QuestionOption
        fields = ['id', 'label', 'value', 'image_url', 'order_index']
        read_only_fields = ['id']


# =============================================================================
# Question Serializers
# =============================================================================

class QuestionSerializer(serializers.ModelSerializer):
    """Serializer for questions with nested options."""
    
    options = QuestionOptionSerializer(many=True, read_only=True)
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    is_input_type = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Question
        fields = [
            'id', 'section', 'type', 'type_display', 'label', 'description',
            'required', 'config', 'datasource_id', 'is_visible',
            'order_index', 'is_input_type', 'options',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class QuestionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating questions."""
    
    options = QuestionOptionCreateSerializer(many=True, required=False)
    label = serializers.CharField(required=False, allow_blank=True)
    
    class Meta:
        model = Question
        fields = [
            'type', 'label', 'description', 'required', 'config',
            'datasource_id', 'is_visible', 'order_index', 'options'
        ]
    
    def validate_type(self, value):
        """Validate question type is supported."""
        valid_types = [choice[0] for choice in QuestionType.choices]
        if value not in valid_types:
            raise serializers.ValidationError(f"Invalid question type. Must be one of: {valid_types}")
        return value
    
    def validate(self, data):
        """Validate question data, allowing blank labels for content blocks."""
        # Content block types don't need labels
        content_block_types = [
            QuestionType.SECTION_HEADER,
            QuestionType.CONTENT_IMAGE,
            QuestionType.CONTENT_VIDEO,
            QuestionType.CONTENT_HTML
        ]
        
        question_type = data.get('type') or (self.instance.type if self.instance else None)
        
        # For content blocks, label can be blank
        if question_type in content_block_types:
            if not data.get('label'):
                data['label'] = ''  # Set to empty string if blank
        
        return data
    
    def create(self, validated_data):
        """Create question with nested options."""
        options_data = validated_data.pop('options', [])
        question = Question.objects.create(**validated_data)
        
        for idx, option_data in enumerate(options_data):
            option_data.setdefault('order_index', idx)
            QuestionOption.objects.create(question=question, **option_data)
        
        return question
    
    def update(self, instance, validated_data):
        """Update question and replace options."""
        options_data = validated_data.pop('options', None)
        
        # Update question fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Replace options if provided
        if options_data is not None:
            instance.options.all().delete()
            for idx, option_data in enumerate(options_data):
                option_data.setdefault('order_index', idx)
                QuestionOption.objects.create(question=instance, **option_data)
        
        return instance


class QuestionReorderSerializer(serializers.Serializer):
    """Serializer for reordering questions."""
    
    question_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text='Ordered list of question IDs'
    )


# =============================================================================
# Section Serializers
# =============================================================================

class FormSectionSerializer(serializers.ModelSerializer):
    """Serializer for form sections with nested questions."""
    
    questions = QuestionSerializer(many=True, read_only=True)
    question_count = serializers.IntegerField(source='questions.count', read_only=True)
    
    class Meta:
        model = FormSection
        fields = [
            'id', 'form', 'title', 'description', 'mode', 'is_visible',
            'order_index', 'question_count', 'questions',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'form', 'created_at', 'updated_at']


class FormSectionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating sections."""
    
    class Meta:
        model = FormSection
        fields = ['title', 'description', 'mode', 'is_visible', 'order_index']


class SectionReorderSerializer(serializers.Serializer):
    """Serializer for reordering sections."""
    
    section_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text='Ordered list of section IDs'
    )


# =============================================================================
# Form Serializers
# =============================================================================

class FormListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for form lists."""
    
    owner = UserMinimalSerializer(read_only=True)
    section_count = serializers.IntegerField(source='sections.count', read_only=True)
    response_count = serializers.IntegerField(read_only=True)
    mode_display = serializers.CharField(source='get_mode_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_accepting_responses = serializers.BooleanField(read_only=True)
    user_permission = serializers.SerializerMethodField()
    
    class Meta:
        model = Form
        fields = [
            'id', 'title', 'slug', 'description', 'owner',
            'mode', 'mode_display', 'status', 'status_display',
            'access_type', 'section_count', 'response_count', 'is_accepting_responses',
            'user_permission', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'slug', 'owner', 'created_at', 'updated_at']
    
    def get_user_permission(self, obj):
        """Get current user's permission level for this form."""
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        
        # Admins have full access to all forms
        if request.user.is_staff or request.user.is_superuser:
            return 'admin'
        
        # Check if user is owner
        if obj.owner_id == request.user.id:
            return 'owner'
        
        # Check if user has shared access
        share = obj.shares.filter(user=request.user).first()
        if share:
            return share.permission  # 'view' or 'edit'
        
        return None


class FormDetailSerializer(serializers.ModelSerializer):
    """Full serializer for form details with nested sections and questions."""
    
    owner = UserMinimalSerializer(read_only=True)
    sections = FormSectionSerializer(many=True, read_only=True)
    logic_rules = serializers.SerializerMethodField()
    mode_display = serializers.CharField(source='get_mode_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    access_type_display = serializers.CharField(source='get_access_type_display', read_only=True)
    is_accepting_responses = serializers.BooleanField(read_only=True)
    user_permission = serializers.SerializerMethodField()
    
    class Meta:
        model = Form
        fields = [
            'id', 'title', 'slug', 'description', 'owner',
            'mode', 'mode_display', 'status', 'status_display',
            'access_type', 'access_type_display',
            'start_date', 'end_date', 'submission_limit',
            'theme_config', 'welcome_screen', 'thank_you_screen',
            'track_question_timing', 'notification_config', 'confirmation_config', 'settings',
            'is_accepting_responses', 'user_permission', 'sections',
            'logic_rules',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'slug', 'owner', 'created_at', 'updated_at']
    
    def get_logic_rules(self, obj):
        """
        Get active logic rules for client-side evaluation.
        
        Only returns active rules with complete configuration to avoid
        exposing incomplete/draft rules to respondents.
        """
        # Only include active rules
        active_rules = obj.logic_rules.filter(is_active=True).order_by('priority')
        return LogicRulePublicSerializer(active_rules, many=True).data
    
    def get_user_permission(self, obj):
        """Get current user's permission level for this form."""
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        
        # Admins have full access to all forms
        if request.user.is_staff or request.user.is_superuser:
            return 'admin'
        
        # Check if user is owner
        if obj.owner_id == request.user.id:
            return 'owner'
        
        # Check if user has shared access
        share = obj.shares.filter(user=request.user).first()
        if share:
            return share.permission  # 'view' or 'edit'
        
        return None


class FormCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating forms."""
    
    class Meta:
        model = Form
        fields = [
            'title', 'description', 'mode', 'access_type',
            'start_date', 'end_date', 'submission_limit',
            'theme_config', 'welcome_screen', 'thank_you_screen',
            'track_question_timing', 'notification_config', 'confirmation_config', 'settings'
        ]
    
    def validate_mode(self, value):
        """Validate form mode."""
        valid_modes = [choice[0] for choice in FormMode.choices]
        if value not in valid_modes:
            raise serializers.ValidationError(f"Invalid mode. Must be one of: {valid_modes}")
        return value
    
    def create(self, validated_data):
        """Create form with owner from request."""
        validated_data['owner'] = self.context['request'].user
        form = Form.objects.create(**validated_data)
        # Note: Default section is created by the frontend
        return form


class FormUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating forms."""
    
    class Meta:
        model = Form
        fields = [
            'title', 'description', 'slug', 'mode', 'status', 'access_type',
            'start_date', 'end_date', 'submission_limit',
            'theme_config', 'welcome_screen', 'thank_you_screen',
            'track_question_timing', 'notification_config', 'confirmation_config', 'settings'
        ]
    
    def validate_slug(self, value):
        """
        Validate slug format and uniqueness.
        
        @param value: The slug value to validate.
        @return: Validated slug.
        """
        import re
        from django.utils.text import slugify
        
        if not value:
            raise serializers.ValidationError("Slug cannot be empty")
        
        # Normalize to slug format
        normalized_slug = slugify(value)
        if not normalized_slug:
            raise serializers.ValidationError("Slug must contain valid characters")
        
        # Check length
        if len(normalized_slug) > 100:
            raise serializers.ValidationError("Slug must be 100 characters or less")
        
        # Check format (alphanumeric and hyphens only)
        if not re.match(r'^[a-z0-9-]+$', normalized_slug):
            raise serializers.ValidationError("Slug can only contain lowercase letters, numbers, and hyphens")
        
        # Check uniqueness (excluding current instance)
        instance = self.instance
        if Form.objects.filter(slug=normalized_slug).exclude(pk=instance.pk if instance else None).exists():
            raise serializers.ValidationError("This slug is already in use. Please choose a different one.")
        
        return normalized_slug


class FormPublishSerializer(serializers.Serializer):
    """Serializer for publishing a form."""
    
    start_date = serializers.DateTimeField(required=False, allow_null=True)
    end_date = serializers.DateTimeField(required=False, allow_null=True)
    
    def validate(self, attrs):
        """Validate date range."""
        start = attrs.get('start_date')
        end = attrs.get('end_date')
        
        if start and end and start >= end:
            raise serializers.ValidationError({
                'end_date': 'End date must be after start date.'
            })
        
        return attrs


# =============================================================================
# Form Share Serializers
# =============================================================================

class FormShareSerializer(serializers.ModelSerializer):
    """Serializer for form shares."""
    
    user = UserMinimalSerializer(read_only=True)
    form_title = serializers.CharField(source='form.title', read_only=True)
    
    class Meta:
        model = FormShare
        fields = ['id', 'form', 'form_title', 'user', 'permission', 'created_at']
        read_only_fields = ['id', 'form', 'created_at']


class FormShareCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating form shares."""
    
    user = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = FormShare
        fields = ['user', 'permission']
    
    def validate_user(self, value):
        """Validate user exists and is not the form owner."""
        from apps.users.models import User
        
        try:
            user = User.objects.get(id=value)
        except User.DoesNotExist:
            raise serializers.ValidationError('User not found.')
        
        form = self.context.get('form')
        if form and form.owner_id == value:
            raise serializers.ValidationError('Cannot share form with owner.')
        
        return value
    
    def create(self, validated_data):
        """Create form share."""
        user_id = validated_data.pop('user')
        form = self.context['form']
        
        share, created = FormShare.objects.update_or_create(
            form=form,
            user_id=user_id,
            defaults={'permission': validated_data.get('permission', 'view')}
        )
        
        return share


# =============================================================================
# Form Version Serializers
# =============================================================================

class FormVersionSerializer(serializers.ModelSerializer):
    """Serializer for form versions."""
    
    created_by = UserMinimalSerializer(read_only=True)
    
    class Meta:
        model = FormVersion
        fields = [
            'id', 'form', 'version_number', 'snapshot',
            'created_by', 'description', 'created_at'
        ]
        read_only_fields = ['id', 'form', 'version_number', 'created_at']


class FormVersionCreateSerializer(serializers.Serializer):
    """Serializer for creating form versions (snapshots)."""
    
    description = serializers.CharField(max_length=255, required=False, default='')

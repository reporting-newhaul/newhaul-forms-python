# =============================================================================
# Form Builder - Settings Serializers
# Created: 2025-12-08
# Updated: 2026-02-10
# Changes:
# - Added EmailTemplate serializers for email template management (2026-02-10)
# - Added Theme serializers for UI theming system (2026-01-11)
# - Added default_from_name and default_from_email fields (2025-12-29)
# - Added DefaultBackgroundImage serializers (2026-01-08)
# Description: Serializers for system settings, themes, and email templates
# =============================================================================
"""Serializers for system settings."""

from rest_framework import serializers
from .models import SystemSettings, DefaultBackgroundImage, Theme, EmailTemplate


class SystemSettingsSerializer(serializers.ModelSerializer):
    """
    Serializer for system settings.
    
    Provides read and write operations for system configuration.
    """
    
    class Meta:
        model = SystemSettings
        fields = [
            'id',
            'allow_public_registration',
            'require_email_verification',
            'site_name',
            'site_description',
            'max_file_upload_size',
            'allowed_file_types',
            'session_timeout',
            'default_from_name',
            'default_from_email',
            'updated_at',
        ]
        read_only_fields = ['id', 'updated_at']


class PublicSettingsSerializer(serializers.ModelSerializer):
    """
    Serializer for public-facing settings.
    
    Only exposes settings that are safe to show to unauthenticated users.
    """
    
    class Meta:
        model = SystemSettings
        fields = [
            'site_name',
            'site_description',
            'allow_public_registration',
        ]
        read_only_fields = fields


class DefaultBackgroundImageSerializer(serializers.ModelSerializer):
    """
    Serializer for default background images.
    
    Provides full details including URLs and metadata.
    """
    
    preview_url = serializers.ReadOnlyField()
    uploaded_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = DefaultBackgroundImage
        fields = [
            'id',
            'name',
            'image',
            'preview_url',
            'uploaded_by',
            'uploaded_by_name',
            'is_active',
            'sort_order',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'preview_url', 'created_at', 'updated_at']
    
    def get_uploaded_by_name(self, obj):
        """
        Get the name of the user who uploaded this image.
        
        @param obj: DefaultBackgroundImage instance.
        @return: Username or 'System' if no user.
        """
        if obj.uploaded_by:
            return obj.uploaded_by.get_full_name() or obj.uploaded_by.username
        return 'System'


class DefaultBackgroundImageCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating default background images.
    
    Handles image upload and validation.
    """
    
    class Meta:
        model = DefaultBackgroundImage
        fields = [
            'name',
            'image',
            'is_active',
            'sort_order',
        ]
    
    def validate_image(self, value):
        """
        Validate the uploaded image.
        
        @param value: The uploaded file.
        @return: The validated file.
        """
        if value.size > 10 * 1024 * 1024:  # 10MB
            raise serializers.ValidationError('Image size must be less than 10MB')
        
        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp']
        if value.content_type not in allowed_types:
            raise serializers.ValidationError('Only JPEG, PNG, GIF, and WebP images are allowed')
        
        return value


class DefaultBackgroundImageListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for listing background images.
    
    Used in dropdowns and galleries. Only active images.
    """
    
    preview_url = serializers.ReadOnlyField()
    
    class Meta:
        model = DefaultBackgroundImage
        fields = [
            'id',
            'name',
            'preview_url',
            'sort_order',
        ]
        read_only_fields = fields


class ThemeSerializer(serializers.ModelSerializer):
    """
    Serializer for UI themes.
    
    Provides full theme configuration including colors and custom CSS.
    """
    
    class Meta:
        model = Theme
        fields = [
            'id',
            'name',
            'slug',
            'description',
            'colors',
            'is_active',
            'is_default',
            'is_system',
            'font_family',
            'custom_css',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_colors(self, value):
        """
        Validate that colors is a dictionary with proper hex values.
        
        @param value: The colors dictionary.
        @return: The validated colors dictionary.
        """
        if not isinstance(value, dict):
            raise serializers.ValidationError('Colors must be a dictionary')
        
        # Validate hex color format for each value
        import re
        hex_pattern = re.compile(r'^(#[0-9A-Fa-f]{3,8}|rgba?\([^)]+\)|linear-gradient\([^)]+\))$')
        
        for key, color_value in value.items():
            if not hex_pattern.match(color_value):
                raise serializers.ValidationError(
                    f'Invalid color format for "{key}": {color_value}. '
                    'Must be hex (#000000), rgb/rgba, or linear-gradient'
                )
        
        return value


class ThemeListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for listing themes.
    
    Used in theme selection dropdowns. Only active themes.
    """
    
    class Meta:
        model = Theme
        fields = [
            'id',
            'name',
            'slug',
            'description',
            'is_default',
        ]
        read_only_fields = fields


class EmailTemplateSerializer(serializers.ModelSerializer):
    """
    Full serializer for email templates.
    
    Provides complete CRUD operations including form assignments.
    """
    
    created_by_name = serializers.SerializerMethodField()
    form_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list
    )
    form_names = serializers.SerializerMethodField()
    
    class Meta:
        model = EmailTemplate
        fields = [
            'id',
            'name',
            'subject_prefix',
            'html_content',
            'is_active',
            'is_default',
            'form_ids',
            'form_names',
            'created_by',
            'created_by_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_by_name', 'form_names', 'created_at', 'updated_at']
    
    def get_created_by_name(self, obj):
        """
        Get the display name of the user who created this template.
        
        @param obj: EmailTemplate instance.
        @return: Username string or 'System'.
        """
        if obj.created_by:
            return obj.created_by.get_full_name() or obj.created_by.username
        return 'System'
    
    def get_form_names(self, obj):
        """
        Get a list of form names assigned to this template.
        
        @param obj: EmailTemplate instance.
        @return: List of dicts with id and title.
        """
        return [{'id': f.id, 'title': f.title} for f in obj.forms.all()]
    
    def get_form_ids(self, obj):
        """
        Get list of form IDs assigned to this template.
        
        @param obj: EmailTemplate instance.
        @return: List of integer form IDs.
        """
        return list(obj.forms.values_list('id', flat=True))
    
    def to_representation(self, instance):
        """
        Override to include form_ids from the M2M relationship.
        
        @param instance: EmailTemplate instance.
        @return: Dict representation with form_ids.
        """
        data = super().to_representation(instance)
        data['form_ids'] = list(instance.forms.values_list('id', flat=True))
        return data
    
    def validate_html_content(self, value):
        """
        Validate the HTML template content.
        
        Templates may optionally include {email_content} as a merge tag where
        the notification body will be inserted. If omitted, the template is
        treated as a fully static email (notification body is not injected).
        
        @param value: The HTML template content.
        @return: The validated content.
        """
        if not value or not value.strip():
            raise serializers.ValidationError('HTML content cannot be empty.')
        return value
    
    def create(self, validated_data):
        """
        Create an EmailTemplate and set form assignments.
        
        @param validated_data: Validated serializer data.
        @return: Created EmailTemplate instance.
        """
        form_ids = validated_data.pop('form_ids', [])
        instance = super().create(validated_data)
        if form_ids:
            from apps.forms.models import Form
            instance.forms.set(Form.objects.filter(id__in=form_ids))
        return instance
    
    def update(self, instance, validated_data):
        """
        Update an EmailTemplate and set form assignments.
        
        @param instance: Existing EmailTemplate instance.
        @param validated_data: Validated serializer data.
        @return: Updated EmailTemplate instance.
        """
        form_ids = validated_data.pop('form_ids', None)
        instance = super().update(instance, validated_data)
        if form_ids is not None:
            from apps.forms.models import Form
            instance.forms.set(Form.objects.filter(id__in=form_ids))
        return instance


class EmailTemplateListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for listing email templates.
    
    Used in dropdowns and list views.
    """
    
    form_count = serializers.SerializerMethodField()
    
    class Meta:
        model = EmailTemplate
        fields = [
            'id',
            'name',
            'is_active',
            'is_default',
            'form_count',
            'created_at',
        ]
        read_only_fields = fields
    
    def get_form_count(self, obj):
        """
        Get the number of forms assigned to this template.
        
        @param obj: EmailTemplate instance.
        @return: Integer count of assigned forms.
        """
        return obj.forms.count()

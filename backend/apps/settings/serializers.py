# =============================================================================
# Form Builder - Settings Serializers
# Created: 2025-12-08
# Description: Serializers for system settings
# =============================================================================
"""Serializers for system settings."""

from rest_framework import serializers
from .models import SystemSettings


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

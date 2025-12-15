# =============================================================================
# Form Builder - Settings Views
# Created: 2025-12-08
# Description: API views for system settings
# =============================================================================
"""
Settings API views.

Provides endpoints for:
- Retrieving system settings (public and admin)
- Updating system settings (admin only)
"""

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiResponse

from apps.core.permissions import IsAdmin
from apps.core.mixins import SuccessResponseMixin
from .models import SystemSettings
from .serializers import SystemSettingsSerializer, PublicSettingsSerializer


class PublicSettingsView(SuccessResponseMixin, APIView):
    """
    Get public system settings.
    
    Returns settings that are safe to expose to unauthenticated users.
    
    Endpoint: GET /api/settings/public/
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    @extend_schema(
        responses={
            200: OpenApiResponse(
                response=PublicSettingsSerializer,
                description='Public settings'
            ),
        },
        description='Get public system settings'
    )
    def get(self, request):
        """
        Get public system settings.
        
        @param request: The incoming request.
        @return: Response with public settings.
        """
        settings = SystemSettings.get_settings()
        serializer = PublicSettingsSerializer(settings)
        return self.success_response(data=serializer.data)


class SystemSettingsView(SuccessResponseMixin, APIView):
    """
    Get and update system settings.
    
    Admin-only endpoint for managing application settings.
    
    Endpoints:
        GET /api/settings/     - Get all settings
        PUT /api/settings/     - Update settings
        PATCH /api/settings/   - Partially update settings
    """
    
    permission_classes = [IsAuthenticated, IsAdmin]
    
    @extend_schema(
        responses={
            200: OpenApiResponse(
                response=SystemSettingsSerializer,
                description='System settings'
            ),
        },
        description='Get system settings (admin only)'
    )
    def get(self, request):
        """
        Get system settings.
        
        @param request: The incoming request.
        @return: Response with settings.
        """
        settings = SystemSettings.get_settings()
        serializer = SystemSettingsSerializer(settings)
        return self.success_response(data=serializer.data)
    
    @extend_schema(
        request=SystemSettingsSerializer,
        responses={
            200: OpenApiResponse(
                response=SystemSettingsSerializer,
                description='Settings updated'
            ),
        },
        description='Update system settings (admin only)'
    )
    def put(self, request):
        """
        Update system settings.
        
        @param request: The incoming request.
        @return: Response with updated settings.
        """
        settings = SystemSettings.get_settings()
        serializer = SystemSettingsSerializer(settings, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=serializer.data,
            message='Settings updated successfully.'
        )
    
    @extend_schema(
        request=SystemSettingsSerializer,
        responses={
            200: OpenApiResponse(
                response=SystemSettingsSerializer,
                description='Settings updated'
            ),
        },
        description='Partially update system settings (admin only)'
    )
    def patch(self, request):
        """
        Partially update system settings.
        
        @param request: The incoming request.
        @return: Response with updated settings.
        """
        settings = SystemSettings.get_settings()
        serializer = SystemSettingsSerializer(settings, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=serializer.data,
            message='Settings updated successfully.'
        )

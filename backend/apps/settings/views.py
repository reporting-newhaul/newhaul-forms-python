# =============================================================================
# Form Builder - Settings Views
# Created: 2025-12-08
# Updated: 2026-01-08
# Changes:
# - Added DefaultBackgroundImage API views (2026-01-08)
# Description: API views for system settings and default background images
# =============================================================================
"""
Settings API views.

Provides endpoints for:
- Retrieving system settings (public and admin)
- Updating system settings (admin only)
- Managing default background images (admin only)
"""

from rest_framework import status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from drf_spectacular.utils import extend_schema, OpenApiResponse

from apps.core.permissions import IsAdmin
from apps.core.mixins import SuccessResponseMixin
from .models import SystemSettings, DefaultBackgroundImage
from .serializers import (
    SystemSettingsSerializer, 
    PublicSettingsSerializer,
    DefaultBackgroundImageSerializer,
    DefaultBackgroundImageCreateSerializer,
    DefaultBackgroundImageListSerializer
)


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


class DefaultBackgroundImageViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for managing default background images.
    
    Admin-only endpoints for CRUD operations on default background images.
    
    Endpoints:
        GET    /api/settings/background-images/        - List all images
        POST   /api/settings/background-images/        - Upload new image
        GET    /api/settings/background-images/{id}/   - Get image details
        PUT    /api/settings/background-images/{id}/   - Update image
        PATCH  /api/settings/background-images/{id}/   - Partial update
        DELETE /api/settings/background-images/{id}/   - Delete image
        GET    /api/settings/background-images/active/ - List active images only
    """
    
    permission_classes = [IsAuthenticated, IsAdmin]
    parser_classes = [MultiPartParser, FormParser]
    
    def get_queryset(self):
        """
        Get queryset for background images.
        
        @return: QuerySet of DefaultBackgroundImage.
        """
        return DefaultBackgroundImage.objects.all()
    
    def get_serializer_class(self):
        """
        Get appropriate serializer based on action.
        
        @return: Serializer class.
        """
        if self.action == 'create':
            return DefaultBackgroundImageCreateSerializer
        elif self.action == 'list':
            return DefaultBackgroundImageSerializer
        return DefaultBackgroundImageSerializer
    
    def list(self, request, *args, **kwargs):
        """
        List all background images.
        
        @param request: The incoming request.
        @return: Response with list of images.
        """
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def create(self, request, *args, **kwargs):
        """
        Upload a new background image.
        
        @param request: The incoming request.
        @return: Response with created image data.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Set the uploaded_by field to current user
        image = serializer.save(uploaded_by=request.user)
        
        # Return full details
        response_serializer = DefaultBackgroundImageSerializer(image)
        return self.created_response(
            data=response_serializer.data,
            message='Background image uploaded successfully.'
        )
    
    def retrieve(self, request, *args, **kwargs):
        """
        Get details of a specific background image.
        
        @param request: The incoming request.
        @return: Response with image details.
        """
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return self.success_response(data=serializer.data)
    
    def update(self, request, *args, **kwargs):
        """
        Update a background image.
        
        @param request: The incoming request.
        @return: Response with updated image data.
        """
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=serializer.data,
            message='Background image updated successfully.'
        )
    
    def destroy(self, request, *args, **kwargs):
        """
        Delete a background image.
        
        @param request: The incoming request.
        @return: No content response.
        """
        instance = self.get_object()
        instance.delete()
        return self.no_content_response()


class ActiveBackgroundImagesView(SuccessResponseMixin, APIView):
    """
    Get only active default background images.
    
    Available to all authenticated users (designers can view).
    Used in the form builder theme editor.
    
    Endpoint: GET /api/settings/background-images/active/
    """
    
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        responses={
            200: OpenApiResponse(
                response=DefaultBackgroundImageListSerializer(many=True),
                description='List of active background images'
            ),
        },
        description='Get active default background images for use in forms'
    )
    def get(self, request):
        """
        Get active background images.
        
        @param request: The incoming request.
        @return: Response with active images.
        """
        images = DefaultBackgroundImage.objects.filter(is_active=True)
        serializer = DefaultBackgroundImageListSerializer(images, many=True)
        return self.success_response(data=serializer.data)

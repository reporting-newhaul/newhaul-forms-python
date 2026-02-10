# =============================================================================
# Form Builder - Settings Views
# Created: 2025-12-08
# Updated: 2026-02-10
# Changes:
# - Added EmailTemplate API views for email template management (2026-02-10)
# - Added Theme API views (2026-01-11)
# - Added DefaultBackgroundImage API views (2026-01-08)
# Description: API views for system settings, themes, email templates, and background images
# =============================================================================
"""
Settings API views.

Provides endpoints for:
- Retrieving system settings (public and admin)
- Updating system settings (admin only)
- Managing UI themes (all users can list/view, admin can CRUD)
- Managing default background images (admin only)
- Managing email templates (admin CRUD, authenticated list for form-specific)
"""

from rest_framework import status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.decorators import action
from django.db.models import Q
from drf_spectacular.utils import extend_schema, OpenApiResponse

from apps.core.permissions import IsAdmin
from apps.core.mixins import SuccessResponseMixin
from .models import SystemSettings, DefaultBackgroundImage, Theme, EmailTemplate
from .serializers import (
    SystemSettingsSerializer, 
    PublicSettingsSerializer,
    DefaultBackgroundImageSerializer,
    DefaultBackgroundImageCreateSerializer,
    DefaultBackgroundImageListSerializer,
    ThemeSerializer,
    ThemeListSerializer,
    EmailTemplateSerializer,
    EmailTemplateListSerializer,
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


class ThemeViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for managing UI themes.
    
    All authenticated users can list and retrieve themes.
    Only admins can create, update, or delete themes.
    
    Endpoints:
        GET    /api/settings/themes/           - List all active themes
        POST   /api/settings/themes/           - Create new theme (admin only)
        GET    /api/settings/themes/{id}/      - Get theme details
        GET    /api/settings/themes/{slug}/    - Get theme by slug
        PUT    /api/settings/themes/{id}/      - Update theme (admin only)
        PATCH  /api/settings/themes/{id}/      - Partial update (admin only)
        DELETE /api/settings/themes/{id}/      - Delete theme (admin only, non-system)
        GET    /api/settings/themes/default/   - Get default theme
    """
    
    queryset = Theme.objects.filter(is_active=True)
    serializer_class = ThemeSerializer
    lookup_field = 'id'
    
    def get_permissions(self):
        """
        Get permissions based on action.
        
        List and retrieve are open to authenticated users.
        Create, update, delete require admin.
        
        @return: List of permission classes.
        """
        if self.action in ['list', 'retrieve', 'get_by_slug', 'get_default']:
            return [IsAuthenticated()]
        return [IsAuthenticated(), IsAdmin()]
    
    def get_serializer_class(self):
        """
        Get appropriate serializer based on action.
        
        @return: Serializer class.
        """
        if self.action == 'list':
            return ThemeListSerializer
        return ThemeSerializer
    
    @extend_schema(
        responses={
            200: OpenApiResponse(
                response=ThemeListSerializer(many=True),
                description='List of active themes'
            ),
        },
        description='List all active themes available for selection'
    )
    def list(self, request, *args, **kwargs):
        """
        List all active themes.
        
        @param request: The incoming request.
        @return: Response with list of themes.
        """
        queryset = self.get_queryset().order_by('-is_default', 'name')
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    @extend_schema(
        responses={
            200: OpenApiResponse(
                response=ThemeSerializer,
                description='Theme details'
            ),
            404: OpenApiResponse(description='Theme not found'),
        },
        description='Get detailed theme configuration by ID'
    )
    def retrieve(self, request, *args, **kwargs):
        """
        Get theme details.
        
        @param request: The incoming request.
        @return: Response with theme details.
        """
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return self.success_response(data=serializer.data)
    
    @extend_schema(
        request=ThemeSerializer,
        responses={
            201: OpenApiResponse(
                response=ThemeSerializer,
                description='Theme created'
            ),
        },
        description='Create a new theme (admin only)'
    )
    def create(self, request, *args, **kwargs):
        """
        Create a new theme.
        
        @param request: The incoming request.
        @return: Response with created theme data.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.created_response(
            data=serializer.data,
            message='Theme created successfully.'
        )
    
    @extend_schema(
        request=ThemeSerializer,
        responses={
            200: OpenApiResponse(
                response=ThemeSerializer,
                description='Theme updated'
            ),
        },
        description='Update a theme (admin only)'
    )
    def update(self, request, *args, **kwargs):
        """
        Update a theme.
        
        @param request: The incoming request.
        @return: Response with updated theme data.
        """
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=serializer.data,
            message='Theme updated successfully.'
        )
    
    @extend_schema(
        responses={
            204: OpenApiResponse(description='Theme deleted'),
            400: OpenApiResponse(description='Cannot delete system theme'),
        },
        description='Delete a theme (admin only, cannot delete system themes)'
    )
    def destroy(self, request, *args, **kwargs):
        """
        Delete a theme.
        
        System themes cannot be deleted.
        
        @param request: The incoming request.
        @return: No content response.
        """
        instance = self.get_object()
        
        if instance.is_system:
            return Response(
                {'error': {'message': 'System themes cannot be deleted'}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        instance.delete()
        return self.no_content_response()
    
    @extend_schema(
        responses={
            200: OpenApiResponse(
                response=ThemeSerializer,
                description='Default theme'
            ),
        },
        description='Get the default theme configuration'
    )
    @action(detail=False, methods=['get'], url_path='default')
    def get_default(self, request):
        """
        Get the default theme.
        
        @param request: The incoming request.
        @return: Response with default theme.
        """
        try:
            theme = Theme.objects.get(is_default=True, is_active=True)
        except Theme.DoesNotExist:
            # Fallback to first active theme if no default set
            theme = Theme.objects.filter(is_active=True).first()
            if not theme:
                return Response(
                    {'error': {'message': 'No themes available'}},
                    status=status.HTTP_404_NOT_FOUND
                )
        
        serializer = ThemeSerializer(theme)
        return self.success_response(data=serializer.data)
    
    @extend_schema(
        responses={
            200: OpenApiResponse(
                response=ThemeSerializer,
                description='Theme found by slug'
            ),
            404: OpenApiResponse(description='Theme not found'),
        },
        description='Get theme by slug identifier'
    )
    @action(detail=False, methods=['get'], url_path='slug/(?P<slug>[^/.]+)')
    def get_by_slug(self, request, slug=None):
        """
        Get theme by slug.
        
        @param request: The incoming request.
        @param slug: Theme slug.
        @return: Response with theme details.
        """
        try:
            theme = Theme.objects.get(slug=slug, is_active=True)
        except Theme.DoesNotExist:
            return Response(
                {'error': {'message': f'Theme with slug "{slug}" not found'}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = ThemeSerializer(theme)
        return self.success_response(data=serializer.data)


class EmailTemplateViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    ViewSet for managing email templates.
    
    Admin-only CRUD operations. Authenticated users can list templates
    available for a specific form via the for-form action.
    
    Endpoints:
        GET    /api/settings/email-templates/              - List all templates (admin)
        POST   /api/settings/email-templates/              - Create template (admin)
        GET    /api/settings/email-templates/{id}/         - Get template details (admin)
        PUT    /api/settings/email-templates/{id}/         - Update template (admin)
        PATCH  /api/settings/email-templates/{id}/         - Partial update (admin)
        DELETE /api/settings/email-templates/{id}/         - Delete template (admin)
        GET    /api/settings/email-templates/for-form/{form_id}/ - Templates for a form (authenticated)
    """
    
    serializer_class = EmailTemplateSerializer
    lookup_field = 'id'
    
    def get_permissions(self):
        """
        Get permissions based on action.
        
        for_form is available to all authenticated users.
        Everything else requires admin.
        
        @return: List of permission classes.
        """
        if self.action == 'for_form':
            return [IsAuthenticated()]
        return [IsAuthenticated(), IsAdmin()]
    
    def get_queryset(self):
        """
        Get queryset for email templates, excluding soft-deleted.
        
        @return: QuerySet of active EmailTemplate instances.
        """
        return EmailTemplate.objects.filter(is_deleted=False)
    
    def get_serializer_class(self):
        """
        Get appropriate serializer based on action.
        
        @return: Serializer class.
        """
        if self.action == 'list':
            return EmailTemplateListSerializer
        if self.action == 'for_form':
            return EmailTemplateListSerializer
        return EmailTemplateSerializer
    
    def list(self, request, *args, **kwargs):
        """
        List all email templates.
        
        @param request: The incoming request.
        @return: Response with list of templates.
        """
        queryset = self.get_queryset().order_by('-is_default', 'name')
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def retrieve(self, request, *args, **kwargs):
        """
        Get template details.
        
        @param request: The incoming request.
        @return: Response with template details.
        """
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return self.success_response(data=serializer.data)
    
    def create(self, request, *args, **kwargs):
        """
        Create a new email template.
        
        @param request: The incoming request.
        @return: Response with created template data.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(created_by=request.user)
        return self.created_response(
            data=serializer.data,
            message='Email template created successfully.'
        )
    
    def update(self, request, *args, **kwargs):
        """
        Update an email template.
        
        @param request: The incoming request.
        @return: Response with updated template data.
        """
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return self.success_response(
            data=serializer.data,
            message='Email template updated successfully.'
        )
    
    def destroy(self, request, *args, **kwargs):
        """
        Soft-delete an email template.
        
        @param request: The incoming request.
        @return: No content response.
        """
        instance = self.get_object()
        instance.soft_delete()
        return self.no_content_response()
    
    @extend_schema(
        responses={
            200: OpenApiResponse(
                response=EmailTemplateListSerializer(many=True),
                description='Email templates available for the specified form'
            ),
        },
        description='Get email templates available for a specific form'
    )
    @action(detail=False, methods=['get'], url_path='for-form/(?P<form_id>[^/.]+)')
    def for_form(self, request, form_id=None):
        """
        Get email templates available for a specific form.
        
        Returns templates that are either:
        - Explicitly assigned to this form, OR
        - Not assigned to any form (available globally)
        
        @param request: The incoming request.
        @param form_id: The form ID to filter templates for.
        @return: Response with list of available templates.
        """
        queryset = self.get_queryset().filter(
            is_active=True
        ).filter(
            Q(forms__id=form_id) | Q(forms__isnull=True)
        ).distinct().order_by('-is_default', 'name')
        
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)

# =============================================================================
# Form Builder - User Views
# Updated: 2025-12-24
# Changes: Added admin password reset endpoint, clear must_change_password on password change
# =============================================================================
"""
User management API views.

Provides endpoints for:
- User profile management (current user)
- Admin user management (CRUD for all users)
- Password change
"""

from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.core.permissions import IsAdmin
from apps.core.mixins import SuccessResponseMixin
from .models import User
from .serializers import (
    UserSerializer,
    UserCreateSerializer,
    UserUpdateSerializer,
    UserAdminSerializer,
    PasswordChangeSerializer,
    AdminPasswordResetSerializer,
)


class CurrentUserView(SuccessResponseMixin, generics.RetrieveUpdateAPIView):
    """
    API view for current user's profile.
    
    Endpoints:
        GET /api/users/me/       - Get current user's profile
        PATCH /api/users/me/     - Update current user's profile
        PUT /api/users/me/       - Update current user's profile
    """
    
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        """
        Return the current authenticated user.
        
        @return: Current User instance.
        """
        return self.request.user
    
    def get_serializer_class(self):
        """
        Return appropriate serializer based on request method.
        
        @return: Serializer class.
        """
        if self.request.method in ['PUT', 'PATCH']:
            return UserUpdateSerializer
        return UserSerializer
    
    def retrieve(self, request, *args, **kwargs):
        """
        Get current user's profile.
        
        @param request: The incoming request.
        @return: Response with user profile data.
        """
        serializer = self.get_serializer(self.get_object())
        return self.success_response(data=serializer.data)
    
    def update(self, request, *args, **kwargs):
        """
        Update current user's profile.
        
        @param request: The incoming request.
        @return: Response with updated profile data.
        """
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        # Return full user data after update
        return self.success_response(
            data=UserSerializer(instance).data,
            message='Profile updated successfully.'
        )


class PasswordChangeView(SuccessResponseMixin, generics.GenericAPIView):
    """
    API view for changing password.
    
    Endpoint:
        POST /api/users/me/password/   - Change current user's password
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = PasswordChangeSerializer
    
    def post(self, request):
        """
        Change current user's password.
        
        @param request: The incoming request.
        @return: Response indicating success or validation errors.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Update password and clear must_change_password flag
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.must_change_password = False
        request.user.save(update_fields=['password', 'must_change_password'])
        
        return self.success_response(
            message='Password changed successfully.'
        )


class UserViewSet(SuccessResponseMixin, viewsets.ModelViewSet):
    """
    Admin viewset for user management.
    
    Requires admin role for list/create/update/delete operations.
    Users can retrieve their own profile via GET /api/users/{id}/.
    
    Endpoints:
        GET /api/users/              - List all users (admin only)
        POST /api/users/             - Create new user (admin only)
        GET /api/users/{id}/         - Get user details (admin or self)
        PUT /api/users/{id}/         - Update user (admin only)
        PATCH /api/users/{id}/       - Partial update user (admin only)
        DELETE /api/users/{id}/      - Delete user (admin only)
    """
    
    queryset = User.objects.all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['role', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering_fields = ['username', 'email', 'date_joined', 'role']
    ordering = ['-date_joined']
    
    def get_permissions(self):
        """
        Return appropriate permissions based on action.
        
        @return: List of permission instances.
        """
        if self.action == 'retrieve':
            # Users can retrieve their own profile
            return [IsAuthenticated()]
        else:
            # All other actions require admin
            return [IsAuthenticated(), IsAdmin()]
    
    def get_serializer_class(self):
        """
        Return appropriate serializer based on action.
        
        @return: Serializer class.
        """
        if self.action == 'create':
            return UserAdminSerializer
        if self.action in ['update', 'partial_update']:
            return UserAdminSerializer
        return UserSerializer
    
    def list(self, request, *args, **kwargs):
        """
        List all users with pagination.
        
        @param request: The incoming request.
        @return: Paginated response with user list.
        """
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data)
    
    def retrieve(self, request, *args, **kwargs):
        """
        Get a specific user's details.
        
        Users can only retrieve their own profile unless they are admin.
        
        @param request: The incoming request.
        @return: Response with user data.
        """
        instance = self.get_object()
        
        # Check if user is accessing their own profile or is admin
        if instance != request.user and not IsAdmin().has_permission(request, self):
            return Response(
                {'success': False, 'error': {'message': 'You can only view your own profile.'}},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(instance)
        return self.success_response(data=serializer.data)
    
    def create(self, request, *args, **kwargs):
        """
        Create a new user.
        
        @param request: The incoming request.
        @return: Response with created user data.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        return self.created_response(
            data=UserSerializer(user).data,
            message='User created successfully.'
        )
    
    def update(self, request, *args, **kwargs):
        """
        Update an existing user.
        
        @param request: The incoming request.
        @return: Response with updated user data.
        """
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return self.success_response(
            data=UserSerializer(instance).data,
            message='User updated successfully.'
        )
    
    def destroy(self, request, *args, **kwargs):
        """
        Delete a user.
        
        @param request: The incoming request.
        @return: No content response.
        """
        instance = self.get_object()
        
        # Prevent self-deletion
        if instance == request.user:
            return Response(
                {'success': False, 'error': {'message': 'Cannot delete your own account.'}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        instance.delete()
        return self.no_content_response()
    
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """
        Activate a user account.
        
        @param request: The incoming request.
        @param pk: User primary key.
        @return: Response with updated user data.
        """
        user = self.get_object()
        user.is_active = True
        user.save(update_fields=['is_active'])
        
        return self.success_response(
            data=UserSerializer(user).data,
            message='User activated successfully.'
        )
    
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """
        Deactivate a user account.
        
        @param request: The incoming request.
        @param pk: User primary key.
        @return: Response with updated user data.
        """
        user = self.get_object()
        
        # Prevent self-deactivation
        if user == request.user:
            return Response(
                {'success': False, 'error': {'message': 'Cannot deactivate your own account.'}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user.is_active = False
        user.save(update_fields=['is_active'])
        
        return self.success_response(
            data=UserSerializer(user).data,
            message='User deactivated successfully.'
        )
    
    @action(detail=True, methods=['post'], url_path='reset-password')
    def reset_password(self, request, pk=None):
        """
        Reset a user's password (admin action).
        
        Generates a random 10-character password and sets must_change_password=True.
        Returns the generated password to the admin.
        
        @param request: The incoming request.
        @param pk: User primary key.
        @return: Response with the generated password.
        """
        user = self.get_object()
        
        # Prevent resetting own password via this endpoint
        if user == request.user:
            return Response(
                {'success': False, 'error': {'message': 'Use the change password feature to update your own password.'}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = AdminPasswordResetSerializer()
        new_password = serializer.save(user)
        
        return self.success_response(
            data={
                'user_id': user.id,
                'username': user.username,
                'email': user.email,
                'temporary_password': new_password
            },
            message=f'Password reset for {user.username}. User must change password on next login.'
        )

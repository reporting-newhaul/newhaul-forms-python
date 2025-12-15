# =============================================================================
# Form Builder - Authentication Views
# Updated: 2025-12-08
# Changes: Added registration settings check
# Description: API views for authentication endpoints
# =============================================================================
"""
Authentication API views.

Provides endpoints for:
- Login (session and JWT)
- Logout
- Token refresh (JWT)
- Registration
"""

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiParameter
from django.contrib.auth import login as django_login

from apps.core.mixins import SuccessResponseMixin
from apps.users.serializers import UserSerializer
from .serializers import (
    LoginSerializer,
    LogoutSerializer,
    TokenRefreshSerializer,
    RegisterSerializer,
    AuthResponseSerializer,
)
from .providers import SessionAuthProvider, JWTAuthProvider


class LoginView(SuccessResponseMixin, APIView):
    """
    User login endpoint.
    
    Supports both session-based and JWT authentication.
    Use the 'auth_type' query parameter to specify:
    - ?auth_type=jwt (default) - Returns access & refresh tokens
    - ?auth_type=session - Creates session cookie
    
    Endpoint: POST /api/auth/login/
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    @extend_schema(
        request=LoginSerializer,
        parameters=[
            OpenApiParameter(
                name='auth_type',
                type=str,
                location=OpenApiParameter.QUERY,
                required=False,
                default='jwt',
                enum=['jwt', 'session'],
                description='Authentication type: jwt (returns tokens) or session (creates cookie)'
            ),
        ],
        responses={
            200: OpenApiResponse(
                response=AuthResponseSerializer,
                description='Login successful'
            ),
            400: OpenApiResponse(description='Invalid credentials'),
        },
        description='Authenticate user and return access/refresh tokens (JWT) or session cookie'
    )
    def post(self, request):
        """
        Authenticate user with credentials.
        
        @param request: The incoming request.
        @return: Response with authentication tokens/session.
        """
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        user = serializer.validated_data['user']
        remember_me = serializer.validated_data.get('remember_me', False)
        
        # Determine authentication type (default to JWT for API usage)
        auth_type = request.query_params.get('auth_type', 'jwt')
        
        if auth_type == 'session':
            provider = SessionAuthProvider()
        else:
            provider = JWTAuthProvider()
        
        # Perform login
        auth_data = provider.login(request, user, remember_me=remember_me)
        
        # Also create Django session for @login_required views
        django_login(request, user)
        
        return self.success_response(
            data=auth_data,
            message='Login successful.'
        )


class LogoutView(SuccessResponseMixin, APIView):
    """
    User logout endpoint.
    
    For session auth: Destroys the session.
    For JWT auth: Blacklists the refresh token (if provided).
    
    Endpoint: POST /api/auth/logout/
    """
    
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        request=LogoutSerializer,
        responses={
            200: OpenApiResponse(description='Logout successful'),
        },
        description='Logout user and invalidate session/token'
    )
    def post(self, request):
        """
        Logout the current user.
        
        @param request: The incoming request.
        @return: Response confirming logout.
        """
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        refresh_token = serializer.validated_data.get('refresh_token')
        
        # Logout from both providers to ensure complete logout
        session_provider = SessionAuthProvider()
        jwt_provider = JWTAuthProvider()
        
        session_provider.logout(request)
        jwt_provider.logout(request, refresh_token=refresh_token)
        
        return self.success_response(message='Logout successful.')


class TokenRefreshView(SuccessResponseMixin, APIView):
    """
    JWT token refresh endpoint.
    
    Accepts a valid refresh token and returns new access/refresh tokens.
    
    Endpoint: POST /api/auth/refresh/
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    @extend_schema(
        request=TokenRefreshSerializer,
        responses={
            200: OpenApiResponse(
                response=AuthResponseSerializer,
                description='Token refreshed successfully'
            ),
            401: OpenApiResponse(description='Invalid or expired refresh token'),
        },
        description='Refresh JWT access token'
    )
    def post(self, request):
        """
        Refresh JWT tokens.
        
        @param request: The incoming request.
        @return: Response with new tokens.
        """
        serializer = TokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        refresh_token = serializer.validated_data['refresh_token']
        
        provider = JWTAuthProvider()
        result = provider.refresh_token(request, refresh_token=refresh_token)
        
        if result is None:
            return Response(
                {
                    'success': False,
                    'error': {
                        'code': 'invalid_token',
                        'message': 'Invalid or expired refresh token.'
                    }
                },
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        return self.success_response(
            data=result,
            message='Token refreshed successfully.'
        )


class RegisterView(SuccessResponseMixin, APIView):
    """
    User registration endpoint.
    
    Creates a new user account with responder role.
    Requires public registration to be enabled in system settings.
    
    Endpoint: POST /api/auth/register/
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    @extend_schema(
        request=RegisterSerializer,
        responses={
            201: OpenApiResponse(
                response=UserSerializer,
                description='Registration successful'
            ),
            400: OpenApiResponse(description='Validation error'),
            403: OpenApiResponse(description='Registration disabled'),
        },
        description='Register a new user account'
    )
    def post(self, request):
        """
        Register a new user.
        
        @param request: The incoming request.
        @return: Response with created user data.
        """
        # Check if public registration is enabled
        from apps.settings.models import SystemSettings
        
        if not SystemSettings.is_public_registration_enabled():
            return Response(
                {
                    'success': False,
                    'error': {
                        'code': 'registration_disabled',
                        'message': 'Public registration is currently disabled. Please contact an administrator.'
                    }
                },
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = serializer.save()
        
        return self.created_response(
            data=UserSerializer(user).data,
            message='Registration successful. Please log in.'
        )


class CurrentAuthView(SuccessResponseMixin, APIView):
    """
    Get current authentication status.
    
    Returns the currently authenticated user's information.
    
    Endpoint: GET /api/auth/status/
    """
    
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        responses={
            200: OpenApiResponse(
                response=UserSerializer,
                description='Current user information'
            ),
        },
        description='Get current authenticated user'
    )
    def get(self, request):
        """
        Get current user information.
        
        @param request: The incoming request.
        @return: Response with user data.
        """
        return self.success_response(
            data=UserSerializer(request.user).data
        )

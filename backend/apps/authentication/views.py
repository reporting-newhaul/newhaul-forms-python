# =============================================================================
# Form Builder - Authentication Views
# Updated: 2025-12-24
# Changes: Added password reset (forgot password) endpoints
# Description: API views for authentication endpoints
# =============================================================================
"""
Authentication API views.

Provides endpoints for:
- Login (session and JWT)
- Logout
- Token refresh (JWT)
- Registration
- Password reset (forgot password)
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
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
)
from .providers import SessionAuthProvider, JWTAuthProvider
from .models import PasswordResetToken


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


class PasswordResetRequestView(SuccessResponseMixin, APIView):
    """
    Request password reset (forgot password).
    
    Sends an email with a password reset link if the email exists.
    Always returns success to prevent email enumeration.
    
    Endpoint: POST /api/auth/password-reset/
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    @extend_schema(
        request=PasswordResetRequestSerializer,
        responses={
            200: OpenApiResponse(description='Password reset email sent (if account exists)'),
        },
        description='Request password reset email'
    )
    def post(self, request):
        """
        Request password reset.
        
        @param request: The incoming request.
        @return: Success response (always, to prevent enumeration).
        """
        from django.conf import settings
        from apps.core.email import send_template_email
        from apps.users.models import User
        
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        email = serializer.validated_data['email']
        
        # Look up user (but don't reveal if they exist)
        try:
            user = User.objects.get(email__iexact=email, is_active=True)
            
            # Create reset token
            token = PasswordResetToken.create_for_user(user)
            
            # Build reset URL
            site_url = getattr(settings, 'SITE_URL', request.build_absolute_uri('/')[:-1])
            reset_url = f"{site_url}/password-reset/{token.token}/"
            
            # Send email
            send_template_email(
                to=user.email,
                template='emails/password_reset.html',
                context={
                    'user': user,
                    'reset_url': reset_url,
                    'expires_hours': 24,
                },
                subject='Password Reset Request - Form Builder'
            )
            
        except User.DoesNotExist:
            # Don't reveal that the user doesn't exist
            pass
        
        return self.success_response(
            message='If an account with that email exists, a password reset link has been sent.'
        )


class PasswordResetConfirmView(SuccessResponseMixin, APIView):
    """
    Confirm password reset with token.
    
    Validates the token and sets the new password.
    
    Endpoint: POST /api/auth/password-reset/confirm/
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    @extend_schema(
        request=PasswordResetConfirmSerializer,
        responses={
            200: OpenApiResponse(description='Password reset successful'),
            400: OpenApiResponse(description='Invalid or expired token'),
        },
        description='Confirm password reset with token and new password'
    )
    def post(self, request):
        """
        Confirm password reset.
        
        @param request: The incoming request.
        @return: Response indicating success or failure.
        """
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        token_string = serializer.validated_data['token']
        new_password = serializer.validated_data['new_password']
        
        # Look up and validate token
        token = PasswordResetToken.get_valid_token(token_string)
        
        if not token:
            return Response(
                {
                    'success': False,
                    'error': {
                        'code': 'invalid_token',
                        'message': 'This password reset link is invalid or has expired. Please request a new one.'
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Reset the password
        user = token.user
        user.set_password(new_password)
        user.must_change_password = False  # Clear flag since user just set their password
        user.save(update_fields=['password', 'must_change_password'])
        
        # Mark token as used
        token.mark_used()
        
        return self.success_response(
            message='Your password has been reset successfully. You can now log in with your new password.'
        )


class PasswordResetValidateView(SuccessResponseMixin, APIView):
    """
    Validate a password reset token.
    
    Used by the frontend to check if a token is valid before showing the reset form.
    
    Endpoint: GET /api/auth/password-reset/validate/{token}/
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    
    @extend_schema(
        responses={
            200: OpenApiResponse(description='Token is valid'),
            400: OpenApiResponse(description='Token is invalid or expired'),
        },
        description='Validate password reset token'
    )
    def get(self, request, token):
        """
        Validate password reset token.
        
        @param request: The incoming request.
        @param token: The token to validate.
        @return: Response indicating if token is valid.
        """
        token_obj = PasswordResetToken.get_valid_token(token)
        
        if not token_obj:
            return Response(
                {
                    'success': False,
                    'error': {
                        'code': 'invalid_token',
                        'message': 'This password reset link is invalid or has expired.'
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return self.success_response(
            data={
                'email': token_obj.user.email,
                'expires_at': token_obj.expires_at.isoformat()
            },
            message='Token is valid.'
        )

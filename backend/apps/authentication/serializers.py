# =============================================================================
# Form Builder - Authentication Serializers
# Updated: 2025-12-24
# Changes: Added PasswordResetRequestSerializer and PasswordResetConfirmSerializer
# Description: Serializers for authentication endpoints
# =============================================================================
"""
Serializers for authentication operations.

Provides serializers for login, logout, token refresh, and registration.
"""

from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password

from apps.users.models import User
from apps.users.serializers import UserSerializer


class LoginSerializer(serializers.Serializer):
    """
    Serializer for user login.
    
    Accepts username (or email) and password, validates credentials,
    and returns the authenticated user.
    """
    
    username = serializers.CharField(
        required=True,
        help_text='Username or email address'
    )
    password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'}
    )
    remember_me = serializers.BooleanField(
        required=False,
        default=False,
        help_text='Keep session active for extended period'
    )
    
    def validate(self, attrs):
        """
        Validate login credentials.
        
        @param attrs: Input data.
        @return: Validated data with authenticated user.
        @raises serializers.ValidationError: If credentials are invalid.
        """
        username = attrs.get('username')
        password = attrs.get('password')
        
        if username and password:
            user = authenticate(
                request=self.context.get('request'),
                username=username,
                password=password
            )
            
            if not user:
                raise serializers.ValidationError({
                    'non_field_errors': ['Invalid username or password.']
                })
            
            if not user.is_active:
                raise serializers.ValidationError({
                    'non_field_errors': ['User account is disabled.']
                })
            
            attrs['user'] = user
        else:
            raise serializers.ValidationError({
                'non_field_errors': ['Must include username and password.']
            })
        
        return attrs


class LogoutSerializer(serializers.Serializer):
    """
    Serializer for user logout.
    
    Optionally accepts refresh token for JWT blacklisting.
    """
    
    refresh_token = serializers.CharField(
        required=False,
        help_text='Refresh token to blacklist (for JWT auth)'
    )


class TokenRefreshSerializer(serializers.Serializer):
    """
    Serializer for JWT token refresh.
    
    Accepts refresh token and returns new access/refresh tokens.
    """
    
    refresh_token = serializers.CharField(
        required=True,
        help_text='Valid refresh token'
    )


class RegisterSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration.
    
    Creates a new user account with responder role.
    """
    
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = User
        fields = [
            'email',
            'username',
            'password',
            'password_confirm',
            'first_name',
            'last_name',
        ]
    
    def validate(self, attrs):
        """
        Validate passwords match.
        
        @param attrs: Input data.
        @return: Validated data.
        @raises serializers.ValidationError: If passwords don't match.
        """
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.'
            })
        return attrs
    
    def validate_email(self, value):
        """
        Validate email is unique.
        
        @param value: Email address.
        @return: Normalized email.
        @raises serializers.ValidationError: If email already exists.
        """
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value.lower()
    
    def validate_username(self, value):
        """
        Validate username is unique.
        
        @param value: Username.
        @return: Username.
        @raises serializers.ValidationError: If username already exists.
        """
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError('A user with this username already exists.')
        return value
    
    def create(self, validated_data):
        """
        Create new user with responder role.
        
        @param validated_data: Validated field data.
        @return: Created User instance.
        """
        return User.objects.create_user(**validated_data)


class AuthResponseSerializer(serializers.Serializer):
    """
    Serializer for authentication response.
    
    Used for documenting API response format.
    """
    
    provider = serializers.CharField(help_text='Authentication provider used')
    access_token = serializers.CharField(
        required=False,
        help_text='JWT access token (for JWT auth)'
    )
    refresh_token = serializers.CharField(
        required=False,
        help_text='JWT refresh token (for JWT auth)'
    )
    csrf_token = serializers.CharField(
        required=False,
        help_text='CSRF token (for session auth)'
    )
    token_type = serializers.CharField(
        required=False,
        help_text='Token type (Bearer for JWT)'
    )
    expires_in = serializers.IntegerField(
        required=False,
        help_text='Token expiration in seconds'
    )
    must_change_password = serializers.BooleanField(
        required=False,
        help_text='Whether user must change password on login'
    )
    user = UserSerializer(help_text='Authenticated user information')


class PasswordResetRequestSerializer(serializers.Serializer):
    """
    Serializer for password reset request (forgot password).
    
    Accepts email address and triggers sending of reset link.
    """
    
    email = serializers.EmailField(
        required=True,
        help_text='Email address associated with the account'
    )
    
    def validate_email(self, value):
        """
        Normalize email address.
        
        @param value: Email address.
        @return: Normalized email.
        """
        return value.lower().strip()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """
    Serializer for password reset confirmation.
    
    Accepts token and new password to complete the reset.
    """
    
    token = serializers.CharField(
        required=True,
        help_text='Password reset token from email'
    )
    new_password = serializers.CharField(
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'},
        help_text='New password'
    )
    new_password_confirm = serializers.CharField(
        required=True,
        style={'input_type': 'password'},
        help_text='Confirm new password'
    )
    
    def validate(self, attrs):
        """
        Validate passwords match.
        
        @param attrs: Input data.
        @return: Validated data.
        @raises serializers.ValidationError: If passwords don't match.
        """
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({
                'new_password_confirm': 'Passwords do not match.'
            })
        return attrs

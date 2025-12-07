# =============================================================================
# Form Builder - User Serializers
# Created: 2025-12-07
# Description: Serializers for User model and related operations
# =============================================================================
"""
User serializers for the Form Builder API.

Provides serializers for user registration, profile management,
and admin user management.
"""

from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password

from .models import User, UserRole


class UserSerializer(serializers.ModelSerializer):
    """
    Standard user serializer for API responses.
    
    Excludes sensitive fields like password.
    """
    
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'username',
            'first_name',
            'last_name',
            'full_name',
            'role',
            'is_active',
            'avatar_url',
            'timezone',
            'date_joined',
            'last_login',
        ]
        read_only_fields = ['id', 'date_joined', 'last_login']


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration.
    
    Handles password validation and creation.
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
        Validate that passwords match.
        
        @param attrs: Validated field data.
        @return: Validated data.
        @raises serializers.ValidationError: If passwords don't match.
        """
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.'
            })
        return attrs
    
    def create(self, validated_data):
        """
        Create a new user with the validated data.
        
        @param validated_data: Validated field data.
        @return: Created User instance.
        """
        return User.objects.create_user(**validated_data)


class UserUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating user profile.
    
    Does not allow changing email or role (admin action).
    """
    
    class Meta:
        model = User
        fields = [
            'first_name',
            'last_name',
            'avatar_url',
            'timezone',
        ]


class UserAdminSerializer(serializers.ModelSerializer):
    """
    Serializer for admin user management.
    
    Allows admins to update roles and active status.
    """
    
    password = serializers.CharField(
        write_only=True,
        required=False,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'username',
            'password',
            'first_name',
            'last_name',
            'role',
            'is_active',
            'is_staff',
            'avatar_url',
            'timezone',
            'date_joined',
            'last_login',
        ]
        read_only_fields = ['id', 'date_joined', 'last_login']
    
    def create(self, validated_data):
        """
        Create a new user (admin action).
        
        @param validated_data: Validated field data.
        @return: Created User instance.
        """
        password = validated_data.pop('password', None)
        user = User(**validated_data)
        if password:
            user.set_password(password)
        user.save()
        return user
    
    def update(self, instance, validated_data):
        """
        Update an existing user (admin action).
        
        @param instance: Existing User instance.
        @param validated_data: Validated field data.
        @return: Updated User instance.
        """
        password = validated_data.pop('password', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if password:
            instance.set_password(password)
        
        instance.save()
        return instance


class PasswordChangeSerializer(serializers.Serializer):
    """
    Serializer for password change.
    
    Requires current password and new password with confirmation.
    """
    
    current_password = serializers.CharField(
        required=True,
        style={'input_type': 'password'}
    )
    new_password = serializers.CharField(
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    new_password_confirm = serializers.CharField(
        required=True,
        style={'input_type': 'password'}
    )
    
    def validate_current_password(self, value):
        """
        Validate current password is correct.
        
        @param value: Current password.
        @return: Validated password.
        @raises serializers.ValidationError: If password is incorrect.
        """
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value
    
    def validate(self, attrs):
        """
        Validate new passwords match.
        
        @param attrs: Validated field data.
        @return: Validated data.
        @raises serializers.ValidationError: If passwords don't match.
        """
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({
                'new_password_confirm': 'New passwords do not match.'
            })
        return attrs


class UserMinimalSerializer(serializers.ModelSerializer):
    """
    Minimal user serializer for nested representations.
    
    Only includes essential fields for displaying user info.
    """
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role']
        read_only_fields = fields

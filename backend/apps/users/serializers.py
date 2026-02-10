# =============================================================================
# Form Builder - User Serializers
# Updated: 2026-02-09
# Changes: Auto-set is_staff=True when role is 'admin' in UserAdminSerializer
#          create() and update() to fix admin users missing staff flag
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
        
        Automatically sets is_staff=True for admin role users so they get
        full platform access (form sharing, admin views, etc.).
        
        @param validated_data: Validated field data.
        @return: Created User instance.
        """
        # Auto-sync is_staff with admin role
        if validated_data.get('role') == 'admin':
            validated_data['is_staff'] = True
        
        password = validated_data.pop('password', None)
        user = User(**validated_data)
        if password:
            user.set_password(password)
        user.save()
        return user
    
    def update(self, instance, validated_data):
        """
        Update an existing user (admin action).
        
        Automatically syncs is_staff with role changes — sets True for admin,
        False when demoted from admin (unless explicitly overridden).
        
        @param instance: Existing User instance.
        @param validated_data: Validated field data.
        @return: Updated User instance.
        """
        # Auto-sync is_staff with role changes (if role is being updated)
        if 'role' in validated_data and 'is_staff' not in validated_data:
            validated_data['is_staff'] = validated_data['role'] == 'admin'
        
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


class AdminPasswordResetSerializer(serializers.Serializer):
    """
    Serializer for admin-initiated password reset.
    
    Returns a randomly generated password that the admin
    can share with the user. Sets must_change_password=True
    so the user must change it on next login.
    """
    
    def generate_random_password(self, length=10):
        """
        Generate a random password.
        
        Uses a mix of letters, digits, and special characters.
        
        @param length: Length of password to generate.
        @return: Random password string.
        """
        import secrets
        import string
        
        # Use a mix of characters for security
        alphabet = string.ascii_letters + string.digits + '!@#$%&*'
        # Ensure at least one of each type
        password = [
            secrets.choice(string.ascii_lowercase),
            secrets.choice(string.ascii_uppercase),
            secrets.choice(string.digits),
            secrets.choice('!@#$%&*'),
        ]
        # Fill the rest randomly
        password += [secrets.choice(alphabet) for _ in range(length - 4)]
        # Shuffle to avoid predictable positions
        secrets.SystemRandom().shuffle(password)
        return ''.join(password)
    
    def save(self, user):
        """
        Reset the user's password and set must_change_password flag.
        
        @param user: User instance to reset password for.
        @return: The generated password (plaintext).
        """
        new_password = self.generate_random_password()
        user.set_password(new_password)
        user.must_change_password = True
        user.save(update_fields=['password', 'must_change_password'])
        return new_password

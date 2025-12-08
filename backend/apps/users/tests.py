# =============================================================================
# Form Builder - User Tests
# Created: 2025-12-07
# Description: Test suite for user model and API
# =============================================================================
"""
Tests for the users app.

Coverage:
- User model creation and properties
- User manager methods
- Role-based permissions
- User API endpoints
"""

import pytest
from django.urls import reverse
from rest_framework import status

from apps.users.models import User, UserRole
from tests.factories import UserFactory, AdminUserFactory, DesignerUserFactory


# =============================================================================
# User Model Tests
# =============================================================================

@pytest.mark.django_db
class TestUserModel:
    """Tests for User model."""
    
    def test_create_user(self):
        """Test creating a regular user."""
        user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123'
        )
        assert user.email == 'test@example.com'
        assert user.username == 'testuser'
        assert user.role == UserRole.RESPONDER  # Default role
        assert user.is_active
        assert not user.is_staff
        assert user.check_password('testpass123')
    
    def test_create_superuser(self):
        """Test creating a superuser."""
        user = User.objects.create_superuser(
            email='admin@example.com',
            username='admin',
            password='adminpass123'
        )
        assert user.role == UserRole.ADMIN
        assert user.is_staff
        assert user.is_superuser
    
    def test_user_str(self):
        """Test user string representation."""
        user = UserFactory(username='johndoe')
        assert str(user) == 'johndoe'
    
    def test_get_full_name(self):
        """Test get_full_name method."""
        user = UserFactory(first_name='John', last_name='Doe')
        assert user.get_full_name() == 'John Doe'
    
    def test_get_full_name_fallback(self):
        """Test get_full_name fallback to username."""
        user = UserFactory(first_name='', last_name='', username='johndoe')
        assert user.get_full_name() == 'johndoe'
    
    def test_get_short_name(self):
        """Test get_short_name method."""
        user = UserFactory(first_name='John')
        assert user.get_short_name() == 'John'
    
    def test_email_required(self):
        """Test that email is required."""
        with pytest.raises(ValueError, match='email address'):
            User.objects.create_user(
                email='',
                username='testuser',
                password='pass123'
            )
    
    def test_username_required(self):
        """Test that username is required."""
        with pytest.raises(ValueError, match='username'):
            User.objects.create_user(
                email='test@example.com',
                username='',
                password='pass123'
            )


@pytest.mark.django_db
class TestUserRoles:
    """Tests for user role properties and permissions."""
    
    def test_is_admin(self):
        """Test is_admin property."""
        admin = AdminUserFactory()
        designer = DesignerUserFactory()
        
        assert admin.is_admin
        assert not designer.is_admin
    
    def test_is_designer(self):
        """Test is_designer property."""
        designer = DesignerUserFactory()
        assert designer.is_designer
    
    def test_is_viewer(self):
        """Test is_viewer property."""
        viewer = UserFactory(role='viewer')
        assert viewer.is_viewer
    
    def test_is_responder(self):
        """Test is_responder property."""
        responder = UserFactory(role='responder')
        assert responder.is_responder
    
    def test_can_create_forms(self):
        """Test can_create_forms permission."""
        admin = AdminUserFactory()
        designer = DesignerUserFactory()
        responder = UserFactory(role='responder')
        
        assert admin.can_create_forms()
        assert designer.can_create_forms()
        assert not responder.can_create_forms()
    
    def test_can_manage_users(self):
        """Test can_manage_users permission."""
        admin = AdminUserFactory()
        designer = DesignerUserFactory()
        
        assert admin.can_manage_users()
        assert not designer.can_manage_users()
    
    def test_can_manage_datasources(self):
        """Test can_manage_datasources permission."""
        admin = AdminUserFactory()
        designer = DesignerUserFactory()
        
        assert admin.can_manage_datasources()
        assert not designer.can_manage_datasources()


# =============================================================================
# User API Tests
# =============================================================================

@pytest.mark.django_db
class TestUserAPI:
    """Tests for User API endpoints."""
    
    def test_user_list_requires_auth(self, api_client):
        """Test that user list requires authentication."""
        url = reverse('user-list')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_admin_can_list_users(self, admin_client):
        """Test admin can list all users."""
        UserFactory.create_batch(3)
        url = reverse('user-list')
        response = admin_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        # Response includes admin user + 3 created users
        assert len(response.data['data']['results']) >= 3
    
    def test_non_admin_cannot_list_users(self, authenticated_client):
        """Test non-admin cannot list users."""
        url = reverse('user-list')
        response = authenticated_client.get(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_user_can_retrieve_self(self, api_client, user):
        """Test user can retrieve own profile."""
        api_client.force_authenticate(user=user)
        url = reverse('user-detail', args=[user.id])
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['username'] == user.username
    
    def test_admin_can_update_user(self, admin_client):
        """Test admin can update any user."""
        user = UserFactory()
        url = reverse('user-detail', args=[user.id])
        response = admin_client.patch(url, {'first_name': 'Updated'})
        
        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.first_name == 'Updated'
    
    def test_user_me_endpoint(self, authenticated_client, user):
        """Test /me/ endpoint returns current user."""
        url = reverse('user-me')
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['id'] == user.id


# =============================================================================
# User Factory Tests
# =============================================================================

@pytest.mark.django_db
class TestUserFactory:
    """Tests for UserFactory."""
    
    def test_create_user(self):
        """Test UserFactory creates valid user."""
        user = UserFactory()
        assert user.id is not None
        assert '@' in user.email
        assert user.role == 'responder'
    
    def test_admin_factory(self):
        """Test AdminUserFactory creates admin."""
        admin = AdminUserFactory()
        assert admin.role == 'admin'
        assert admin.is_staff
        assert admin.is_superuser
    
    def test_designer_factory(self):
        """Test DesignerUserFactory creates designer."""
        designer = DesignerUserFactory()
        assert designer.role == 'designer'
    
    def test_batch_create(self):
        """Test creating batch of users."""
        users = UserFactory.create_batch(5)
        assert len(users) == 5
        # All usernames should be unique
        usernames = [u.username for u in users]
        assert len(set(usernames)) == 5

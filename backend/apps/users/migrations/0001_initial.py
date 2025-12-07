# =============================================================================
# Form Builder - Users Initial Migration
# Created: 2025-12-07
# Description: Initial migration for custom User model
# =============================================================================

from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):
    """Initial migration for the custom User model."""

    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.CreateModel(
            name='User',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('password', models.CharField(max_length=128, verbose_name='password')),
                ('last_login', models.DateTimeField(blank=True, null=True, verbose_name='last login')),
                ('is_superuser', models.BooleanField(default=False, help_text='Designates that this user has all permissions without explicitly assigning them.', verbose_name='superuser status')),
                ('email', models.EmailField(db_index=True, help_text='Primary email address for login and notifications', max_length=254, unique=True)),
                ('username', models.CharField(db_index=True, help_text='Unique username for display', max_length=150, unique=True)),
                ('first_name', models.CharField(blank=True, help_text="User's first name", max_length=150)),
                ('last_name', models.CharField(blank=True, help_text="User's last name", max_length=150)),
                ('role', models.CharField(choices=[('admin', 'Admin'), ('designer', 'Form Designer'), ('viewer', 'Viewer'), ('responder', 'Responder')], db_index=True, default='responder', help_text='User role for access control', max_length=20)),
                ('is_active', models.BooleanField(default=True, help_text='Whether this user account is active')),
                ('is_staff', models.BooleanField(default=False, help_text='Whether the user can access the admin site')),
                ('date_joined', models.DateTimeField(default=django.utils.timezone.now, help_text='Timestamp when user was created')),
                ('avatar_url', models.URLField(blank=True, help_text='URL to user avatar image', max_length=500, null=True)),
                ('timezone', models.CharField(default='UTC', help_text="User's preferred timezone", max_length=50)),
                ('groups', models.ManyToManyField(blank=True, help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.', related_name='user_set', related_query_name='user', to='auth.group', verbose_name='groups')),
                ('user_permissions', models.ManyToManyField(blank=True, help_text='Specific permissions for this user.', related_name='user_set', related_query_name='user', to='auth.permission', verbose_name='user permissions')),
            ],
            options={
                'verbose_name': 'User',
                'verbose_name_plural': 'Users',
                'db_table': 'users',
                'ordering': ['-date_joined'],
            },
        ),
    ]

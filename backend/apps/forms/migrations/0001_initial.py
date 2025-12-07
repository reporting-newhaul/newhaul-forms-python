# =============================================================================
# Form Builder - Forms Initial Migration
# Created: 2025-12-07
# Description: Initial migration for form models
# =============================================================================

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    """Initial migration for form models."""

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # Form model
        migrations.CreateModel(
            name='Form',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True, help_text='Timestamp when this record was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='Timestamp when this record was last updated')),
                ('title', models.CharField(help_text='Form title', max_length=255)),
                ('description', models.TextField(blank=True, help_text='Form description or instructions')),
                ('slug', models.SlugField(blank=True, help_text='URL-friendly identifier', max_length=100, unique=True)),
                ('mode', models.CharField(choices=[('traditional', 'Traditional'), ('conversational', 'Conversational'), ('hybrid', 'Hybrid')], default='traditional', help_text='Form presentation mode', max_length=20)),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('published', 'Published'), ('archived', 'Archived')], db_index=True, default='draft', help_text='Publication status', max_length=20)),
                ('access_type', models.CharField(choices=[('public', 'Public'), ('internal', 'Internal (Authenticated)'), ('restricted', 'Restricted (Specific Users)')], default='public', help_text='Access control type', max_length=20)),
                ('start_date', models.DateTimeField(blank=True, help_text='When form becomes available', null=True)),
                ('end_date', models.DateTimeField(blank=True, help_text='When form closes', null=True)),
                ('submission_limit', models.PositiveIntegerField(blank=True, help_text='Maximum total submissions allowed', null=True)),
                ('theme_config', models.JSONField(blank=True, default=dict, help_text='Theme configuration (colors, fonts, backgrounds)')),
                ('welcome_screen', models.JSONField(blank=True, default=dict, help_text='Welcome screen configuration for conversational mode')),
                ('thank_you_screen', models.JSONField(blank=True, default=dict, help_text='Thank you screen configuration')),
                ('owner', models.ForeignKey(help_text='User who owns this form', on_delete=django.db.models.deletion.CASCADE, related_name='forms', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Form',
                'verbose_name_plural': 'Forms',
                'db_table': 'forms',
                'ordering': ['-created_at'],
            },
        ),
        # FormSection model
        migrations.CreateModel(
            name='FormSection',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True, help_text='Timestamp when this record was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='Timestamp when this record was last updated')),
                ('order_index', models.PositiveIntegerField(db_index=True, default=0, help_text='Index for manual ordering (lower values appear first)')),
                ('title', models.CharField(help_text='Section title', max_length=255)),
                ('description', models.TextField(blank=True, help_text='Section description or instructions')),
                ('mode', models.CharField(choices=[('traditional', 'Traditional'), ('conversational', 'Conversational')], default='traditional', help_text='Section presentation mode (for hybrid forms)', max_length=20)),
                ('is_visible', models.BooleanField(default=True, help_text='Whether section is visible by default')),
                ('form', models.ForeignKey(help_text='Parent form', on_delete=django.db.models.deletion.CASCADE, related_name='sections', to='forms.form')),
            ],
            options={
                'verbose_name': 'Form Section',
                'verbose_name_plural': 'Form Sections',
                'db_table': 'form_sections',
                'ordering': ['form', 'order_index'],
                'unique_together': {('form', 'order_index')},
            },
        ),
        # Question model
        migrations.CreateModel(
            name='Question',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True, help_text='Timestamp when this record was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='Timestamp when this record was last updated')),
                ('order_index', models.PositiveIntegerField(db_index=True, default=0, help_text='Index for manual ordering (lower values appear first)')),
                ('type', models.CharField(choices=[('text_short', 'Short Text'), ('text_long', 'Long Text'), ('number', 'Number'), ('email', 'Email'), ('phone', 'Phone'), ('radio', 'Radio (Single Choice)'), ('checkbox', 'Checkbox (Multiple Choice)'), ('dropdown', 'Dropdown'), ('dropdown_dynamic', 'Dynamic Dropdown'), ('dropdown_cascade', 'Cascading Dropdown'), ('image_choice', 'Image Choice'), ('slider', 'Slider'), ('signature', 'Signature'), ('geolocation', 'Geolocation'), ('file_upload', 'File Upload'), ('matrix', 'Matrix/Rating Grid'), ('section_header', 'Section Header'), ('content_image', 'Image Block'), ('content_video', 'Video Block'), ('content_html', 'HTML Block')], help_text='Question type', max_length=50)),
                ('label', models.TextField(help_text='Question text/label')),
                ('description', models.TextField(blank=True, help_text='Help text or additional instructions')),
                ('required', models.BooleanField(default=False, help_text='Whether answer is required')),
                ('config', models.JSONField(blank=True, default=dict, help_text='Question configuration (placeholder, validation, etc.)')),
                ('datasource_id', models.PositiveIntegerField(blank=True, help_text='ID of dynamic data source (for dropdown_dynamic/cascade)', null=True)),
                ('is_visible', models.BooleanField(default=True, help_text='Whether question is visible by default')),
                ('section', models.ForeignKey(help_text='Parent section', on_delete=django.db.models.deletion.CASCADE, related_name='questions', to='forms.formsection')),
            ],
            options={
                'verbose_name': 'Question',
                'verbose_name_plural': 'Questions',
                'db_table': 'questions',
                'ordering': ['section', 'order_index'],
            },
        ),
        # QuestionOption model
        migrations.CreateModel(
            name='QuestionOption',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('order_index', models.PositiveIntegerField(db_index=True, default=0, help_text='Index for manual ordering (lower values appear first)')),
                ('label', models.CharField(help_text='Display label', max_length=255)),
                ('value', models.CharField(help_text='Stored value', max_length=255)),
                ('image_url', models.URLField(blank=True, help_text='Image URL (for image_choice questions)', max_length=500, null=True)),
                ('question', models.ForeignKey(help_text='Parent question', on_delete=django.db.models.deletion.CASCADE, related_name='options', to='forms.question')),
            ],
            options={
                'verbose_name': 'Question Option',
                'verbose_name_plural': 'Question Options',
                'db_table': 'question_options',
                'ordering': ['question', 'order_index'],
            },
        ),
        # FormShare model
        migrations.CreateModel(
            name='FormShare',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True, help_text='Timestamp when this record was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='Timestamp when this record was last updated')),
                ('permission', models.CharField(choices=[('view', 'View Only'), ('edit', 'Can Edit')], default='view', help_text='Access level', max_length=10)),
                ('form', models.ForeignKey(help_text='Shared form', on_delete=django.db.models.deletion.CASCADE, related_name='shares', to='forms.form')),
                ('user', models.ForeignKey(help_text='User who has access', on_delete=django.db.models.deletion.CASCADE, related_name='shared_forms', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Form Share',
                'verbose_name_plural': 'Form Shares',
                'db_table': 'form_shares',
                'unique_together': {('form', 'user')},
            },
        ),
        # FormVersion model
        migrations.CreateModel(
            name='FormVersion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True, help_text='Timestamp when this record was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='Timestamp when this record was last updated')),
                ('version_number', models.PositiveIntegerField(help_text='Sequential version number')),
                ('snapshot', models.JSONField(help_text='Complete form state as JSON')),
                ('description', models.CharField(blank=True, help_text='Description of changes', max_length=255)),
                ('form', models.ForeignKey(help_text='Parent form', on_delete=django.db.models.deletion.CASCADE, related_name='versions', to='forms.form')),
                ('created_by', models.ForeignKey(help_text='User who created this version', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='form_versions', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Form Version',
                'verbose_name_plural': 'Form Versions',
                'db_table': 'form_versions',
                'ordering': ['form', '-version_number'],
                'unique_together': {('form', 'version_number')},
            },
        ),
        # Add indexes for Form
        migrations.AddIndex(
            model_name='form',
            index=models.Index(fields=['owner', 'status'], name='forms_owner_i_5c8f5a_idx'),
        ),
        migrations.AddIndex(
            model_name='form',
            index=models.Index(fields=['status', 'access_type'], name='forms_status_59c8f4_idx'),
        ),
    ]

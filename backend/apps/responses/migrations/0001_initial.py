# =============================================================================
# Form Builder - Responses Migration
# Created: 2025-12-07
# Description: Initial migration for FormResponse, ResponseAnswer, FileUpload
# =============================================================================
"""
Initial migration for response collection models.
"""

import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('forms', '0001_initial'),
    ]

    operations = [
        # FormResponse model
        migrations.CreateModel(
            name='FormResponse',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='When record was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='When record was last updated')),
                ('status', models.CharField(
                    choices=[
                        ('draft', 'Draft'),
                        ('submitted', 'Submitted'),
                        ('partial', 'Partial')
                    ],
                    default='draft',
                    help_text='Response status',
                    max_length=20
                )),
                ('resume_token', models.CharField(
                    blank=True,
                    help_text='Token to resume incomplete submission',
                    max_length=64,
                    unique=True
                )),
                ('submitted_at', models.DateTimeField(
                    blank=True,
                    help_text='When the response was submitted',
                    null=True
                )),
                ('ip_address', models.GenericIPAddressField(
                    blank=True,
                    help_text='Respondent IP address',
                    null=True
                )),
                ('user_agent', models.TextField(
                    blank=True,
                    help_text='Respondent browser/device info'
                )),
                ('metadata', models.JSONField(
                    blank=True,
                    default=dict,
                    help_text='Additional metadata (device, referrer, duration, etc.)'
                )),
                ('form', models.ForeignKey(
                    help_text='Form being responded to',
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='responses',
                    to='forms.form'
                )),
                ('respondent', models.ForeignKey(
                    blank=True,
                    help_text='User who submitted (null for anonymous)',
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='form_responses',
                    to=settings.AUTH_USER_MODEL
                )),
            ],
            options={
                'verbose_name': 'Form Response',
                'verbose_name_plural': 'Form Responses',
                'db_table': 'form_responses',
                'ordering': ['-created_at'],
            },
        ),
        
        # Indexes for FormResponse
        migrations.AddIndex(
            model_name='formresponse',
            index=models.Index(fields=['form', 'status'], name='form_respon_form_id_status_idx'),
        ),
        migrations.AddIndex(
            model_name='formresponse',
            index=models.Index(fields=['respondent'], name='form_respon_respond_idx'),
        ),
        migrations.AddIndex(
            model_name='formresponse',
            index=models.Index(fields=['resume_token'], name='form_respon_resume_idx'),
        ),
        migrations.AddIndex(
            model_name='formresponse',
            index=models.Index(fields=['submitted_at'], name='form_respon_submit_idx'),
        ),
        
        # ResponseAnswer model
        migrations.CreateModel(
            name='ResponseAnswer',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='When record was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='When record was last updated')),
                ('value', models.TextField(blank=True, help_text='Single answer value (text, number, date, etc.)')),
                ('values', models.JSONField(
                    blank=True,
                    default=list,
                    help_text='Multiple values (for checkbox, ranking, matrix, etc.)'
                )),
                ('question', models.ForeignKey(
                    help_text='Question being answered',
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='answers',
                    to='forms.question'
                )),
                ('response', models.ForeignKey(
                    help_text='Parent form response',
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='answers',
                    to='responses.formresponse'
                )),
            ],
            options={
                'verbose_name': 'Response Answer',
                'verbose_name_plural': 'Response Answers',
                'db_table': 'response_answers',
                'unique_together': {('response', 'question')},
            },
        ),
        
        # FileUpload model
        migrations.CreateModel(
            name='FileUpload',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='When record was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='When record was last updated')),
                ('original_filename', models.CharField(help_text='Original filename', max_length=255)),
                ('stored_filename', models.CharField(help_text='Filename used in storage', max_length=255)),
                ('file_path', models.CharField(help_text='Full path to file in storage', max_length=512)),
                ('file_size', models.PositiveIntegerField(help_text='File size in bytes')),
                ('mime_type', models.CharField(help_text='File MIME type', max_length=100)),
                ('checksum', models.CharField(blank=True, help_text='MD5 checksum for integrity', max_length=64)),
                ('question', models.ForeignKey(
                    blank=True,
                    help_text='Question the file was uploaded for',
                    null=True,
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='uploads',
                    to='forms.question'
                )),
                ('response', models.ForeignKey(
                    blank=True,
                    help_text='Associated form response',
                    null=True,
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='files',
                    to='responses.formresponse'
                )),
                ('uploaded_by', models.ForeignKey(
                    blank=True,
                    help_text='User who uploaded the file',
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='uploads',
                    to=settings.AUTH_USER_MODEL
                )),
            ],
            options={
                'verbose_name': 'File Upload',
                'verbose_name_plural': 'File Uploads',
                'db_table': 'file_uploads',
                'ordering': ['-created_at'],
            },
        ),
    ]

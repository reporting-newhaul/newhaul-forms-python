# Generated migration for webhooks app
# Updated: 2025-12-07

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('forms', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Webhook',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('name', models.CharField(blank=True, help_text='Name/description of this webhook', max_length=255)),
                ('url', models.URLField(help_text='Target URL for webhook delivery', max_length=500)),
                ('secret', models.CharField(blank=True, help_text='Secret for HMAC-SHA256 signature (optional)', max_length=255)),
                ('events', models.JSONField(default=list, help_text='List of events to trigger on')),
                ('is_active', models.BooleanField(default=True, help_text='Whether this webhook is enabled')),
                ('headers', models.JSONField(blank=True, default=dict, help_text='Custom headers to include in requests')),
                ('max_retries', models.PositiveIntegerField(default=5, help_text='Maximum retry attempts')),
                ('form', models.ForeignKey(help_text='Form this webhook belongs to', on_delete=django.db.models.deletion.CASCADE, related_name='webhooks', to='forms.form')),
            ],
            options={
                'db_table': 'webhooks',
                'ordering': ['form', 'name'],
            },
        ),
        migrations.CreateModel(
            name='WebhookDelivery',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('event', models.CharField(choices=[('submission', 'Form Submission'), ('update', 'Response Update'), ('delete', 'Response Delete')], help_text='Event that triggered this delivery', max_length=20)),
                ('payload', models.JSONField(help_text='Request payload')),
                ('status', models.CharField(choices=[('pending', 'Pending'), ('success', 'Success'), ('failed', 'Failed'), ('retrying', 'Retrying')], default='pending', help_text='Delivery status', max_length=20)),
                ('response_status', models.PositiveIntegerField(blank=True, help_text='HTTP response status code', null=True)),
                ('response_body', models.TextField(blank=True, help_text='Response body (truncated to 1000 chars)')),
                ('attempt', models.PositiveIntegerField(default=0, help_text='Current attempt number')),
                ('next_retry', models.DateTimeField(blank=True, help_text='Scheduled time for next retry', null=True)),
                ('error_message', models.TextField(blank=True, help_text='Error message if failed')),
                ('duration_ms', models.PositiveIntegerField(default=0, help_text='Request duration in milliseconds')),
                ('webhook', models.ForeignKey(help_text='Webhook configuration', on_delete=django.db.models.deletion.CASCADE, related_name='deliveries', to='webhooks.webhook')),
            ],
            options={
                'db_table': 'webhook_deliveries',
                'ordering': ['-created_at'],
                'verbose_name_plural': 'Webhook Deliveries',
            },
        ),
        migrations.AddIndex(
            model_name='webhook',
            index=models.Index(fields=['form', 'is_active'], name='webhooks_form_id_abc123_idx'),
        ),
        migrations.AddIndex(
            model_name='webhookdelivery',
            index=models.Index(fields=['webhook', 'status'], name='webhook_del_webhook_def456_idx'),
        ),
        migrations.AddIndex(
            model_name='webhookdelivery',
            index=models.Index(fields=['status', 'next_retry'], name='webhook_del_status_ghi789_idx'),
        ),
    ]

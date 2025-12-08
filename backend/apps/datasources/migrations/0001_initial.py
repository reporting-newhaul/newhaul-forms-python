# Generated migration for datasources app
# Updated: 2025-12-07

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='DataSource',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('name', models.CharField(help_text='Name of the data source', max_length=255)),
                ('description', models.TextField(blank=True, help_text='Description of what this data source provides')),
                ('type', models.CharField(choices=[('database', 'Database Query'), ('api', 'External API')], default='database', help_text='Type of data source', max_length=20)),
                ('is_active', models.BooleanField(default=True, help_text='Whether this data source is active')),
                ('db_table', models.CharField(blank=True, help_text='Database table or view name', max_length=255)),
                ('db_query', models.TextField(blank=True, help_text='Custom SQL query (use {parent_value} for cascading)')),
                ('value_column', models.CharField(blank=True, help_text='Column name for option value', max_length=255)),
                ('label_column', models.CharField(blank=True, help_text='Column name for option label', max_length=255)),
                ('parent_column', models.CharField(blank=True, help_text='Column name for parent filter (cascading dropdowns)', max_length=255)),
                ('order_column', models.CharField(blank=True, help_text='Column name for ordering results', max_length=255)),
                ('api_url', models.URLField(blank=True, help_text='API endpoint URL', max_length=500)),
                ('api_method', models.CharField(choices=[('GET', 'GET'), ('POST', 'POST')], default='GET', help_text='HTTP method', max_length=10)),
                ('api_headers', models.JSONField(blank=True, default=dict, help_text='Additional HTTP headers as JSON')),
                ('api_body', models.JSONField(blank=True, default=dict, help_text='Request body for POST requests')),
                ('auth_type', models.CharField(choices=[('none', 'No Authentication'), ('api_key', 'API Key'), ('bearer', 'Bearer Token'), ('basic', 'Basic Auth'), ('oauth2', 'OAuth 2.0')], default='none', help_text='Authentication type', max_length=20)),
                ('auth_config', models.JSONField(blank=True, default=dict, help_text='Authentication configuration (encrypted in production)')),
                ('response_path', models.CharField(blank=True, help_text='JSONPath to options array in response (e.g., "data.items")', max_length=255)),
                ('value_path', models.CharField(default='id', help_text='Path to value field in each item', max_length=255)),
                ('label_path', models.CharField(default='name', help_text='Path to label field in each item', max_length=255)),
                ('cache_ttl', models.PositiveIntegerField(default=300, help_text='Cache TTL in seconds (0 = no caching)')),
                ('last_cached', models.DateTimeField(blank=True, help_text='Last time the cache was refreshed', null=True)),
                ('cached_data', models.JSONField(blank=True, default=list, help_text='Cached response data')),
                ('owner', models.ForeignKey(help_text='Owner of this data source', on_delete=django.db.models.deletion.CASCADE, related_name='datasources', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'datasources',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='DataSourceLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('success', models.BooleanField(default=True, help_text='Whether the fetch was successful')),
                ('duration_ms', models.PositiveIntegerField(default=0, help_text='Fetch duration in milliseconds')),
                ('record_count', models.PositiveIntegerField(default=0, help_text='Number of records returned')),
                ('error_message', models.TextField(blank=True, help_text='Error message if fetch failed')),
                ('datasource', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='logs', to='datasources.datasource')),
            ],
            options={
                'db_table': 'datasource_logs',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='datasource',
            index=models.Index(fields=['owner', 'is_active'], name='datasources_owner_i_a12b3c_idx'),
        ),
        migrations.AddIndex(
            model_name='datasource',
            index=models.Index(fields=['type'], name='datasources_type_4d5e6f_idx'),
        ),
        migrations.AddIndex(
            model_name='datasourcelog',
            index=models.Index(fields=['datasource', '-created_at'], name='datasource__datasou_7g8h9i_idx'),
        ),
    ]

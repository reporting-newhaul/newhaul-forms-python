# Generated manually on 2026-01-11

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('settings', '0003_add_default_background_images'),
    ]

    operations = [
        migrations.CreateModel(
            name='Theme',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='When this record was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='When this record was last updated')),
                ('name', models.CharField(help_text='Theme display name', max_length=100, unique=True)),
                ('slug', models.SlugField(help_text='URL-friendly theme identifier', max_length=100, unique=True)),
                ('description', models.TextField(blank=True, help_text='Brief description of the theme')),
                ('colors', models.JSONField(default=dict, help_text='Color scheme as JSON object with color names and hex values')),
                ('is_active', models.BooleanField(default=True, help_text='Whether theme can be selected')),
                ('is_default', models.BooleanField(default=False, help_text='Default theme for new users')),
                ('is_system', models.BooleanField(default=False, help_text='System theme (cannot be deleted)')),
                ('font_family', models.CharField(default='Inter', help_text='Primary font family for the theme', max_length=255)),
                ('custom_css', models.TextField(blank=True, help_text='Additional custom CSS to inject (advanced users)')),
            ],
            options={
                'verbose_name': 'Theme',
                'verbose_name_plural': 'Themes',
                'db_table': 'themes',
                'ordering': ['-is_default', 'name'],
            },
        ),
    ]

# Generated manually on 2026-01-08

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('settings', '0002_add_email_defaults'),
    ]

    operations = [
        migrations.CreateModel(
            name='DefaultBackgroundImage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='When this record was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='When this record was last updated')),
                ('name', models.CharField(help_text='Display name for this background image', max_length=255)),
                ('image', models.ImageField(help_text='Background image file', upload_to='backgrounds/defaults/')),
                ('is_active', models.BooleanField(default=True, help_text='Whether this image is available for use')),
                ('sort_order', models.IntegerField(default=0, help_text='Display order (lower numbers appear first)')),
                ('uploaded_by', models.ForeignKey(help_text='Admin who uploaded this image', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='uploaded_backgrounds', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Default Background Image',
                'verbose_name_plural': 'Default Background Images',
                'db_table': 'default_background_images',
                'ordering': ['sort_order', 'name'],
            },
        ),
        migrations.AddIndex(
            model_name='defaultbackgroundimage',
            index=models.Index(fields=['is_active', 'sort_order'], name='default_bac_is_acti_9c7e9a_idx'),
        ),
    ]


# Generated manually on 2026-01-11
# Adds soft delete fields to Theme table

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('settings', '0006_add_soft_delete_to_background_images'),
    ]

    operations = [
        migrations.AddField(
            model_name='theme',
            name='is_deleted',
            field=models.BooleanField(
                default=False,
                db_index=True,
                help_text='Flag indicating if this record is soft-deleted'
            ),
        ),
        migrations.AddField(
            model_name='theme',
            name='deleted_at',
            field=models.DateTimeField(
                blank=True,
                null=True,
                help_text='Timestamp when this record was soft-deleted'
            ),
        ),
    ]

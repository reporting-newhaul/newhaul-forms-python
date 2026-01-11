# Generated manually on 2026-01-11
# Adds soft delete fields to DefaultBackgroundImage table

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('settings', '0005_add_default_themes'),
    ]

    operations = [
        migrations.AddField(
            model_name='defaultbackgroundimage',
            name='is_deleted',
            field=models.BooleanField(
                default=False,
                db_index=True,
                help_text='Flag indicating if this record is soft-deleted'
            ),
        ),
        migrations.AddField(
            model_name='defaultbackgroundimage',
            name='deleted_at',
            field=models.DateTimeField(
                blank=True,
                null=True,
                help_text='Timestamp when this record was soft-deleted'
            ),
        ),
    ]

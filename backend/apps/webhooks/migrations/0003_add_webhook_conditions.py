# Generated manually on 2026-01-15
# Description: Add conditional execution to webhooks

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('webhooks', '0002_rename_webhooks_form_id_abc123_idx_webhooks_form_id_a2e229_idx_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='webhook',
            name='execution_conditions',
            field=models.JSONField(blank=True, default=list, help_text='Conditions that must be met to trigger this webhook'),
        ),
        migrations.AddField(
            model_name='webhook',
            name='condition_logic',
            field=models.CharField(choices=[('AND', 'AND'), ('OR', 'OR')], default='AND', help_text='Logic operator for multiple conditions', max_length=10),
        ),
    ]

# Generated manually on 2026-01-15
# Description: Move execution conditions from DatabaseAction to FormDatabaseAction
# Rationale: Conditions are form-specific (each form has different fields)

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('database_actions', '0002_formdatabaseaction_field_mappings_and_more'),
    ]

    operations = [
        # Add execution conditions to FormDatabaseAction (form-specific)
        migrations.AddField(
            model_name='formdatabaseaction',
            name='execution_conditions',
            field=models.JSONField(blank=True, default=list, help_text='Form-specific conditions that must be met to execute this action'),
        ),
        migrations.AddField(
            model_name='formdatabaseaction',
            name='condition_logic',
            field=models.CharField(choices=[('AND', 'AND'), ('OR', 'OR')], default='AND', help_text='Logic operator for multiple conditions', max_length=10),
        ),
        
        # Remove execution conditions from DatabaseAction (should not be global)
        # NOTE: If you previously added these fields to DatabaseAction, uncomment to remove:
        # migrations.RemoveField(
        #     model_name='databaseaction',
        #     name='execution_conditions',
        # ),
        # migrations.RemoveField(
        #     model_name='databaseaction',
        #     name='condition_logic',
        # ),
    ]

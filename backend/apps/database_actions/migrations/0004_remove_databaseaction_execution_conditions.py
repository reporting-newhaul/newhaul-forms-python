# =============================================================================
# Migration: Remove orphaned execution_conditions/condition_logic from DatabaseAction
# Created: 2026-02-16
# Description: These columns were created in 0001_initial but removed from the
#   Django model when conditions were moved to FormDatabaseAction in 0003.
#   The 0003 migration had the RemoveField operations commented out, leaving
#   orphaned NOT NULL columns in the database_actions table that cause
#   IntegrityError on INSERT.
# =============================================================================

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('database_actions', '0003_move_conditions_to_form_assignment'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='databaseaction',
            name='execution_conditions',
        ),
        migrations.RemoveField(
            model_name='databaseaction',
            name='condition_logic',
        ),
    ]

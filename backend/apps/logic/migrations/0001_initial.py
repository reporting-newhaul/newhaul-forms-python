# Generated migration for logic app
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
            name='LogicRule',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('name', models.CharField(blank=True, help_text='Name/description of this rule', max_length=255)),
                ('is_active', models.BooleanField(default=True, help_text='Whether this rule is enabled')),
                ('priority', models.PositiveIntegerField(default=0, help_text='Evaluation order (lower = first)')),
                ('combinator', models.CharField(choices=[('and', 'All conditions must be true (AND)'), ('or', 'Any condition must be true (OR)')], default='and', help_text='How to combine multiple conditions', max_length=10)),
                ('conditions', models.JSONField(default=list, help_text='Array of condition objects')),
                ('action', models.CharField(choices=[('show', 'Show'), ('hide', 'Hide'), ('require', 'Make Required'), ('unrequire', 'Make Optional'), ('jump_to', 'Jump to Section'), ('skip', 'Skip Question'), ('set_value', 'Set Value')], help_text='Action to perform when conditions are met', max_length=20)),
                ('action_value', models.JSONField(blank=True, default=dict, help_text='Additional value for the action')),
                ('form', models.ForeignKey(help_text='Form this rule belongs to', on_delete=django.db.models.deletion.CASCADE, related_name='logic_rules', to='forms.form')),
                ('target_question', models.ForeignKey(blank=True, help_text='Question affected by this rule', null=True, on_delete=django.db.models.deletion.CASCADE, related_name='logic_rules_targeted', to='forms.question')),
                ('target_section', models.ForeignKey(blank=True, help_text='Section to jump to (for jump_to action)', null=True, on_delete=django.db.models.deletion.CASCADE, related_name='logic_rules_targeted', to='forms.formsection')),
            ],
            options={
                'db_table': 'logic_rules',
                'ordering': ['form', 'priority'],
            },
        ),
        migrations.AddIndex(
            model_name='logicrule',
            index=models.Index(fields=['form', 'is_active'], name='logic_rules_form_id_1a2b3c_idx'),
        ),
        migrations.AddIndex(
            model_name='logicrule',
            index=models.Index(fields=['target_question'], name='logic_rules_target__4d5e6f_idx'),
        ),
    ]

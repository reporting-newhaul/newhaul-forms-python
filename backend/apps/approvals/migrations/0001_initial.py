# Generated migration for approvals app
# Updated: 2025-12-07

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('forms', '0001_initial'),
        ('responses', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='ApprovalWorkflow',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('name', models.CharField(blank=True, help_text='Workflow name', max_length=255)),
                ('is_active', models.BooleanField(default=True, help_text='Whether workflow is enabled')),
                ('require_all_steps', models.BooleanField(default=True, help_text='All steps must be completed in order')),
                ('allow_self_approval', models.BooleanField(default=False, help_text='Allow submitter to approve their own submission')),
                ('notify_on_submit', models.BooleanField(default=True, help_text='Send email when submission enters workflow')),
                ('notify_on_complete', models.BooleanField(default=True, help_text='Send email when workflow completes')),
                ('form', models.OneToOneField(help_text='Form this workflow belongs to', on_delete=django.db.models.deletion.CASCADE, related_name='approval_workflow', to='forms.form')),
            ],
            options={
                'verbose_name': 'Approval Workflow',
                'verbose_name_plural': 'Approval Workflows',
                'db_table': 'approval_workflows',
            },
        ),
        migrations.CreateModel(
            name='ApprovalStep',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('order', models.PositiveIntegerField(default=1, help_text='Step order (1-based)')),
                ('name', models.CharField(help_text='Step name', max_length=255)),
                ('description', models.TextField(blank=True, help_text='Instructions for approvers')),
                ('approver_type', models.CharField(choices=[('user', 'Specific User'), ('role', 'Role-based'), ('form_owner', 'Form Owner'), ('manager', "Submitter's Manager")], default='user', help_text='How approvers are determined', max_length=20)),
                ('approvers', models.JSONField(blank=True, default=list, help_text='List of approver user IDs (for user type)')),
                ('role', models.CharField(blank=True, help_text='Role name for role-based approval', max_length=50)),
                ('timeout_hours', models.PositiveIntegerField(default=0, help_text='Hours before auto-escalation (0 = no timeout)')),
                ('can_reject', models.BooleanField(default=True, help_text='Whether this step can reject')),
                ('rejection_returns_to', models.PositiveIntegerField(blank=True, help_text='Step number to return to on rejection (null = cancel workflow)', null=True)),
                ('require_comment', models.BooleanField(default=False, help_text='Require comment when approving/rejecting')),
                ('workflow', models.ForeignKey(help_text='Parent workflow', on_delete=django.db.models.deletion.CASCADE, related_name='steps', to='approvals.approvalworkflow')),
            ],
            options={
                'db_table': 'approval_steps',
                'ordering': ['workflow', 'order'],
                'unique_together': {('workflow', 'order')},
            },
        ),
        migrations.CreateModel(
            name='ApprovalRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('current_step', models.PositiveIntegerField(default=1, help_text='Current step number')),
                ('status', models.CharField(choices=[('pending', 'Pending'), ('approved', 'Approved'), ('rejected', 'Rejected'), ('escalated', 'Escalated'), ('cancelled', 'Cancelled')], default='pending', help_text='Overall approval status', max_length=20)),
                ('started_at', models.DateTimeField(auto_now_add=True, help_text='When approval started')),
                ('completed_at', models.DateTimeField(blank=True, help_text='When approval completed', null=True)),
                ('final_comment', models.TextField(blank=True, help_text='Comment from final decision')),
                ('final_approver', models.ForeignKey(blank=True, help_text='User who made final decision', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='final_approvals', to=settings.AUTH_USER_MODEL)),
                ('response', models.OneToOneField(help_text='Form response being approved', on_delete=django.db.models.deletion.CASCADE, related_name='approval_request', to='responses.formresponse')),
                ('workflow', models.ForeignKey(help_text='Workflow being used', on_delete=django.db.models.deletion.CASCADE, related_name='requests', to='approvals.approvalworkflow')),
            ],
            options={
                'db_table': 'approval_requests',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='StepAction',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('status', models.CharField(choices=[('pending', 'Pending'), ('approved', 'Approved'), ('rejected', 'Rejected'), ('escalated', 'Escalated'), ('cancelled', 'Cancelled')], default='pending', help_text='Action status', max_length=20)),
                ('comment', models.TextField(blank=True, help_text='Approver comment')),
                ('acted_at', models.DateTimeField(blank=True, help_text='When action was taken', null=True)),
                ('approval_request', models.ForeignKey(help_text='Parent approval request', on_delete=django.db.models.deletion.CASCADE, related_name='step_actions', to='approvals.approvalrequest')),
                ('approver', models.ForeignKey(blank=True, help_text='User who took action', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='approval_actions', to=settings.AUTH_USER_MODEL)),
                ('step', models.ForeignKey(help_text='Step this action is for', on_delete=django.db.models.deletion.CASCADE, related_name='actions', to='approvals.approvalstep')),
            ],
            options={
                'verbose_name_plural': 'Step Actions',
                'db_table': 'approval_step_actions',
                'ordering': ['approval_request', 'step__order', '-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='approvalrequest',
            index=models.Index(fields=['status', 'current_step'], name='approval_re_status_1a2b3c_idx'),
        ),
        migrations.AddIndex(
            model_name='approvalrequest',
            index=models.Index(fields=['workflow', 'status'], name='approval_re_workflo_4d5e6f_idx'),
        ),
    ]

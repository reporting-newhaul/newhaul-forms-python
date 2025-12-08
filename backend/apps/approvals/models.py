# =============================================================================
# Form Builder - Approval Workflow Models
# Updated: 2025-12-07
# Description: Multi-step approval workflows for form responses
# =============================================================================
"""
Approval workflow models.

Supports:
- Multi-step sequential approval chains
- Configurable approvers per step (user or role-based)
- Auto-escalation after timeout
- Approval/rejection with comments
- Email notifications at each step
"""

from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel


class ApprovalStatus(models.TextChoices):
    """Status of an approval request."""
    PENDING = 'pending', 'Pending'
    APPROVED = 'approved', 'Approved'
    REJECTED = 'rejected', 'Rejected'
    ESCALATED = 'escalated', 'Escalated'
    CANCELLED = 'cancelled', 'Cancelled'


class ApproverType(models.TextChoices):
    """Type of approver assignment."""
    USER = 'user', 'Specific User'
    ROLE = 'role', 'Role-based'
    FORM_OWNER = 'form_owner', 'Form Owner'
    MANAGER = 'manager', 'Submitter\'s Manager'


class ApprovalWorkflow(TimeStampedModel):
    """
    Approval workflow configuration for a form.
    
    Attributes:
        form: The form this workflow belongs to
        name: Workflow name/description
        is_active: Whether workflow is enabled
        require_all_steps: Must complete all steps in order
        allow_self_approval: Can submitter approve their own submission
        notify_on_submit: Send email when submission enters workflow
        notify_on_complete: Send email when workflow completes
    """
    
    form = models.OneToOneField(
        'forms.Form',
        on_delete=models.CASCADE,
        related_name='approval_workflow',
        help_text='Form this workflow belongs to'
    )
    name = models.CharField(
        max_length=255,
        blank=True,
        help_text='Workflow name'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether workflow is enabled'
    )
    require_all_steps = models.BooleanField(
        default=True,
        help_text='All steps must be completed in order'
    )
    allow_self_approval = models.BooleanField(
        default=False,
        help_text='Allow submitter to approve their own submission'
    )
    notify_on_submit = models.BooleanField(
        default=True,
        help_text='Send email when submission enters workflow'
    )
    notify_on_complete = models.BooleanField(
        default=True,
        help_text='Send email when workflow completes'
    )
    
    class Meta:
        db_table = 'approval_workflows'
        verbose_name = 'Approval Workflow'
        verbose_name_plural = 'Approval Workflows'
    
    def __str__(self):
        return f"{self.form.title} - {self.name or 'Approval Workflow'}"
    
    @property
    def step_count(self):
        return self.steps.count()


class ApprovalStep(TimeStampedModel):
    """
    A single step in an approval workflow.
    
    Attributes:
        workflow: Parent workflow
        order: Step order (1-based)
        name: Step name
        approver_type: How approvers are determined
        approvers: List of user IDs (for user type)
        role: Role name (for role type)
        timeout_hours: Hours before auto-escalation (0 = no timeout)
        can_reject: Whether this step can reject
        rejection_returns_to: Step to return to on rejection (null = cancel)
    """
    
    workflow = models.ForeignKey(
        ApprovalWorkflow,
        on_delete=models.CASCADE,
        related_name='steps',
        help_text='Parent workflow'
    )
    order = models.PositiveIntegerField(
        default=1,
        help_text='Step order (1-based)'
    )
    name = models.CharField(
        max_length=255,
        help_text='Step name'
    )
    description = models.TextField(
        blank=True,
        help_text='Instructions for approvers'
    )
    approver_type = models.CharField(
        max_length=20,
        choices=ApproverType.choices,
        default=ApproverType.USER,
        help_text='How approvers are determined'
    )
    approvers = models.JSONField(
        default=list,
        blank=True,
        help_text='List of approver user IDs (for user type)'
    )
    role = models.CharField(
        max_length=50,
        blank=True,
        help_text='Role name for role-based approval'
    )
    timeout_hours = models.PositiveIntegerField(
        default=0,
        help_text='Hours before auto-escalation (0 = no timeout)'
    )
    can_reject = models.BooleanField(
        default=True,
        help_text='Whether this step can reject'
    )
    rejection_returns_to = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='Step number to return to on rejection (null = cancel workflow)'
    )
    require_comment = models.BooleanField(
        default=False,
        help_text='Require comment when approving/rejecting'
    )
    
    class Meta:
        db_table = 'approval_steps'
        ordering = ['workflow', 'order']
        unique_together = [['workflow', 'order']]
    
    def __str__(self):
        return f"{self.workflow.form.title} - Step {self.order}: {self.name}"
    
    def get_approvers(self, response=None):
        """
        Get list of users who can approve this step.
        
        Args:
            response: FormResponse instance (for context)
            
        Returns:
            QuerySet of User objects
        """
        from apps.users.models import User
        
        if self.approver_type == ApproverType.USER:
            return User.objects.filter(id__in=self.approvers, is_active=True)
        
        elif self.approver_type == ApproverType.ROLE:
            return User.objects.filter(role=self.role, is_active=True)
        
        elif self.approver_type == ApproverType.FORM_OWNER:
            if self.workflow.form.owner:
                return User.objects.filter(id=self.workflow.form.owner_id)
            return User.objects.none()
        
        elif self.approver_type == ApproverType.MANAGER:
            # Would need manager field on User model
            # For now, return form owner as fallback
            if response and response.respondent and hasattr(response.respondent, 'manager'):
                return User.objects.filter(id=response.respondent.manager_id)
            return User.objects.none()
        
        return User.objects.none()


class ApprovalRequest(TimeStampedModel):
    """
    An approval request for a specific form response.
    
    Tracks the overall status of approval for a submission.
    
    Attributes:
        response: The form response being approved
        workflow: The workflow being used
        current_step: Current step in the workflow
        status: Overall approval status
        started_at: When approval process started
        completed_at: When approval process completed
        final_approver: User who made final decision
        final_comment: Comment from final decision
    """
    
    response = models.OneToOneField(
        'responses.FormResponse',
        on_delete=models.CASCADE,
        related_name='approval_request',
        help_text='Form response being approved'
    )
    workflow = models.ForeignKey(
        ApprovalWorkflow,
        on_delete=models.CASCADE,
        related_name='requests',
        help_text='Workflow being used'
    )
    current_step = models.PositiveIntegerField(
        default=1,
        help_text='Current step number'
    )
    status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        help_text='Overall approval status'
    )
    started_at = models.DateTimeField(
        auto_now_add=True,
        help_text='When approval started'
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When approval completed'
    )
    final_approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='final_approvals',
        help_text='User who made final decision'
    )
    final_comment = models.TextField(
        blank=True,
        help_text='Comment from final decision'
    )
    
    class Meta:
        db_table = 'approval_requests'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'current_step']),
            models.Index(fields=['workflow', 'status']),
        ]
    
    def __str__(self):
        return f"Approval for {self.response} - {self.status}"
    
    @property
    def current_step_obj(self):
        """Get current ApprovalStep object."""
        return self.workflow.steps.filter(order=self.current_step).first()
    
    @property
    def is_pending(self):
        return self.status == ApprovalStatus.PENDING
    
    @property
    def is_complete(self):
        return self.status in [ApprovalStatus.APPROVED, ApprovalStatus.REJECTED, ApprovalStatus.CANCELLED]
    
    def advance_to_next_step(self):
        """Advance to the next step in the workflow."""
        next_step = self.workflow.steps.filter(order__gt=self.current_step).order_by('order').first()
        
        if next_step:
            self.current_step = next_step.order
            self.save(update_fields=['current_step', 'updated_at'])
            
            # Create step action for new step
            StepAction.objects.create(
                approval_request=self,
                step=next_step,
                status=ApprovalStatus.PENDING
            )
            
            # Send notification to new approvers
            self._notify_approvers(next_step)
            
            return True
        else:
            # All steps complete - mark as approved
            self.status = ApprovalStatus.APPROVED
            self.completed_at = timezone.now()
            self.save(update_fields=['status', 'completed_at', 'updated_at'])
            
            # Send completion notification
            self._notify_completion()
            
            return False
    
    def reject(self, user, comment=''):
        """Reject the approval request."""
        current_step = self.current_step_obj
        
        if current_step and current_step.rejection_returns_to:
            # Return to earlier step
            self.current_step = current_step.rejection_returns_to
            self.save(update_fields=['current_step', 'updated_at'])
        else:
            # Cancel the workflow
            self.status = ApprovalStatus.REJECTED
            self.completed_at = timezone.now()
            self.final_approver = user
            self.final_comment = comment
            self.save()
        
        self._notify_rejection(user, comment)
    
    def cancel(self, user=None, comment=''):
        """Cancel the approval request."""
        self.status = ApprovalStatus.CANCELLED
        self.completed_at = timezone.now()
        if user:
            self.final_approver = user
        self.final_comment = comment
        self.save()
    
    def _notify_approvers(self, step):
        """Send notification to approvers for a step."""
        from apps.core.email import send_template_email
        
        approvers = step.get_approvers(self.response)
        for approver in approvers:
            if approver.email:
                send_template_email(
                    to=approver.email,
                    template='emails/approval_requested.html',
                    context={
                        'approval': self,
                        'step': step,
                        'approver': approver,
                        'response': self.response,
                        'form': self.workflow.form
                    },
                    subject=f"Approval Required: {self.workflow.form.title}"
                )
    
    def _notify_completion(self):
        """Send notification when workflow completes."""
        from apps.core.email import send_template_email
        
        if not self.workflow.notify_on_complete:
            return
        
        # Notify form owner
        if self.workflow.form.owner and self.workflow.form.owner.email:
            send_template_email(
                to=self.workflow.form.owner.email,
                template='emails/approval_complete.html',
                context={
                    'approval': self,
                    'response': self.response,
                    'form': self.workflow.form,
                    'status': self.status
                },
                subject=f"Approval Complete: {self.workflow.form.title}"
            )
        
        # Notify respondent if authenticated
        if self.response.respondent and self.response.respondent.email:
            send_template_email(
                to=self.response.respondent.email,
                template='emails/submission_approved.html',
                context={
                    'approval': self,
                    'response': self.response,
                    'form': self.workflow.form
                },
                subject=f"Your submission has been approved: {self.workflow.form.title}"
            )
    
    def _notify_rejection(self, rejector, comment):
        """Send notification when submission is rejected."""
        from apps.core.email import send_template_email
        
        # Notify respondent if authenticated
        if self.response.respondent and self.response.respondent.email:
            send_template_email(
                to=self.response.respondent.email,
                template='emails/submission_rejected.html',
                context={
                    'approval': self,
                    'response': self.response,
                    'form': self.workflow.form,
                    'rejector': rejector,
                    'comment': comment
                },
                subject=f"Your submission requires revision: {self.workflow.form.title}"
            )


class StepAction(TimeStampedModel):
    """
    Record of an action taken on an approval step.
    
    Attributes:
        approval_request: Parent approval request
        step: The step this action is for
        approver: User who took action
        status: Action status (approved/rejected)
        comment: Optional comment
        acted_at: When action was taken
    """
    
    approval_request = models.ForeignKey(
        ApprovalRequest,
        on_delete=models.CASCADE,
        related_name='step_actions',
        help_text='Parent approval request'
    )
    step = models.ForeignKey(
        ApprovalStep,
        on_delete=models.CASCADE,
        related_name='actions',
        help_text='Step this action is for'
    )
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approval_actions',
        help_text='User who took action'
    )
    status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        help_text='Action status'
    )
    comment = models.TextField(
        blank=True,
        help_text='Approver comment'
    )
    acted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When action was taken'
    )
    
    class Meta:
        db_table = 'approval_step_actions'
        ordering = ['approval_request', 'step__order', '-created_at']
    
    def __str__(self):
        return f"{self.step.name} - {self.status}"
    
    def approve(self, user, comment=''):
        """Approve this step."""
        self.approver = user
        self.status = ApprovalStatus.APPROVED
        self.comment = comment
        self.acted_at = timezone.now()
        self.save()
        
        # Advance to next step
        self.approval_request.advance_to_next_step()
    
    def reject(self, user, comment=''):
        """Reject this step."""
        self.approver = user
        self.status = ApprovalStatus.REJECTED
        self.comment = comment
        self.acted_at = timezone.now()
        self.save()
        
        # Handle rejection at request level
        self.approval_request.reject(user, comment)


def create_approval_request(response) -> ApprovalRequest:
    """
    Create an approval request for a form response.
    
    Args:
        response: FormResponse instance
        
    Returns:
        ApprovalRequest instance or None if no workflow
    """
    try:
        workflow = response.form.approval_workflow
        if not workflow or not workflow.is_active:
            return None
    except ApprovalWorkflow.DoesNotExist:
        return None
    
    # Check if request already exists
    if hasattr(response, 'approval_request'):
        return response.approval_request
    
    # Create request
    request = ApprovalRequest.objects.create(
        response=response,
        workflow=workflow,
        current_step=1
    )
    
    # Create first step action
    first_step = workflow.steps.filter(order=1).first()
    if first_step:
        StepAction.objects.create(
            approval_request=request,
            step=first_step,
            status=ApprovalStatus.PENDING
        )
        
        # Notify first approvers
        request._notify_approvers(first_step)
    
    return request

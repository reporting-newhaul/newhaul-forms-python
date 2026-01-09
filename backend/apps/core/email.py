# =============================================================================
# Form Builder - Email Service
# Updated: 2025-12-29
# Description: Abstract email provider interface with SMTP support
# Changes: Added CC and BCC support for proper email recipient handling
# =============================================================================
"""
Email service abstraction layer.

Supports:
- SMTP (default)
- Django's built-in email backend
- Future: SendGrid, Mailgun, SES integrations

Usage:
    from apps.core.email import send_email, send_template_email
    
    # Simple email
    send_email(
        to='user@example.com',
        subject='Welcome',
        body='Hello!'
    )
    
    # Template email
    send_template_email(
        to='user@example.com',
        template='emails/welcome.html',
        context={'name': 'John'}
    )
"""

import logging
from typing import List, Optional, Dict, Any
from django.conf import settings
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)


class EmailService:
    """
    Abstract email service with provider abstraction.
    
    Configured via settings:
        EMAIL_BACKEND - Django email backend
        EMAIL_HOST, EMAIL_PORT, etc. - SMTP settings
        DEFAULT_FROM_EMAIL - Default sender
    """
    
    def __init__(self):
        self.default_from = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@formbuilder.local')
    
    def send(
        self,
        to: List[str],
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        from_email: Optional[str] = None,
        reply_to: Optional[List[str]] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        attachments: Optional[List[tuple]] = None,
        fail_silently: bool = False
    ) -> bool:
        """
        Send an email.
        
        Args:
            to: List of recipient email addresses
            subject: Email subject
            body: Plain text body
            html_body: Optional HTML body
            from_email: Sender email (defaults to DEFAULT_FROM_EMAIL)
            reply_to: Optional reply-to addresses
            cc: Optional CC addresses
            bcc: Optional BCC addresses
            attachments: List of (filename, content, mimetype) tuples
            fail_silently: Whether to suppress exceptions
            
        Returns:
            True if email was sent successfully
        """
        try:
            # Normalize recipient lists
            to_list = to if isinstance(to, list) else [to]
            cc_list = cc if cc else []
            bcc_list = bcc if bcc else []
            
            if html_body:
                msg = EmailMultiAlternatives(
                    subject=subject,
                    body=body,
                    from_email=from_email or self.default_from,
                    to=to_list,
                    cc=cc_list,
                    bcc=bcc_list,
                    reply_to=reply_to
                )
                msg.attach_alternative(html_body, 'text/html')
                
                if attachments:
                    for filename, content, mimetype in attachments:
                        msg.attach(filename, content, mimetype)
                
                msg.send(fail_silently=fail_silently)
            else:
                # For plain text emails, use EmailMultiAlternatives to support CC/BCC
                msg = EmailMultiAlternatives(
                    subject=subject,
                    body=body,
                    from_email=from_email or self.default_from,
                    to=to_list,
                    cc=cc_list,
                    bcc=bcc_list,
                    reply_to=reply_to
                )
                msg.send(fail_silently=fail_silently)
            
            logger.info(f"Email sent to {to}, cc={cc_list}, bcc={bcc_list}: {subject}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {to}: {e}")
            if not fail_silently:
                raise
            return False
    
    def send_template(
        self,
        to: List[str],
        template: str,
        context: Dict[str, Any],
        subject: str,
        from_email: Optional[str] = None,
        **kwargs
    ) -> bool:
        """
        Send a templated email.
        
        Args:
            to: List of recipient email addresses
            template: Path to HTML template
            context: Template context dict
            subject: Email subject
            from_email: Optional sender email
            **kwargs: Additional arguments passed to send()
            
        Returns:
            True if email was sent successfully
        """
        try:
            html_body = render_to_string(template, context)
            text_body = strip_tags(html_body)
            
            return self.send(
                to=to,
                subject=subject,
                body=text_body,
                html_body=html_body,
                from_email=from_email,
                **kwargs
            )
        except Exception as e:
            logger.error(f"Failed to render template email: {e}")
            return False


# Singleton instance
_email_service = None


def get_email_service() -> EmailService:
    """Get the email service singleton."""
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service


def send_email(
    to: str | List[str],
    subject: str,
    body: str,
    html_body: Optional[str] = None,
    **kwargs
) -> bool:
    """
    Convenience function to send an email.
    
    Args:
        to: Recipient email(s)
        subject: Email subject
        body: Plain text body
        html_body: Optional HTML body
        **kwargs: Additional arguments
        
    Returns:
        True if sent successfully
    """
    service = get_email_service()
    recipients = [to] if isinstance(to, str) else to
    return service.send(to=recipients, subject=subject, body=body, html_body=html_body, **kwargs)


def send_template_email(
    to: str | List[str],
    template: str,
    context: Dict[str, Any],
    subject: str,
    **kwargs
) -> bool:
    """
    Convenience function to send a templated email.
    
    Args:
        to: Recipient email(s)
        template: Template path
        context: Template context
        subject: Email subject
        **kwargs: Additional arguments
        
    Returns:
        True if sent successfully
    """
    service = get_email_service()
    recipients = [to] if isinstance(to, str) else to
    return service.send_template(to=recipients, template=template, context=context, subject=subject, **kwargs)


# =============================================================================
# Form-specific email functions
# =============================================================================

def send_submission_notification(form, response) -> bool:
    """
    Send notification to form owner when a new response is submitted.
    
    Args:
        form: Form instance
        response: FormResponse instance
        
    Returns:
        True if sent successfully
    """
    if not form.owner or not form.owner.email:
        return False
    
    context = {
        'form': form,
        'response': response,
        'view_url': f"{settings.SITE_URL}/forms/{form.id}/responses/{response.id}/"
    }
    
    return send_template_email(
        to=form.owner.email,
        template='emails/submission_notification.html',
        context=context,
        subject=f"New response to: {form.title}"
    )


def send_respondent_confirmation(form, response, email: str) -> bool:
    """
    Send confirmation email to respondent after submission.
    
    Args:
        form: Form instance
        response: FormResponse instance
        email: Respondent's email address
        
    Returns:
        True if sent successfully
    """
    if not email:
        return False
    
    context = {
        'form': form,
        'response': response,
        'submitted_at': response.submitted_at
    }
    
    return send_template_email(
        to=email,
        template='emails/respondent_confirmation.html',
        context=context,
        subject=f"Your submission to: {form.title}"
    )


def send_admin_alert(subject: str, message: str, admins: Optional[List[str]] = None) -> bool:
    """
    Send alert email to admins.
    
    Args:
        subject: Alert subject
        message: Alert message
        admins: Optional list of admin emails (defaults to settings.ADMINS)
        
    Returns:
        True if sent successfully
    """
    if admins is None:
        admins = [email for name, email in getattr(settings, 'ADMINS', [])]
    
    if not admins:
        logger.warning("No admin emails configured for alert")
        return False
    
    return send_email(
        to=admins,
        subject=f"[Form Builder Alert] {subject}",
        body=message
    )

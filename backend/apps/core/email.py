# =============================================================================
# Form Builder - Email Service
# Updated: 2026-02-10
# Description: Abstract email provider interface with SMTP support
# Changes:
# - Added SMTP connection reuse support for batch sending (2026-02-10)
#   * EmailService.send() accepts optional connection parameter
#   * Added get_smtp_connection() helper for explicit connection management
#   * Reduces SMTP handshakes when sending multiple notifications per submission
# - Added retry with exponential backoff for transient SMTP errors (2026-02-10)
#   * send() retries up to EMAIL_SEND_MAX_RETRIES times on 4xx SMTP errors
#   * Exponential backoff: 2s, 4s, 8s between retries
#   * Only retries transient errors (4xx), not permanent failures (5xx)
# - Added CC and BCC support for proper email recipient handling (2025-12-29)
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
import smtplib
import time
from typing import List, Optional, Dict, Any
from django.conf import settings
from django.core.mail import send_mail, EmailMultiAlternatives, get_connection
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)

# Retry settings for transient SMTP errors (4xx codes)
EMAIL_SEND_MAX_RETRIES = 3
EMAIL_SEND_RETRY_BASE_DELAY = 2  # seconds, doubles each retry (2s, 4s, 8s)

# SMTP error codes considered transient (worth retrying)
TRANSIENT_SMTP_CODES = range(400, 500)


def _is_transient_smtp_error(exc: Exception) -> bool:
    """
    Check if an SMTP exception is a transient (retryable) error.
    
    Transient errors have 4xx codes and indicate temporary server issues
    like throttling, temporary mailbox unavailability, or connection limits.
    
    @param exc: The exception to check
    @return: True if the error is transient and worth retrying
    """
    if isinstance(exc, smtplib.SMTPResponseException):
        is_transient = exc.smtp_code in TRANSIENT_SMTP_CODES
        logger.debug(
            f"[SMTP-CLASSIFY] SMTPResponseException code={exc.smtp_code}, "
            f"transient={is_transient}, type={type(exc).__name__}"
        )
        return is_transient
    if isinstance(exc, smtplib.SMTPServerDisconnected):
        logger.debug(f"[SMTP-CLASSIFY] SMTPServerDisconnected (transient=True): {exc}")
        return True  # Server dropped connection, worth retrying
    # Check for connection-related OS errors (timeout, reset, etc.)
    if isinstance(exc, (ConnectionError, OSError, TimeoutError)):
        logger.debug(f"[SMTP-CLASSIFY] Connection/OS error (transient=True): {type(exc).__name__}: {exc}")
        return True
    logger.debug(f"[SMTP-CLASSIFY] Non-transient error: {type(exc).__name__}: {exc}")
    return False


def get_smtp_connection():
    """
    Get a reusable SMTP connection using Django's email backend settings.
    
    Use as a context manager or call .close() when done:
        connection = get_smtp_connection()
        connection.open()
        ...send emails with connection=connection...
        connection.close()
    
    @return: Django email backend connection instance
    """
    backend = getattr(settings, 'EMAIL_BACKEND', 'django.core.mail.backends.smtp.EmailBackend')
    host = getattr(settings, 'EMAIL_HOST', 'unknown')
    port = getattr(settings, 'EMAIL_PORT', 'unknown')
    timeout = getattr(settings, 'EMAIL_TIMEOUT', None)
    use_tls = getattr(settings, 'EMAIL_USE_TLS', False)
    logger.info(
        f"[SMTP-CONN] Creating connection: backend={backend}, "
        f"host={host}:{port}, tls={use_tls}, timeout={timeout}s"
    )
    return get_connection(
        backend=backend,
        fail_silently=False,
    )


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
        fail_silently: bool = False,
        connection=None
    ) -> bool:
        """
        Send an email with automatic retry for transient SMTP errors.
        
        Retries up to EMAIL_SEND_MAX_RETRIES times with exponential backoff
        for transient (4xx) SMTP errors. Permanent (5xx) errors fail immediately.
        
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
            connection: Optional reusable SMTP connection (from get_smtp_connection())
            
        Returns:
            True if email was sent successfully
        """
        # Normalize recipient lists
        to_list = to if isinstance(to, list) else [to]
        cc_list = cc if cc else []
        bcc_list = bcc if bcc else []
        
        # Build the message object once
        msg = EmailMultiAlternatives(
            subject=subject,
            body=body,
            from_email=from_email or self.default_from,
            to=to_list,
            cc=cc_list,
            bcc=bcc_list,
            reply_to=reply_to,
            connection=connection
        )
        
        if html_body:
            msg.attach_alternative(html_body, 'text/html')
        
        if attachments:
            for filename, content, mimetype in attachments:
                msg.attach(filename, content, mimetype)
        
        # Retry loop for transient SMTP errors
        max_attempts = EMAIL_SEND_MAX_RETRIES + 1
        using_shared = connection is not None
        logger.debug(
            f"[SMTP-SEND] Starting send: to={to_list}, subject='{subject}', "
            f"from={from_email or self.default_from}, cc={cc_list}, bcc={bcc_list}, "
            f"shared_connection={using_shared}, max_attempts={max_attempts}, "
            f"attachments={len(attachments) if attachments else 0}"
        )
        
        last_exception = None
        for attempt in range(max_attempts):
            try:
                send_start = time.time()
                msg.send(fail_silently=False)
                send_elapsed = (time.time() - send_start) * 1000
                
                if attempt > 0:
                    logger.info(
                        f"[SMTP-SEND] Email sent to {to} on retry attempt {attempt} "
                        f"in {send_elapsed:.0f}ms: {subject}"
                    )
                else:
                    logger.info(
                        f"[SMTP-SEND] Email sent to {to}, cc={cc_list}, bcc={bcc_list} "
                        f"in {send_elapsed:.0f}ms: {subject}"
                    )
                return True
                
            except Exception as e:
                send_elapsed = (time.time() - send_start) * 1000
                last_exception = e
                is_transient = _is_transient_smtp_error(e)
                
                logger.warning(
                    f"[SMTP-SEND] Attempt {attempt + 1}/{max_attempts} failed after {send_elapsed:.0f}ms: "
                    f"type={type(e).__name__}, transient={is_transient}, "
                    f"to={to}, subject='{subject}', error={e}"
                )
                
                # Check if this is a transient error worth retrying
                if attempt < EMAIL_SEND_MAX_RETRIES and is_transient:
                    delay = EMAIL_SEND_RETRY_BASE_DELAY * (2 ** attempt)
                    logger.info(
                        f"[SMTP-RETRY] Will retry in {delay}s "
                        f"(attempt {attempt + 2}/{max_attempts})"
                    )
                    time.sleep(delay)
                    
                    # If using a shared connection, it may be broken after a transient error.
                    # Clear the message's connection ref so Django opens a fresh one for retry.
                    if connection:
                        logger.debug("[SMTP-RETRY] Attempting to recycle shared SMTP connection")
                        try:
                            connection.close()
                            logger.debug("[SMTP-RETRY] Closed broken shared connection")
                        except Exception as close_err:
                            logger.debug(f"[SMTP-RETRY] Close failed (expected): {close_err}")
                        try:
                            connection.open()
                            logger.info("[SMTP-RETRY] Reopened shared SMTP connection successfully")
                        except Exception as conn_err:
                            logger.warning(
                                f"[SMTP-RETRY] Failed to reopen shared connection, "
                                f"falling back to per-send connection: {conn_err}"
                            )
                            msg.connection = None  # Fall back to per-send connection
                    continue
                
                # Not transient or out of retries — fail
                if not is_transient:
                    logger.error(
                        f"[SMTP-FAIL] Permanent error sending to {to}, no retry: "
                        f"{type(e).__name__}: {e}"
                    )
                else:
                    logger.error(
                        f"[SMTP-FAIL] All {max_attempts} attempts exhausted sending to {to}: "
                        f"{type(e).__name__}: {e}"
                    )
                
                if not fail_silently:
                    raise
                return False
        
        # Should not reach here, but safety net
        logger.error(f"[SMTP-FAIL] Unexpected exit from retry loop for {to}")
        if last_exception and not fail_silently:
            raise last_exception
        return False
    
    def send_template(
        self,
        to: List[str],
        template: str,
        context: Dict[str, Any],
        subject: str,
        from_email: Optional[str] = None,
        connection=None,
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
            connection: Optional reusable SMTP connection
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
                connection=connection,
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
    connection=None,
    **kwargs
) -> bool:
    """
    Convenience function to send an email.
    
    Args:
        to: Recipient email(s)
        subject: Email subject
        body: Plain text body
        html_body: Optional HTML body
        connection: Optional reusable SMTP connection (from get_smtp_connection())
        **kwargs: Additional arguments
        
    Returns:
        True if sent successfully
    """
    service = get_email_service()
    recipients = [to] if isinstance(to, str) else to
    return service.send(to=recipients, subject=subject, body=body, html_body=html_body, connection=connection, **kwargs)


def send_template_email(
    to: str | List[str],
    template: str,
    context: Dict[str, Any],
    subject: str,
    connection=None,
    **kwargs
) -> bool:
    """
    Convenience function to send a templated email.
    
    Args:
        to: Recipient email(s)
        template: Template path
        context: Template context
        subject: Email subject
        connection: Optional reusable SMTP connection (from get_smtp_connection())
        **kwargs: Additional arguments
        
    Returns:
        True if sent successfully
    """
    service = get_email_service()
    recipients = [to] if isinstance(to, str) else to
    return service.send_template(to=recipients, template=template, context=context, subject=subject, connection=connection, **kwargs)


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

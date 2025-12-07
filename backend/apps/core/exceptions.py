# =============================================================================
# Form Builder - Custom Exception Handling
# Created: 2025-12-07
# Description: Custom exceptions and exception handler for consistent API responses
# =============================================================================
"""
Custom exceptions and exception handler for the Form Builder API.

Provides consistent error response format across all endpoints.
"""

import logging
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class FormBuilderAPIException(APIException):
    """
    Base exception for Form Builder API errors.
    
    All custom exceptions should inherit from this class.
    """
    
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = 'An unexpected error occurred.'
    default_code = 'error'
    
    def __init__(self, detail=None, code=None, status_code=None):
        """
        Initialize the exception.
        
        @param detail: Error message or dict of field errors.
        @param code: Error code string.
        @param status_code: HTTP status code.
        """
        if status_code is not None:
            self.status_code = status_code
        super().__init__(detail=detail, code=code)


class BadRequestError(FormBuilderAPIException):
    """Exception for 400 Bad Request errors."""
    
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Invalid request.'
    default_code = 'bad_request'


class UnauthorizedError(FormBuilderAPIException):
    """Exception for 401 Unauthorized errors."""
    
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = 'Authentication required.'
    default_code = 'unauthorized'


class ForbiddenError(FormBuilderAPIException):
    """Exception for 403 Forbidden errors."""
    
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = 'You do not have permission to perform this action.'
    default_code = 'forbidden'


class NotFoundError(FormBuilderAPIException):
    """Exception for 404 Not Found errors."""
    
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = 'Resource not found.'
    default_code = 'not_found'


class ConflictError(FormBuilderAPIException):
    """Exception for 409 Conflict errors."""
    
    status_code = status.HTTP_409_CONFLICT
    default_detail = 'Resource conflict.'
    default_code = 'conflict'


class ValidationException(FormBuilderAPIException):
    """Exception for 422 Unprocessable Entity errors."""
    
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = 'Validation failed.'
    default_code = 'validation_error'


class RateLimitError(FormBuilderAPIException):
    """Exception for 429 Too Many Requests errors."""
    
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = 'Too many requests. Please try again later.'
    default_code = 'rate_limit_exceeded'


def custom_exception_handler(exc, context):
    """
    Custom exception handler for consistent API error responses.
    
    All errors are returned in a consistent format:
    {
        "success": false,
        "error": {
            "code": "error_code",
            "message": "Human readable message",
            "details": {} or []  # Optional field-level errors
        }
    }
    
    @param exc: The exception that was raised.
    @param context: The context in which the exception occurred.
    @return: Response object with formatted error.
    """
    # Get the standard DRF response first
    response = exception_handler(exc, context)
    
    # Log the exception
    request = context.get('request')
    view = context.get('view')
    logger.error(
        f"API Exception: {exc.__class__.__name__} - {str(exc)}",
        extra={
            'view': view.__class__.__name__ if view else None,
            'path': request.path if request else None,
            'method': request.method if request else None,
        },
        exc_info=True
    )
    
    # Handle Django's Http404
    if isinstance(exc, Http404):
        return Response({
            'success': False,
            'error': {
                'code': 'not_found',
                'message': str(exc) or 'Resource not found.',
                'details': None
            }
        }, status=status.HTTP_404_NOT_FOUND)
    
    # Handle Django validation errors
    if isinstance(exc, DjangoValidationError):
        return Response({
            'success': False,
            'error': {
                'code': 'validation_error',
                'message': 'Validation failed.',
                'details': exc.message_dict if hasattr(exc, 'message_dict') else exc.messages
            }
        }, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
    
    # Handle DRF validation errors
    if isinstance(exc, ValidationError):
        return Response({
            'success': False,
            'error': {
                'code': 'validation_error',
                'message': 'Validation failed.',
                'details': exc.detail
            }
        }, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
    
    # Handle our custom exceptions
    if isinstance(exc, FormBuilderAPIException):
        return Response({
            'success': False,
            'error': {
                'code': exc.default_code,
                'message': str(exc.detail),
                'details': None
            }
        }, status=exc.status_code)
    
    # Handle other DRF exceptions
    if response is not None:
        error_code = getattr(exc, 'default_code', 'error')
        error_message = str(exc.detail) if hasattr(exc, 'detail') else str(exc)
        
        return Response({
            'success': False,
            'error': {
                'code': error_code,
                'message': error_message,
                'details': response.data if isinstance(response.data, dict) else None
            }
        }, status=response.status_code)
    
    # Unhandled exceptions return 500
    return Response({
        'success': False,
        'error': {
            'code': 'internal_error',
            'message': 'An unexpected error occurred.',
            'details': None
        }
    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

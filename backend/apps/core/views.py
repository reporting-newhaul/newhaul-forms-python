# =============================================================================
# Form Builder - Core Views
# Created: 2025-12-07
# Updated: 2026-01-13
# Description: Core views including health check endpoint
# Changes: Disabled throttling for health check endpoint to prevent 429 errors
# =============================================================================
"""
Core views for the Form Builder application.

Includes health check endpoint for container orchestration.
"""

from django.db import connection
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny


class HealthCheckView(APIView):
    """
    Health check endpoint for container orchestration.
    
    Returns the health status of the application including:
    - Application status
    - Database connectivity
    - Version information
    
    Endpoint: GET /health/
    """
    
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = []  # No throttling for health checks
    
    def get(self, request):
        """
        Perform health check and return status.
        
        @param request: The incoming request.
        @return: Response with health status.
        """
        health_status = {
            'status': 'healthy',
            'version': '1.0.0',
            'checks': {}
        }
        
        # Check database connectivity
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
            health_status['checks']['database'] = 'ok'
        except Exception as e:
            health_status['status'] = 'unhealthy'
            health_status['checks']['database'] = f'error: {str(e)}'
        
        # Determine HTTP status code based on health
        http_status = (
            status.HTTP_200_OK
            if health_status['status'] == 'healthy'
            else status.HTTP_503_SERVICE_UNAVAILABLE
        )
        
        return Response(health_status, status=http_status)

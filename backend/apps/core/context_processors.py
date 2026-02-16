# =============================================================================
# Form Builder - Template Context Processors
# Created: 2026-02-16
# Description: Global template context variables available in all templates
# =============================================================================
from django.conf import settings


def app_version(request):
    """
    Add the application version to all template contexts.

    Reads APP_VERSION from Django settings (sourced from the APP_VERSION
    environment variable set in docker-compose.yml).

    @param request: The HTTP request.
    @return: Dict with 'app_version' key.
    """
    return {
        'app_version': getattr(settings, 'APP_VERSION', 'dev'),
    }

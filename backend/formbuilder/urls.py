# =============================================================================
# Form Builder - Main URL Configuration
# Created: 2025-12-07
# Description: Root URL patterns for the application
# =============================================================================
"""
URL configuration for Form Builder project.

Routes:
    /api/           - REST API endpoints
    /api/auth/      - Authentication endpoints
    /api/docs/      - API documentation (Swagger/OpenAPI)
    /admin/         - Django admin
    /health/        - Health check endpoint
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

from apps.core.views import HealthCheckView

urlpatterns = [
    # Root redirect to API docs
    path('', RedirectView.as_view(url='/api/docs/', permanent=False), name='home'),
    
    # Admin
    path('admin/', admin.site.urls),
    
    # Health Check
    path('health/', HealthCheckView.as_view(), name='health-check'),
    
    # API Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    
    # API Endpoints
    path('api/auth/', include('apps.authentication.urls')),
    path('api/users/', include('apps.users.urls')),
    path('api/', include('apps.forms.urls')),
    path('api/', include('apps.responses.urls')),
    path('api/', include('apps.datasources.urls')),
    path('api/', include('apps.logic.urls')),
    path('api/', include('apps.webhooks.urls')),
    path('api/', include('apps.analytics.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
    # Debug toolbar
    try:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns
    except ImportError:
        pass

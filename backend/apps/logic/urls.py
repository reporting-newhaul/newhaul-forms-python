# =============================================================================
# Form Builder - Logic URLs
# Updated: 2025-12-07
# Description: URL configuration for logic rule API
# =============================================================================
"""
Logic URL patterns.

Note: Logic rules are nested under forms via /api/forms/{id}/rules/
This file provides any standalone endpoints if needed.
"""

from django.urls import path
from .views import PublicLogicEvaluateView

urlpatterns = [
    # Public endpoint for evaluating logic rules (used by form renderer)
    path('forms/<int:form_id>/logic/evaluate/', PublicLogicEvaluateView.as_view(), name='public-logic-evaluate'),
]

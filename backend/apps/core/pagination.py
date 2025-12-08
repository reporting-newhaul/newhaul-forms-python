# =============================================================================
# Form Builder - Pagination Classes
# Updated: 2025-12-08
# Changes: Wrapped StandardResultsPagination response in success/data structure
# =============================================================================
"""
Custom pagination classes for the Form Builder REST API.

Provides consistent pagination across all list endpoints.
"""

from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class StandardResultsPagination(PageNumberPagination):
    """
    Standard pagination for list endpoints.
    
    Returns paginated results with metadata including total count,
    page size, and navigation links.
    
    Query Parameters:
        page: Page number (default: 1)
        page_size: Number of items per page (default: 20, max: 100)
    """
    
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
    page_query_param = 'page'
    
    def get_paginated_response(self, data):
        """
        Build paginated response with enhanced metadata.
        
        @param data: Serialized page data.
        @return: Response object with pagination metadata.
        """
        return Response({
            'success': True,
            'data': {
                'results': data,
                'count': self.page.paginator.count,
                'page_size': self.get_page_size(self.request),
                'current_page': self.page.number,
                'total_pages': self.page.paginator.num_pages,
                'next': self.get_next_link(),
                'previous': self.get_previous_link(),
            }
        })


class LargeResultsPagination(PageNumberPagination):
    """
    Pagination for endpoints that may return large datasets.
    
    Query Parameters:
        page: Page number (default: 1)
        page_size: Number of items per page (default: 50, max: 500)
    """
    
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 500
    page_query_param = 'page'
    
    def get_paginated_response(self, data):
        """
        Build paginated response with enhanced metadata.
        
        @param data: Serialized page data.
        @return: Response object with pagination metadata.
        """
        return Response({
            'success': True,
            'data': data,
            'pagination': {
                'count': self.page.paginator.count,
                'page_size': self.get_page_size(self.request),
                'current_page': self.page.number,
                'total_pages': self.page.paginator.num_pages,
                'next': self.get_next_link(),
                'previous': self.get_previous_link(),
            }
        })


class NoPagination(PageNumberPagination):
    """
    No pagination - returns all results.
    
    Use sparingly for endpoints that are guaranteed to return small datasets.
    """
    
    page_size = None
    page_size_query_param = None
    max_page_size = None
    
    def paginate_queryset(self, queryset, request, view=None):
        """Return all results without pagination."""
        return None

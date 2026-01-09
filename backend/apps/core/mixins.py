# =============================================================================
# Form Builder - View Mixins
# Created: 2025-12-07
# Description: Reusable view mixins for common functionality
# =============================================================================
"""
Reusable view mixins for the Form Builder API.

Provides common functionality for API views.
"""

from rest_framework.response import Response
from rest_framework import status


class SuccessResponseMixin:
    """
    Mixin that wraps responses in a consistent success format.
    
    Response format:
    {
        "success": true,
        "data": {...} or [...],
        "message": "Optional success message"
    }
    """
    
    def success_response(self, data=None, message=None, status_code=status.HTTP_200_OK):
        """
        Build a successful response.
        
        @param data: Response data (dict or list).
        @param message: Optional success message.
        @param status_code: HTTP status code.
        @return: Response object.
        """
        response_data = {
            'success': True,
            'data': data
        }
        if message:
            response_data['message'] = message
        
        return Response(response_data, status=status_code)
    
    def created_response(self, data=None, message='Resource created successfully.'):
        """
        Build a response for newly created resources.
        
        @param data: The created resource data.
        @param message: Success message.
        @return: Response object with 201 status.
        """
        return self.success_response(
            data=data,
            message=message,
            status_code=status.HTTP_201_CREATED
        )
    
    def no_content_response(self):
        """
        Build a no-content response for successful deletions.
        
        @return: Response object with 204 status.
        """
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    def error_response(self, message, errors=None, status_code=status.HTTP_400_BAD_REQUEST):
        """
        Build an error response.
        
        @param message: Error message.
        @param errors: Optional dict of field-level errors.
        @param status_code: HTTP status code.
        @return: Response object.
        """
        response_data = {
            'success': False,
            'message': message
        }
        if errors:
            response_data['errors'] = errors
        
        return Response(response_data, status=status_code)


class BulkOperationMixin:
    """
    Mixin for handling bulk create/update/delete operations.
    """
    
    def get_bulk_serializer(self, *args, **kwargs):
        """
        Get serializer configured for bulk operations.
        
        @return: Serializer instance with many=True.
        """
        kwargs['many'] = True
        return self.get_serializer(*args, **kwargs)
    
    def perform_bulk_create(self, serializer):
        """
        Perform bulk creation of objects.
        
        @param serializer: Validated serializer with many=True.
        @return: List of created objects.
        """
        return serializer.save()
    
    def perform_bulk_update(self, instances, serializer):
        """
        Perform bulk update of objects.
        
        @param instances: List of existing instances.
        @param serializer: Validated serializer with many=True.
        @return: List of updated objects.
        """
        return serializer.save()
    
    def perform_bulk_delete(self, queryset):
        """
        Perform bulk deletion of objects.
        
        @param queryset: QuerySet of objects to delete.
        @return: Number of deleted objects.
        """
        count = queryset.count()
        queryset.delete()
        return count


class OrderingMixin:
    """
    Mixin for handling drag-and-drop reordering of objects.
    """
    
    def reorder_items(self, model_class, item_ids, parent_field=None, parent_id=None):
        """
        Update order_index for a list of items.
        
        @param model_class: The model class to update.
        @param item_ids: Ordered list of item IDs.
        @param parent_field: Optional parent relationship field name.
        @param parent_id: Optional parent ID for filtering.
        @return: Number of items updated.
        """
        filters = {}
        if parent_field and parent_id:
            filters[parent_field] = parent_id
        
        updated_count = 0
        for index, item_id in enumerate(item_ids):
            filters['id'] = item_id
            updated = model_class.objects.filter(**filters).update(order_index=index)
            updated_count += updated
        
        return updated_count

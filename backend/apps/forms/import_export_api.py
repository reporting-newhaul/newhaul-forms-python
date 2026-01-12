# =============================================================================
# Form Builder - Import/Export API
# Created: 2026-01-08
# Updated: 2026-01-12
# Description: API endpoints for form import/export functionality
# Changes:
# - Fixed LogicRule import/export to use correct field structure: action (not actions), target_question_id, target_section_id (2026-01-12)
# - Added export options for confirmations and database actions (2026-01-08)
# - Supports exporting: structure, logic, notifications, webhooks, confirmations, database actions
# - Imports with ID remapping for logic rules
# =============================================================================
"""
Form Import/Export API.

Provides endpoints for:
- Exporting forms to JSON with all related data (structure, logic, notifications, webhooks, confirmations, database actions)
- Importing forms from JSON files with ID remapping
- Bulk operations
- Configurable export options
"""

import json
import logging
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.core.mixins import SuccessResponseMixin
from apps.core.permissions import IsAdmin
from .models import Form, FormSection, Question, QuestionType, QuestionOption
from .serializers import FormDetailSerializer
from apps.database_actions.models import FormDatabaseAction, DatabaseAction

logger = logging.getLogger(__name__)


class FormImportExportMixin:
    """
    Mixin providing import/export functionality for Forms.
    """
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated, IsAdmin], url_path='export')
    def bulk_export(self, request):
        """
        Export form(s) to JSON (bulk export).
        
        Query Parameters:
            form_ids: Comma-separated list of form IDs to export
            include_responses: Include form responses (default: false)
            include_logic: Include conditional logic (default: true)
            include_notifications: Include notifications (default: true)
            include_webhooks: Include webhooks (default: true)
        
        @return: JSON data with form(s) and related data
        """
        form_ids = request.query_params.get('form_ids', '').split(',')
        form_ids = [int(id) for id in form_ids if id.strip().isdigit()]
        
        if not form_ids:
            return Response({
                'success': False,
                'message': 'No form IDs provided'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get export options
        include_responses = request.query_params.get('include_responses', 'false').lower() == 'true'
        include_logic = request.query_params.get('include_logic', 'true').lower() == 'true'
        include_notifications = request.query_params.get('include_notifications', 'true').lower() == 'true'
        include_webhooks = request.query_params.get('include_webhooks', 'true').lower() == 'true'
        include_confirmations = request.query_params.get('include_confirmations', 'true').lower() == 'true'
        include_database_actions = request.query_params.get('include_database_actions', 'true').lower() == 'true'
        
        # Get forms
        forms = Form.objects.filter(id__in=form_ids)
        
        if not forms.exists():
            return Response({
                'success': False,
                'message': 'No forms found with provided IDs'
            }, status=status.HTTP_404_NOT_FOUND)
        
        export_data = {
            'version': '1.0',
            'exported_at': timezone.now().isoformat(),
            'forms': []
        }
        
        for form in forms:
            form_data = self._export_form(
                form,
                include_responses=include_responses,
                include_logic=include_logic,
                include_notifications=include_notifications,
                include_webhooks=include_webhooks,
                include_confirmations=include_confirmations,
                include_database_actions=include_database_actions
            )
            export_data['forms'].append(form_data)
        
        return Response({
            'success': True,
            'message': f'{len(forms)} form(s) exported successfully',
            'data': export_data
        })
    
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated, IsAdmin], url_path='import')
    def import_form(self, request):
        """
        Import form from JSON.
        
        Request Body:
            data: JSON data (from export)
            options: Import options
                - create_new_form: Create as new form (default: true)
                - set_as_draft: Set status to draft (default: true)
                - preserve_ids: Preserve original IDs (default: false)
        
        @return: Created/updated form data
        """
        import_data = request.data.get('data')
        options = request.data.get('options', {})
        
        if not import_data:
            return Response({
                'success': False,
                'message': 'No data provided'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            with transaction.atomic():
                # Import single form or multiple forms
                if 'forms' in import_data:
                    # Multiple forms export format
                    forms_data = import_data['forms']
                else:
                    # Single form format
                    forms_data = [import_data]
                
                imported_forms = []
                for form_data in forms_data:
                    imported_form = self._import_form(form_data, options, request.user)
                    imported_forms.append(imported_form)
                
                # Return first imported form (for single imports)
                result_form = imported_forms[0] if imported_forms else None
                
                return Response({
                    'success': True,
                    'message': f'{len(imported_forms)} form(s) imported successfully',
                    'data': FormDetailSerializer(result_form).data if result_form else None
                })
                
        except Exception as e:
            logger.error(f"Form import error: {e}")
            return Response({
                'success': False,
                'message': f'Import failed: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    def _export_form(self, form, include_responses=False, include_logic=True, 
                     include_notifications=True, include_webhooks=True, 
                     include_confirmations=True, include_database_actions=True):
        """
        Export a single form with all related data.
        
        @param form: Form instance to export
        @param include_responses: Include form responses
        @param include_logic: Include conditional logic
        @param include_notifications: Include notifications
        @param include_webhooks: Include webhooks
        @param include_confirmations: Include email confirmations
        @param include_database_actions: Include database actions
        @return: Dictionary with form data
        """
        from django.utils import timezone
        
        # Basic form data
        form_data = {
            'id': form.id,
            'title': form.title,
            'description': form.description,
            'slug': form.slug,
            'mode': form.mode,
            'status': form.status,
            'access_type': form.access_type,
            'start_date': form.start_date.isoformat() if form.start_date else None,
            'end_date': form.end_date.isoformat() if form.end_date else None,
            'submission_limit': form.submission_limit,
            'theme_config': form.theme_config,
            'welcome_screen': form.welcome_screen,
            'thank_you_screen': form.thank_you_screen,
            'track_question_timing': form.track_question_timing,
            'notification_config': form.notification_config,
            'confirmation_config': form.confirmation_config,
            'settings': form.settings,
            'sections': [],
            'logic_rules': [],
            'webhooks': [],
            'database_actions': []
        }
        
        # Export sections and questions
        for section in form.sections.all().order_by('order_index'):
            section_data = {
                'id': section.id,  # Include ID for remapping logic rules
                'title': section.title,
                'description': section.description,
                'mode': section.mode,
                'order_index': section.order_index,
                'questions': []
            }
            
            for question in section.questions.all().order_by('order_index'):
                # Get question options as a list of dicts
                options_data = []
                for option in question.options.all().order_by('order_index'):
                    options_data.append({
                        'label': option.label,
                        'value': option.value,
                        'image_url': option.image_url,
                        'order_index': option.order_index
                    })
                
                question_data = {
                    'id': question.id,  # Include ID for remapping logic rules
                    'type': question.type,
                    'label': question.label,
                    'description': question.description,
                    'required': question.required,
                    'config': question.config,
                    'order_index': question.order_index,
                    'is_visible': question.is_visible,
                    'datasource_id': question.datasource_id,
                    'options': options_data
                }
                section_data['questions'].append(question_data)
            
            form_data['sections'].append(section_data)
        
        # Export logic rules
        if include_logic:
            for rule in form.logic_rules.all():
                rule_data = {
                    'name': rule.name,
                    'priority': rule.priority,
                    'combinator': rule.combinator,
                    'conditions': rule.conditions,
                    'action': rule.action,
                    'target_question_id': rule.target_question_id,
                    'target_section_id': rule.target_section_id,
                    'action_value': rule.action_value,
                    'is_active': rule.is_active
                }
                form_data['logic_rules'].append(rule_data)
        
        # Notifications are stored in notification_config JSONField (already exported above)
        # Confirmations are stored in confirmation_config JSONField (already exported above)
        
        # Export webhooks
        if include_webhooks:
            for webhook in form.webhooks.all():
                webhook_data = {
                    'name': webhook.name,
                    'url': webhook.url,
                    'events': webhook.events,
                    'secret': webhook.secret,
                    'is_active': webhook.is_active,
                    'headers': webhook.headers,
                    'max_retries': webhook.max_retries
                }
                form_data['webhooks'].append(webhook_data)
        
        # Export database actions
        if include_database_actions:
            for db_action in form.database_actions.all():
                db_action_data = {
                    'database_action_id': db_action.database_action.id,
                    'database_action_name': db_action.database_action.name,
                    'field_mappings': db_action.field_mappings,
                    'where_conditions': db_action.where_conditions,
                    'is_active': db_action.is_active,
                    'execution_order': db_action.execution_order
                }
                form_data['database_actions'].append(db_action_data)
        
        return form_data
    
    def _import_form(self, form_data, options, user):
        """
        Import a single form from JSON data.
        
        @param form_data: Dictionary with form data
        @param options: Import options
        @param user: User performing the import
        @return: Created Form instance
        """
        create_new = options.get('createNewForm', True)
        set_draft = options.get('setAsDraft', True)
        preserve_ids = options.get('preserveIds', False)
        
        # Get confirmation config from form data
        confirmation_config = form_data.get('confirmation_config', [])
        
        # Create new form with actual model fields
        form_create_data = {
            'title': form_data['title'] + (' (Imported)' if create_new else ''),
            'description': form_data.get('description', ''),
            'mode': form_data.get('mode', 'default'),
            'status': 'draft' if set_draft else form_data.get('status', 'draft'),
            'access_type': form_data.get('access_type', 'public'),
            'theme_config': form_data.get('theme_config', {}),
            'welcome_screen': form_data.get('welcome_screen', {}),
            'thank_you_screen': form_data.get('thank_you_screen', {}),
            'track_question_timing': form_data.get('track_question_timing', False),
            'notification_config': form_data.get('notification_config', []),
            'confirmation_config': confirmation_config,
            'settings': form_data.get('settings', {}),
            'owner': user
        }
        
        form = Form.objects.create(**form_create_data)
        
        # Import sections and questions
        question_id_map = {}  # Map old question IDs to new ones
        section_id_map = {}  # Map old section IDs to new ones
        
        for section_data in form_data.get('sections', []):
            section = FormSection.objects.create(
                form=form,
                title=section_data['title'],
                description=section_data.get('description', ''),
                mode=section_data.get('mode', 'traditional'),
                order_index=section_data['order_index']
            )
            
            # Store section mapping for logic rules
            if 'id' in section_data:
                section_id_map[section_data['id']] = section.id
            
            for question_data in section_data.get('questions', []):
                question = Question.objects.create(
                    section=section,
                    type=question_data['type'],
                    label=question_data['label'],
                    description=question_data.get('description', ''),
                    required=question_data.get('required', False),
                    config=question_data.get('config', {}),
                    order_index=question_data['order_index'],
                    is_visible=question_data.get('is_visible', True),
                    datasource_id=question_data.get('datasource_id')
                )
                
                # Import question options
                for option_data in question_data.get('options', []):
                    QuestionOption.objects.create(
                        question=question,
                        label=option_data.get('label', ''),
                        value=option_data.get('value', ''),
                        image_url=option_data.get('image_url', ''),
                        order_index=option_data.get('order_index', 0)
                    )
                
                # Store mapping for logic rules
                if 'id' in question_data:
                    question_id_map[question_data['id']] = question.id
        
        # Import logic rules (update question and section IDs if not preserving)
        valid_question_ids = set(question_id_map.values())
        valid_section_ids = set(section_id_map.values())
        
        if not preserve_ids:
            for rule_data in form_data.get('logic_rules', []):
                # Update question and section IDs
                updated_rule_data = self._update_rule_ids(rule_data, question_id_map, section_id_map)
                
                # Validate target_question_id exists after remapping
                if updated_rule_data.get('target_question_id'):
                    if updated_rule_data['target_question_id'] not in valid_question_ids:
                        logger.warning(f"Skipping logic rule '{updated_rule_data.get('name', 'unnamed')}' - target_question_id not found after remapping")
                        continue
                else:
                    updated_rule_data.pop('target_question_id', None)
                
                # Validate target_section_id exists after remapping
                if updated_rule_data.get('target_section_id'):
                    if updated_rule_data['target_section_id'] not in valid_section_ids:
                        logger.warning(f"Skipping logic rule '{updated_rule_data.get('name', 'unnamed')}' - target_section_id not found after remapping")
                        continue
                else:
                    updated_rule_data.pop('target_section_id', None)
                    
                form.logic_rules.create(**updated_rule_data)
        else:
            for rule_data in form_data.get('logic_rules', []):
                # Clean up None values for ForeignKey fields
                if rule_data.get('target_question_id') is None:
                    rule_data.pop('target_question_id', None)
                if rule_data.get('target_section_id') is None:
                    rule_data.pop('target_section_id', None)
                form.logic_rules.create(**rule_data)
        
        # Notifications and confirmations are already in the form's JSONFields (notification_config, confirmation_config)
        
        # Import webhooks
        for webhook_data in form_data.get('webhooks', []):
            form.webhooks.create(**webhook_data)
        
        # Import database actions
        for db_action_data in form_data.get('database_actions', []):
            try:
                # Get the database action by ID
                database_action_id = db_action_data.get('database_action_id')
                if database_action_id:
                    database_action = DatabaseAction.objects.get(id=database_action_id)
                    
                    # Create the form database action association
                    FormDatabaseAction.objects.create(
                        form=form,
                        database_action=database_action,
                        field_mappings=db_action_data.get('field_mappings', []),
                        where_conditions=db_action_data.get('where_conditions', []),
                        is_active=db_action_data.get('is_active', True),
                        execution_order=db_action_data.get('execution_order', 1)
                    )
            except DatabaseAction.DoesNotExist:
                logger.warning(f"Database action {database_action_id} not found, skipping")
            except Exception as e:
                logger.error(f"Error importing database action: {e}")
        
        logger.info(f"Form imported successfully: {form.title} (ID: {form.id})")
        
        return form
    
    def _update_rule_ids(self, rule_data, question_id_map, section_id_map):
        """
        Update question and section IDs in logic rules based on mapping.
        
        @param rule_data: Rule data with old IDs
        @param question_id_map: Mapping of old question IDs to new IDs
        @param section_id_map: Mapping of old section IDs to new IDs
        @return: Updated rule data
        """
        # Deep copy to avoid modifying original
        import copy
        updated_data = copy.deepcopy(rule_data)
        
        # Update question IDs in conditions
        if 'conditions' in updated_data:
            valid_conditions = []
            for condition in updated_data['conditions']:
                if 'question_id' in condition:
                    old_id = condition['question_id']
                    # Only remap if the old ID exists in our map
                    new_id = question_id_map.get(old_id)
                    if new_id:
                        condition['question_id'] = new_id
                        valid_conditions.append(condition)
                    # Skip conditions with unmapped question_ids
                else:
                    valid_conditions.append(condition)
            updated_data['conditions'] = valid_conditions
        
        # Update target_question_id in rule
        if 'target_question_id' in updated_data and updated_data['target_question_id']:
            old_id = updated_data['target_question_id']
            # Only remap if the old ID exists in our map, otherwise return None
            updated_data['target_question_id'] = question_id_map.get(old_id, None)
        
        # Update target_section_id in rule
        if 'target_section_id' in updated_data and updated_data['target_section_id']:
            old_id = updated_data['target_section_id']
            # Only remap if the old ID exists in our map, otherwise return None
            updated_data['target_section_id'] = section_id_map.get(old_id, None)
        
        return updated_data

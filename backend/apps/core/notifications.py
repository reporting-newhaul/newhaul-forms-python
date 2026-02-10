# =============================================================================
# Form Builder - Notification Service
# Updated: 2026-02-10
# Description: Service for processing and sending form submission notifications
# Features:
# - Multiple notifications per form with conditional logic
# - Merge tag replacement for dynamic content
# - Send-to options: static email, form field, routing rules
# - Conditional logic evaluation (AND/OR conditions)
# - File attachment support for uploaded files
# - Conditional blocks within email content (Gravity Forms-style)
# Changes:
# - Custom email template support via email_template_id in notification config (2026-02-10)
# - SMTP connection reuse across notifications per submission (2026-02-10)
#   * process_form_notifications() opens one shared SMTP connection
#   * All sendable notifications share the connection, avoiding repeated handshakes
#   * Falls back to per-send connections if shared connection fails to open
# - Retry with exponential backoff for transient SMTP errors (2026-02-10)
#   * Transient 4xx errors and connection drops are retried up to 3 times
#   * Handled in email.py send() method, transparent to notification logic
# - Use stored display_label for email notifications instead of datasource lookup (2026-01-11)
#   * _format_answer_value now queries ResponseAnswer.display_label first
#   * Falls back to get_option_label only for old data
#   * Prevents missing labels when datasource filters hide historical values
# - Show both value and label for select-type questions (2026-01-11)
#   * Dropdown/radio/checkbox now display "label" or "value (label)" format
#   * Prevents confusion when values are numeric IDs
# - Added conditional block support for dynamic email content (2026-01-11)
#   * Syntax: [if field:123 is "value"]content[/if]
#   * Supports: is, isnot, contains, not_contains, greater_than, less_than, starts_with, ends_with
#   * Supports [else] blocks for alternate content
#   * Nested conditions supported
# - Improved field formatting to match response view display (2025-12-29)
# - Signature shows "[Signature captured]" instead of base64 data
# - File uploads show filenames, matrix/checkbox/input_table formatted nicely
# - Dates/times formatted in readable format
# =============================================================================
"""
Notification service for form submission emails.

Based on Gravity Forms notification system with support for:
- Multiple notifications per form
- Merge tags for dynamic content
- Conditional logic to control when notifications are sent
- Email routing based on form field values
- Conditional blocks within email content for dynamic sections

Conditional Block Syntax:
    [if field:123 is "value"]
        This content only shows if field 123 equals "value"
    [/if]
    
    [if field:123 isnot "value"]
        Content when not equal
    [else]
        Content when equal
    [/if]
    
    Supported operators: is, isnot, contains, not_contains, greater_than, 
                        less_than, starts_with, ends_with, is_empty, is_not_empty

Usage:
    from apps.core.notifications import process_form_notifications
    
    # After form submission
    process_form_notifications(form, response, answers_dict)
"""

import logging
import os
import re
import time
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from django.conf import settings
from django.utils import timezone

from .email import send_template_email, send_email, get_smtp_connection

logger = logging.getLogger(__name__)


def get_option_label(question, value: str) -> str:
    """
    Get the display label for a question option value.
    
    For select-type questions (dropdown, radio, checkbox, image_choice),
    this maps the stored value to its display label.
    For dropdown_dynamic, queries the datasource to get the label.
    
    @param question: Question instance
    @param value: The stored value
    @return: Formatted string like "label" or "value (label)"
    """
    if not question:
        return str(value)
    
    # Only process select-type questions
    select_types = ['dropdown', 'dropdown_dynamic', 'dropdown_cascade', 'radio', 'checkbox', 'image_choice']
    if question.type not in select_types:
        return str(value)
    
    # For dropdown_dynamic and dropdown_cascade, try to fetch from datasource
    if question.type in ['dropdown_dynamic', 'dropdown_cascade']:
        try:
            from apps.datasources.connection_manager import get_connection_manager
            from apps.datasources.models import DataSource
            from apps.datasources.engine import DataSourceEngine
            
            # Get datasource_id from question
            datasource_id = question.datasource_id
            
            if datasource_id:
                datasource = DataSource.objects.get(id=datasource_id, is_active=True)
                
                # Use DataSourceEngine to fetch data (already formatted with 'value' and 'label' keys)
                engine = DataSourceEngine(datasource)
                results = engine.fetch_options()
                
                # Find the option with matching value
                value_str = str(value).strip()
                for option in results:
                    option_value = str(option.get('value', '')).strip()
                    
                    if option_value == value_str:
                        option_label = str(option.get('label', ''))
                        if option_label and option_label != option_value:
                            # Return label with value in italics brackets
                            return f"{option_label} <em>({option_value})</em>"
                        return option_value
                
                # No match found - return value as-is
                return str(value)
            else:
                return str(value)
        except Exception as e:
            logger.error(f"Error fetching label from datasource for question {question.id}: {e}")
            # Fall through to check static options or return value
    
    # Get static options for this question
    try:
        from apps.forms.models import QuestionOption
        options = QuestionOption.objects.filter(question=question)
        
        # Build value -> label map
        option_map = {opt.value: opt.label for opt in options}
        
        # Find matching label
        if value in option_map:
            label = option_map[value]
            # If label exists and is different from value, show label with value in brackets
            if label and label != value:
                return f"{label} <em>({value})</em>"
            # If label is empty or same as value, just return value
            return str(value)
        else:
            # Value not in options - return as-is
            return str(value)
    except Exception as e:
        logger.warning(f"Failed to get option label for question {question.id}: {e}")
        return str(value)


class ConditionalBlockProcessor:
    """
    Processes conditional blocks within notification content.
    
    Allows dynamic content sections based on form field values, similar to
    Gravity Forms conditional shortcodes.
    
    Syntax:
        [if field:123 is "value"]Content when true[/if]
        [if field:123 isnot "value"]Content when not equal[else]Content when equal[/if]
        [if field:123 contains "text"]Content[/if]
        [if field:123 is_empty]Content when empty[/if]
    
    Supported operators:
        - is: Equals (case-insensitive)
        - isnot: Not equals (case-insensitive)
        - contains: Contains substring (case-insensitive)
        - not_contains: Does not contain substring
        - greater_than: Numeric greater than
        - less_than: Numeric less than
        - starts_with: Starts with string
        - ends_with: Ends with string
        - is_empty: Field is empty or not answered
        - is_not_empty: Field has a value
    """
    
    def __init__(self, answers: Dict[int, Any]):
        """
        Initialize the conditional block processor.
        
        @param answers: Dict mapping question_id to answer value
        """
        self.answers = answers
    
    def process(self, content: str) -> str:
        """
        Process all conditional blocks in the content.
        
        Handles nested blocks and [else] statements.
        
        @param content: Content with conditional blocks
        @return: Processed content with blocks evaluated
        """
        if not content:
            return ''
        
        # Process blocks recursively to handle nesting
        max_iterations = 50  # Prevent infinite loops
        iteration = 0
        
        while '[if ' in content and iteration < max_iterations:
            content = self._process_single_block(content)
            iteration += 1
        
        return content
    
    def _process_single_block(self, content: str) -> str:
        """
        Process a single conditional block (innermost first for nested blocks).
        
        @param content: Content string
        @return: Content with one block processed
        """
        # Find the innermost [if] block (last [if] before a [/if])
        # Pattern: [if field:ID operator "value"]content[else]alt_content[/if]
        
        # Find all [if] positions
        if_positions = []
        pos = 0
        while True:
            pos = content.find('[if ', pos)
            if pos == -1:
                break
            if_positions.append(pos)
            pos += 1
        
        if not if_positions:
            return content
        
        # Find the first [/if] after the last [if] (innermost block)
        last_if_pos = if_positions[-1]
        endif_pos = content.find('[/if]', last_if_pos)
        
        if endif_pos == -1:
            # No closing tag, return as-is
            return content
        
        # Extract the block
        block_start = last_if_pos
        block_end = endif_pos + 5  # +5 for '[/if]'
        block_content = content[block_start:block_end]
        
        # Parse the condition
        evaluated_content = self._evaluate_block(block_content)
        
        # Replace the block with evaluated content
        return content[:block_start] + evaluated_content + content[block_end:]
    
    def _evaluate_block(self, block: str) -> str:
        """
        Evaluate a single conditional block.
        
        @param block: The full block including [if]...[/if]
        @return: Content to display based on condition result
        """
        # Extract condition from [if ...]
        if_match = re.match(r'\[if\s+(.+?)\]', block)
        if not if_match:
            return ''  # Invalid syntax
        
        condition_str = if_match.group(1)
        
        # Extract content between [if] and [/if]
        content_start = if_match.end()
        content_end = block.rfind('[/if]')
        inner_content = block[content_start:content_end]
        
        # Check for [else]
        else_pos = inner_content.find('[else]')
        if else_pos != -1:
            true_content = inner_content[:else_pos]
            false_content = inner_content[else_pos + 6:]  # +6 for '[else]'
        else:
            true_content = inner_content
            false_content = ''
        
        # Parse and evaluate the condition
        condition_met = self._evaluate_condition(condition_str)
        
        if condition_met:
            return true_content
        else:
            return false_content
    
    def _evaluate_condition(self, condition_str: str) -> bool:
        """
        Evaluate a condition string.
        
        Format: field:123 operator "value"
        
        @param condition_str: Condition string (e.g., 'field:123 is "admin"')
        @return: True if condition is met
        """
        # Parse the condition
        # Pattern: field:ID operator "value" or field:ID operator 'value' or field:ID is_empty
        
        # Extract field ID
        field_match = re.match(r'field:(\d+)\s+(\w+)(?:\s+["\'](.+?)["\'])?', condition_str)
        if not field_match:
            return False
        
        field_id = int(field_match.group(1))
        operator = field_match.group(2).lower()
        expected_value = field_match.group(3) if field_match.group(3) else ''
        
        # Get actual value from answers
        actual_value = self.answers.get(field_id, '')
        
        # Convert to string for comparison
        if isinstance(actual_value, list):
            actual_str = ', '.join(str(v) for v in actual_value)
        else:
            actual_str = str(actual_value) if actual_value else ''
        
        expected_str = str(expected_value) if expected_value else ''
        
        # Evaluate based on operator
        if operator == 'is':
            return actual_str.lower() == expected_str.lower()
        
        elif operator == 'isnot':
            return actual_str.lower() != expected_str.lower()
        
        elif operator == 'contains':
            return expected_str.lower() in actual_str.lower()
        
        elif operator == 'not_contains':
            return expected_str.lower() not in actual_str.lower()
        
        elif operator == 'starts_with':
            return actual_str.lower().startswith(expected_str.lower())
        
        elif operator == 'ends_with':
            return actual_str.lower().endswith(expected_str.lower())
        
        elif operator == 'is_empty':
            return not actual_str.strip()
        
        elif operator == 'is_not_empty':
            return bool(actual_str.strip())
        
        elif operator == 'greater_than':
            try:
                return float(actual_str) > float(expected_str)
            except (ValueError, TypeError):
                return False
        
        elif operator == 'less_than':
            try:
                return float(actual_str) < float(expected_str)
            except (ValueError, TypeError):
                return False
        
        return False


class MergeTagProcessor:
    """
    Processes merge tags in notification templates.
    
    Supported tags:
    - {form_title} - Form title
    - {form_id} - Form ID
    - {response_id} - Response ID
    - {submission_date} - Date of submission
    - {submission_time} - Time of submission
    - {ip_address} - Respondent's IP address
    - {user_agent} - Browser user agent
    - {admin_link} - Link to view response in admin
    - {all_fields} - All submitted field values
    - {field:ID} - Specific field value by question ID
    """
    
    def __init__(self, form, response, answers: Dict[int, Any]):
        """
        Initialize the merge tag processor.
        
        @param form: Form instance
        @param response: FormResponse instance
        @param answers: Dict mapping question_id to answer value
        """
        self.form = form
        self.response = response
        self.answers = answers
        self.questions = self._build_question_map()
    
    def _build_question_map(self) -> Dict[int, Any]:
        """
        Build a map of question IDs to question objects.
        
        @return: Dict mapping question_id to question object
        """
        question_map = {}
        for section in self.form.sections.all().prefetch_related('questions'):
            for question in section.questions.all():
                question_map[question.id] = question
        return question_map
    
    def process(self, template: str) -> str:
        """
        Process all merge tags and conditional blocks in the template.
        
        Processing order:
        1. Replace merge tags with actual values
        2. Process conditional blocks (which may reference merge tag results)
        
        @param template: Template string with merge tags and conditional blocks
        @return: Processed string with values replaced and conditions evaluated
        """
        if not template:
            return ''
        
        # Step 1: Process merge tags
        result = template
        result = result.replace('{form_title}', self.form.title or '')
        result = result.replace('{form_id}', str(self.form.id))
        result = result.replace('{response_id}', str(self.response.id))
        
        # Date/time tags
        submitted_at = self.response.submitted_at or timezone.now()
        result = result.replace('{submission_date}', submitted_at.strftime('%B %d, %Y'))
        result = result.replace('{submission_time}', submitted_at.strftime('%I:%M %p'))
        
        # Metadata tags
        result = result.replace('{ip_address}', self.response.ip_address or 'Unknown')
        result = result.replace('{user_agent}', self.response.user_agent or 'Unknown')
        
        # Admin link
        admin_link = f"{getattr(settings, 'SITE_URL', 'http://localhost:8000')}/forms/{self.form.id}/responses/{self.response.id}/"
        result = result.replace('{admin_link}', admin_link)
        
        # All fields
        result = result.replace('{all_fields}', self._render_all_fields())
        
        # Individual field tags: {field:123}
        field_pattern = r'\{field:(\d+)\}'
        result = re.sub(field_pattern, self._replace_field_tag, result)
        
        # Step 2: Process conditional blocks
        # This happens after merge tags so conditions can reference field values
        conditional_processor = ConditionalBlockProcessor(self.answers)
        result = conditional_processor.process(result)
        
        return result
    
    def _replace_field_tag(self, match) -> str:
        """
        Replace a single field merge tag with properly formatted value.
        
        Uses the same formatting as _render_all_fields for consistency.
        
        @param match: Regex match object
        @return: Replacement value
        """
        from apps.forms.models import Question
        
        question_id = int(match.group(1))
        value = self.answers.get(question_id, '')
        
        # Get question to determine type for formatting
        try:
            question = Question.objects.get(id=question_id)
            q_type = question.type
        except Question.DoesNotExist:
            # Fallback to basic formatting if question not found
            if isinstance(value, list):
                return ', '.join(str(v) for v in value)
            return str(value) if value else ''
        
        # Use the same formatting as the all_fields table
        formatted = self._format_answer_value(q_type, value, question)
        
        # Strip HTML tags for inline use (keep text only)
        # Replace <br> with comma for inline display
        formatted = formatted.replace('<br>', ', ').replace('<br/>', ', ')
        # Remove <em> tags but keep content
        formatted = re.sub(r'<em>([^<]*)</em>', r'\1', formatted)
        # Remove other HTML tags
        formatted = re.sub(r'<[^>]+>', '', formatted)
        
        return formatted
    
    def _render_all_fields(self) -> str:
        """
        Render all submitted fields as HTML table.
        
        Formats each field type the same way as the response detail view:
        - Signature: "[Signature captured]" instead of base64
        - File upload: List of filenames or "[No file uploaded]"
        - Matrix: Formatted as bullet list of "Row: Selection"
        - Checkbox: Bullet list of selections
        - Input table: Formatted as readable rows
        
        @return: HTML string with all fields
        """
        rows = []
        
        for section in self.form.sections.all().order_by('order_index'):
            for question in section.questions.all().order_by('order_index'):
                # Skip content blocks and non-input types
                non_input_types = ['content', 'image', 'video', 'divider', 'page_break', 
                                   'section_header', 'content_image', 'content_video', 'content_html']
                if question.type in non_input_types:
                    continue
                
                value = self.answers.get(question.id, '')
                q_type = question.type
                
                # Format value based on question type (matching response detail view)
                display_value = self._format_answer_value(q_type, value, question)
                
                rows.append(f'''
                    <tr>
                        <td style="padding: 8px 12px; border-bottom: 1px solid #e5e7eb; font-weight: 500; color: #374151; width: 40%;">
                            {question.label}
                        </td>
                        <td style="padding: 8px 12px; border-bottom: 1px solid #e5e7eb; color: #111827;">
                            {display_value}
                        </td>
                    </tr>
                ''')
        
        if not rows:
            return '<p><em>No fields submitted</em></p>'
        
        return f'''
            <table style="width: 100%; border-collapse: collapse; margin: 16px 0;">
                <tbody>
                    {''.join(rows)}
                </tbody>
            </table>
        '''
    
    def _format_answer_value(self, q_type: str, value: Any, question=None) -> str:
        """
        Format an answer value based on question type.
        
        Matches the formatting used in response detail view and PDF export.
        
        @param q_type: Question type string
        @param value: The answer value
        @param question: Optional Question instance for additional context
        @return: Formatted HTML string
        """
        import json
        
        # Signature - don't show base64 data
        if q_type == 'signature':
            if value and isinstance(value, str) and value.startswith('data:'):
                return '<em>[Signature captured]</em>'
            elif value:
                return '<em>[Signature captured]</em>'
            else:
                return '<em>No signature</em>'
        
        # File upload - show filenames from FileUpload model
        if q_type == 'file_upload':
            # Get files from the response
            files = self.response.files.filter(question_id=question.id if question else None)
            if files.exists():
                file_names = [f.original_filename for f in files]
                return ', '.join(file_names)
            elif value:
                # Fallback to value if present
                if isinstance(value, list):
                    return ', '.join(str(v) for v in value)
                return str(value)
            return '<em>No file uploaded</em>'
        
        # Matrix - format as bullet list
        if q_type == 'matrix':
            try:
                matrix_data = value
                if isinstance(value, str):
                    try:
                        matrix_data = json.loads(value)
                    except (json.JSONDecodeError, TypeError):
                        matrix_data = None
                
                if matrix_data and isinstance(matrix_data, dict):
                    lines = []
                    for row_label, selection in matrix_data.items():
                        lines.append(f'• {row_label}: {selection}')
                    return '<br>'.join(lines) if lines else '<em>No answer provided</em>'
                elif matrix_data:
                    return str(matrix_data)
                return '<em>No answer provided</em>'
            except Exception:
                return str(value) if value else '<em>No answer provided</em>'
        
        # Input table - format as readable rows
        if q_type == 'input_table':
            try:
                table_data = value
                if isinstance(value, str):
                    try:
                        table_data = json.loads(value)
                    except (json.JSONDecodeError, TypeError):
                        table_data = None
                
                if table_data and isinstance(table_data, list):
                    rows = []
                    for idx, row in enumerate(table_data, 1):
                        if isinstance(row, dict):
                            cols = [f'{k}: {v}' for k, v in row.items() if v]
                            if cols:
                                rows.append(f'• Row {idx}: {", ".join(cols)}')
                        elif row:
                            rows.append(f'• {row}')
                    return '<br>'.join(rows) if rows else '<em>No answer provided</em>'
                elif table_data:
                    return str(table_data)
                return '<em>No answer provided</em>'
            except Exception:
                return str(value) if value else '<em>No answer provided</em>'
        
        # Checkbox - format as bullet list with labels
        if q_type == 'checkbox':
            try:
                checkbox_data = value
                if isinstance(value, str):
                    try:
                        checkbox_data = json.loads(value)
                    except (json.JSONDecodeError, TypeError):
                        checkbox_data = [value] if value else None
                
                if checkbox_data and isinstance(checkbox_data, list):
                    # Get labels for each value
                    formatted_items = []
                    for v in checkbox_data:
                        label = get_option_label(question, str(v))
                        formatted_items.append(f'• {label}')
                    return '<br>'.join(formatted_items)
                elif checkbox_data:
                    return str(checkbox_data)
                return '<em>No selections made</em>'
            except Exception:
                return str(value) if value else '<em>No selections made</em>'
        
        # Rating/Slider - just show the value
        if q_type in ['rating', 'slider']:
            if value:
                return str(value)
            return '<em>No rating provided</em>'
        
        # Dropdown, radio, image_choice - show selection with label
        if q_type in ['dropdown', 'dropdown_dynamic', 'radio', 'image_choice']:
            if value:
                # Try to get the stored display_label from ResponseAnswer
                try:
                    answer_obj = self.response.answers.filter(question_id=question.id).first()
                    if answer_obj and answer_obj.display_label:
                        return f"{answer_obj.display_label} <em>({value})</em>"
                except Exception as e:
                    logger.error(f"Error getting stored label for question {question.id}: {e}")
                
                # Fallback: lookup label (for old data before this feature)
                label = get_option_label(question, str(value))
                return label
            return '<em>No selection</em>'
        
        # Date/Time - format nicely
        if q_type == 'date' and value:
            try:
                from datetime import datetime
                date_obj = datetime.strptime(str(value), '%Y-%m-%d')
                return date_obj.strftime('%B %d, %Y')
            except Exception:
                return str(value)
        
        if q_type == 'time' and value:
            try:
                from datetime import datetime
                time_obj = datetime.strptime(str(value), '%H:%M')
                return time_obj.strftime('%I:%M %p')
            except Exception:
                return str(value)
        
        # Default handling for other types
        if isinstance(value, list):
            return ', '.join(str(v) for v in value) if value else '<em>No answer</em>'
        elif isinstance(value, dict):
            return self._format_dict_value(value)
        else:
            return str(value) if value else '<em>No answer</em>'
    
    def _format_dict_value(self, value: dict) -> str:
        """
        Format a dictionary value for display.
        
        @param value: Dict value
        @return: Formatted HTML string
        """
        items = []
        for k, v in value.items():
            items.append(f'<strong>{k}:</strong> {v}')
        return '<br>'.join(items) if items else '<em>No answer</em>'


class ConditionalLogicEvaluator:
    """
    Evaluates conditional logic rules for notifications.
    """
    
    def __init__(self, answers: Dict[int, Any]):
        """
        Initialize with form answers.
        
        @param answers: Dict mapping question_id to answer value
        """
        self.answers = answers
    
    def evaluate(self, logic_config: Dict[str, Any]) -> bool:
        """
        Evaluate conditional logic configuration.
        
        @param logic_config: Logic configuration with conditions
        @return: True if notification should be sent
        """
        # Support both 'conditions' (frontend) and 'rules' (legacy) field names
        conditions = logic_config.get('conditions') or logic_config.get('rules') or []
        
        if not logic_config or not conditions:
            return True  # No conditions = always send
        
        logic_type = logic_config.get('logic_type', 'all')  # 'all' or 'any'
        action = logic_config.get('action', 'send')  # 'send' or 'dont_send'
        
        # Evaluate each condition
        results = [self._evaluate_rule(condition) for condition in conditions]
        
        # Apply logic type (AND/OR)
        if logic_type == 'all':
            conditions_met = all(results)
        else:  # 'any'
            conditions_met = any(results)
        
        # Apply action (send or don't send when conditions met)
        if action == 'send':
            return conditions_met
        else:  # 'dont_send'
            return not conditions_met
    
    def _evaluate_rule(self, rule: Dict[str, Any]) -> bool:
        """
        Evaluate a single conditional rule.
        
        @param rule: Rule configuration
        @return: True if rule matches
        """
        question_id = rule.get('question_id')
        operator = rule.get('operator', 'equals')
        expected_value = rule.get('value', '')
        
        if not question_id:
            return False
        
        # Convert question_id to int for lookup (may be string from JSON)
        try:
            question_id_int = int(question_id)
        except (ValueError, TypeError):
            return False
        
        # Try both int and string keys in case answers dict has mixed keys
        actual_value = self.answers.get(question_id_int) or self.answers.get(str(question_id_int), '')
        
        # Handle list values
        if isinstance(actual_value, list):
            actual_str = ', '.join(str(v) for v in actual_value)
        else:
            actual_str = str(actual_value) if actual_value else ''
        
        expected_str = str(expected_value) if expected_value else ''
        
        # Evaluate based on operator
        if operator == 'equals':
            return actual_str.lower() == expected_str.lower()
        elif operator == 'not_equals':
            return actual_str.lower() != expected_str.lower()
        elif operator == 'contains':
            return expected_str.lower() in actual_str.lower()
        elif operator == 'not_contains':
            return expected_str.lower() not in actual_str.lower()
        elif operator == 'is_empty':
            return not actual_str.strip()
        elif operator == 'is_not_empty':
            return bool(actual_str.strip())
        elif operator == 'greater_than':
            try:
                return float(actual_str) > float(expected_str)
            except (ValueError, TypeError):
                return False
        elif operator == 'less_than':
            try:
                return float(actual_str) < float(expected_str)
            except (ValueError, TypeError):
                return False
        
        return False


def get_notification_recipients(notification: Dict[str, Any], answers: Dict[int, Any], questions: Dict[int, Any]) -> List[str]:
    """
    Determine the recipients for a notification based on send_to configuration.
    
    @param notification: Notification configuration
    @param answers: Form answers
    @param questions: Question objects map
    @return: List of email addresses
    """
    send_to_type = notification.get('send_to_type', 'email')
    recipients = []
    
    if send_to_type == 'email':
        # Static email address(es)
        email_str = notification.get('send_to_email', '')
        if email_str:
            # Split by comma and clean up
            recipients = [e.strip() for e in email_str.split(',') if e.strip()]
    
    elif send_to_type == 'field':
        # Email from form field
        field_id = notification.get('send_to_field')
        if field_id:
            email_value = answers.get(field_id, '')
            if email_value and isinstance(email_value, str) and '@' in email_value:
                recipients = [email_value.strip()]
    
    elif send_to_type == 'routing':
        # Routing rules - evaluate each rule
        routing_rules = notification.get('routing_rules', [])
        evaluator = ConditionalLogicEvaluator(answers)
        
        for rule in routing_rules:
            email = rule.get('email', '')
            if not email:
                continue
            
            # Build a single-rule config to evaluate
            rule_config = {
                'question_id': rule.get('question_id'),
                'operator': rule.get('operator', 'equals'),
                'value': rule.get('value', '')
            }
            
            if evaluator._evaluate_rule(rule_config):
                recipients.append(email.strip())
    
    # Remove duplicates while preserving order
    seen = set()
    unique_recipients = []
    for r in recipients:
        if r and r not in seen:
            seen.add(r)
            unique_recipients.append(r)
    
    return unique_recipients


def get_response_attachments(response) -> List[Tuple[str, bytes, str]]:
    """
    Get file attachments from a form response for email sending.
    
    @param response: FormResponse instance
    @return: List of (filename, content, mimetype) tuples for email attachments
    """
    attachments = []
    
    try:
        # Get all file uploads associated with this response
        file_uploads = response.files.all()
        
        for file_upload in file_uploads:
            try:
                # Build full file path
                file_path = os.path.join(settings.MEDIA_ROOT, file_upload.file_path)
                
                # Check if file exists
                if not os.path.exists(file_path):
                    logger.warning(f"File not found for attachment: {file_path}")
                    continue
                
                # Read file content
                with open(file_path, 'rb') as f:
                    content = f.read()
                
                # Add to attachments list
                attachments.append((
                    file_upload.original_filename,  # Use original filename
                    content,
                    file_upload.mime_type
                ))
                
                logger.debug(f"Added attachment: {file_upload.original_filename} ({file_upload.mime_type})")
                
            except Exception as e:
                logger.error(f"Failed to read file for attachment: {file_upload.original_filename}, error: {e}")
                continue
        
    except Exception as e:
        logger.error(f"Failed to get file attachments for response {response.id}: {e}")
    
    return attachments


def send_notification(notification: Dict[str, Any], form, response, answers: Dict[int, Any], connection=None) -> Dict[str, Any]:
    """
    Send a single notification email and log the result.
    
    @param notification: Notification configuration
    @param form: Form instance
    @param response: FormResponse instance
    @param answers: Form answers
    @param connection: Optional reusable SMTP connection for batch sending
    @return: Dict with 'success' boolean and 'log' NotificationLog instance
    """
    from apps.responses.models import NotificationLog, NotificationStatus
    
    # Build question map for recipient lookup
    questions = {}
    for section in form.sections.all().prefetch_related('questions'):
        for question in section.questions.all():
            questions[question.id] = question
    
    # Create initial log entry
    log = NotificationLog.objects.create(
        form=form,
        response=response,
        notification_name=notification.get('name', 'Unnamed'),
        notification_event=notification.get('event', 'submission'),
        status=NotificationStatus.PENDING
    )
    
    # Get recipients
    recipients = get_notification_recipients(notification, answers, questions)
    send_to_type = notification.get('send_to_type', 'email')
    
    logger.debug(
        f"[NOTIF-SEND] '{notification.get('name')}': send_to_type={send_to_type}, "
        f"resolved_recipients={recipients}, log_id={log.id}"
    )
    
    if not recipients:
        log.status = NotificationStatus.SKIPPED
        log.skip_reason = f'No valid recipients found (send_to_type={send_to_type})'
        log.save()
        logger.warning(
            f"[NOTIF-SEND] No recipients for notification '{notification.get('name')}' "
            f"on form {form.id} (send_to_type={send_to_type}, "
            f"send_to_email='{notification.get('send_to_email', '')}', "
            f"send_to_field={notification.get('send_to_field', '')})"
        )
        return {'success': False, 'log': log}
    
    log.recipients = recipients
    
    # Process merge tags
    processor = MergeTagProcessor(form, response, answers)
    
    subject = processor.process(notification.get('subject', 'New form submission'))
    message = processor.process(notification.get('message', '{all_fields}'))
    
    # Auto-format paragraphs if enabled
    if notification.get('auto_format', True):
        # Convert double newlines to paragraph breaks
        message = message.replace('\n\n', '</p><p>')
        if not message.startswith('<'):
            message = f'<p>{message}</p>'
    
    # Get email settings - use notification settings, fall back to app settings, then Django settings
    from apps.settings.models import SystemSettings
    app_settings = SystemSettings.get_settings()
    
    # From name: notification > app settings > empty
    from_name = notification.get('from_name', '') or app_settings.default_from_name or ''
    
    # From email: notification > app settings > Django DEFAULT_FROM_EMAIL
    from_email = (
        notification.get('from_email', '') or 
        app_settings.default_from_email or 
        getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@formbuilder.local')
    )
    
    reply_to = notification.get('reply_to', '')
    bcc = notification.get('bcc', '')
    
    # Build from address
    if from_name:
        from_address = f'{from_name} <{from_email}>'
    else:
        from_address = from_email
    
    # Build reply-to list
    reply_to_list = [reply_to] if reply_to else None
    
    # CC handling
    cc = notification.get('cc', '')
    cc_list = [c.strip() for c in cc.split(',') if c.strip()] if cc else []
    
    # BCC handling
    bcc_list = [b.strip() for b in bcc.split(',') if b.strip()] if bcc else []
    
    # Handle file attachments
    attachments = []
    attachment_names = []
    if notification.get('attach_files'):
        attachments = get_response_attachments(response)
        attachment_names = [a[0] for a in attachments]
        logger.info(f"Including {len(attachments)} file attachment(s) in notification")
    
    # Build HTML email — use custom template if specified, otherwise default wrapper
    email_template_id = notification.get('email_template_id')
    custom_template = None
    
    if email_template_id:
        try:
            from apps.settings.models import EmailTemplate
            custom_template = EmailTemplate.objects.get(
                id=email_template_id, is_active=True, is_deleted=False
            )
            logger.debug(f"[NOTIF-SEND] Using custom email template '{custom_template.name}' (id={email_template_id})")
        except EmailTemplate.DoesNotExist:
            logger.warning(
                f"[NOTIF-SEND] Email template id={email_template_id} not found or inactive, "
                f"falling back to default wrapper"
            )
    
    if custom_template:
        # Use the custom template — replace {email_content} with the notification message
        html_body = custom_template.render(message)
        
        # Apply subject prefix if configured on the template
        if custom_template.subject_prefix:
            subject = f'{custom_template.subject_prefix} {subject}'
    else:
        # Default built-in HTML wrapper
        html_body = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin: 0; padding: 0; background-color: #f3f4f6; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;">
        <table role="presentation" style="width: 100%; border-collapse: collapse;">
            <tr>
                <td style="padding: 40px 20px;">
                    <table role="presentation" style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);">
                        <tr>
                            <td style="padding: 32px 40px;">
                                {message}
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 24px 40px; background-color: #f9fafb; border-top: 1px solid #e5e7eb;">
                                <p style="margin: 0; color: #6b7280; font-size: 12px; text-align: center;">
                                    This is an automated notification from Form Builder.
                                </p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    '''
    
    # Update log with email details
    log.subject = subject
    log.from_email = from_address
    log.reply_to = reply_to or ''
    log.metadata = {
        'cc': cc_list,
        'bcc': bcc_list,
        'auto_format': notification.get('auto_format', True),
        'attach_files': notification.get('attach_files', False),
        'attachments': attachment_names,
        'attachment_count': len(attachments),
        'send_to_type': send_to_type,
        'shared_connection': connection is not None,
        'email_template_id': email_template_id,
        'email_template_name': custom_template.name if custom_template else None,
    }
    
    logger.debug(
        f"[NOTIF-SEND] '{notification.get('name')}': from={from_address}, "
        f"to={recipients}, cc={cc_list}, bcc={bcc_list}, "
        f"reply_to={reply_to or 'none'}, attachments={len(attachments)}, "
        f"shared_connection={connection is not None}"
    )
    
    try:
        # Send email with proper To, CC, and BCC separation
        # Uses shared SMTP connection when provided (batch mode)
        send_start = time.time()
        success = send_email(
            to=recipients,
            subject=subject,
            body=message.replace('<p>', '\n').replace('</p>', '\n'),  # Plain text fallback
            html_body=html_body,
            from_email=from_address,
            reply_to=reply_to_list,
            cc=cc_list if cc_list else None,
            bcc=bcc_list if bcc_list else None,
            attachments=attachments if attachments else None,
            connection=connection
        )
        send_elapsed = (time.time() - send_start) * 1000
        
        if success:
            log.status = NotificationStatus.SENT
            log.sent_at = timezone.now()
            log.metadata['send_duration_ms'] = round(send_elapsed)
            logger.info(
                f"[NOTIF-SEND] Notification '{notification.get('name')}' sent to {recipients} "
                f"in {send_elapsed:.0f}ms (log_id={log.id})"
            )
        else:
            log.status = NotificationStatus.FAILED
            log.error_message = 'Email send returned False (fail_silently mode)'
            log.metadata['send_duration_ms'] = round(send_elapsed)
            logger.error(
                f"[NOTIF-SEND] Notification '{notification.get('name')}' send returned False "
                f"after {send_elapsed:.0f}ms (log_id={log.id})"
            )
        
        log.save()
        return {'success': success, 'log': log}
        
    except Exception as e:
        send_elapsed = (time.time() - send_start) * 1000
        log.status = NotificationStatus.FAILED
        log.error_message = f"{type(e).__name__}: {str(e)}"
        log.metadata['send_duration_ms'] = round(send_elapsed)
        log.metadata['error_type'] = type(e).__name__
        log.save()
        logger.error(
            f"[NOTIF-SEND] Notification '{notification.get('name')}' FAILED after {send_elapsed:.0f}ms: "
            f"{type(e).__name__}: {e} (log_id={log.id}, recipients={recipients})"
        )
        return {'success': False, 'log': log}


def process_form_notifications(form, response, answers: Dict[int, Any], event: str = 'submission') -> Dict[str, Any]:
    """
    Process all notifications for a form submission.
    
    @param form: Form instance
    @param response: FormResponse instance
    @param answers: Dict mapping question_id to answer value
    @param event: Event type (submission, save_draft, update)
    @return: Dict with results summary
    """
    from apps.responses.models import NotificationLog, NotificationStatus
    
    results = {
        'total': 0,
        'sent': 0,
        'skipped': 0,
        'failed': 0,
        'details': [],
        'log_ids': []
    }
    
    # Get notification configurations
    notifications = form.notification_config or []
    
    if not notifications:
        logger.debug(f"No notifications configured for form {form.id}")
        return results
    
    results['total'] = len(notifications)
    
    # Count how many notifications will actually need to send (for connection reuse decision)
    sendable_notifications = []
    for notification in notifications:
        name = notification.get('name', 'Unnamed')
        notification_event = notification.get('event', 'submission')
        
        # Check if notification is active
        if not notification.get('is_active', True):
            log = NotificationLog.objects.create(
                form=form,
                response=response,
                notification_name=name,
                notification_event=notification_event,
                status=NotificationStatus.SKIPPED,
                skip_reason='Notification is disabled'
            )
            results['skipped'] += 1
            results['details'].append({
                'name': name,
                'status': 'skipped',
                'reason': 'Notification is disabled',
                'log_id': log.id
            })
            results['log_ids'].append(log.id)
            continue
        
        # Check event type
        if notification_event != event:
            log = NotificationLog.objects.create(
                form=form,
                response=response,
                notification_name=name,
                notification_event=notification_event,
                status=NotificationStatus.SKIPPED,
                skip_reason=f'Event mismatch: expected {notification_event}, got {event}'
            )
            results['skipped'] += 1
            results['details'].append({
                'name': name,
                'status': 'skipped',
                'reason': f'Event mismatch: expected {notification_event}, got {event}',
                'log_id': log.id
            })
            results['log_ids'].append(log.id)
            continue
        
        # Evaluate conditional logic
        if notification.get('use_conditional_logic'):
            evaluator = ConditionalLogicEvaluator(answers)
            if not evaluator.evaluate(notification.get('conditional_logic', {})):
                log = NotificationLog.objects.create(
                    form=form,
                    response=response,
                    notification_name=name,
                    notification_event=notification_event,
                    status=NotificationStatus.SKIPPED,
                    skip_reason='Conditional logic not met',
                    metadata={'conditional_logic': notification.get('conditional_logic', {})}
                )
                results['skipped'] += 1
                results['details'].append({
                    'name': name,
                    'status': 'skipped',
                    'reason': 'Conditional logic not met',
                    'log_id': log.id
                })
                results['log_ids'].append(log.id)
                continue
        
        # This notification passed all checks — queue it for sending
        sendable_notifications.append(notification)
    
    # Open a single SMTP connection for all sendable notifications
    # This avoids repeated EHLO/STARTTLS/AUTH handshakes per email
    smtp_connection = None
    if sendable_notifications:
        logger.info(
            f"[NOTIF] Form {form.id}: {len(sendable_notifications)} notification(s) to send, "
            f"{results['skipped']} skipped. Opening shared SMTP connection..."
        )
        try:
            conn_start = time.time()
            smtp_connection = get_smtp_connection()
            smtp_connection.open()
            conn_elapsed = (time.time() - conn_start) * 1000
            logger.info(
                f"[NOTIF] Shared SMTP connection opened in {conn_elapsed:.0f}ms "
                f"for {len(sendable_notifications)} notification(s)"
            )
        except Exception as e:
            conn_elapsed = (time.time() - conn_start) * 1000
            logger.warning(
                f"[NOTIF] Failed to open shared SMTP connection after {conn_elapsed:.0f}ms "
                f"({type(e).__name__}: {e}). Each notification will open its own connection."
            )
            smtp_connection = None
    else:
        logger.info(
            f"[NOTIF] Form {form.id}: No sendable notifications "
            f"({results['skipped']} skipped, {results['total']} total)"
        )
    
    try:
        for idx, notification in enumerate(sendable_notifications, 1):
            name = notification.get('name', 'Unnamed')
            logger.info(
                f"[NOTIF] Sending notification {idx}/{len(sendable_notifications)}: "
                f"'{name}' (shared_conn={'yes' if smtp_connection else 'no'})"
            )
            
            notif_start = time.time()
            result = send_notification(notification, form, response, answers, connection=smtp_connection)
            notif_elapsed = (time.time() - notif_start) * 1000
            log = result.get('log')
            
            if log:
                results['log_ids'].append(log.id)
            
            if result.get('success'):
                results['sent'] += 1
                results['details'].append({
                    'name': name,
                    'status': 'sent',
                    'log_id': log.id if log else None
                })
                logger.info(
                    f"[NOTIF] Notification '{name}' sent successfully in {notif_elapsed:.0f}ms "
                    f"(log_id={log.id if log else 'N/A'})"
                )
            else:
                results['failed'] += 1
                error_reason = log.error_message if log else 'Unknown error'
                results['details'].append({
                    'name': name,
                    'status': 'failed',
                    'reason': error_reason,
                    'log_id': log.id if log else None
                })
                logger.error(
                    f"[NOTIF] Notification '{name}' FAILED after {notif_elapsed:.0f}ms: "
                    f"{error_reason} (log_id={log.id if log else 'N/A'})"
                )
    finally:
        # Always close the shared SMTP connection
        if smtp_connection:
            try:
                smtp_connection.close()
                logger.info("[NOTIF] Shared SMTP connection closed")
            except Exception as e:
                logger.warning(f"[NOTIF] Error closing shared SMTP connection: {type(e).__name__}: {e}")
    
    logger.info(f"Form {form.id} notifications: {results['sent']} sent, {results['skipped']} skipped, {results['failed']} failed")
    
    return results


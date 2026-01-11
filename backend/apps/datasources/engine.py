# =============================================================================
# Form Builder - DataSource Engine
# Created: 2025-12-07
# Updated: 2026-01-08
# Changes:
# - Added strict validation for datasource data structure (2026-01-08)
#   * Validates 'value' and 'label' fields exist in returned data
#   * Logs detailed warnings/errors for missing or empty fields
#   * test_connection() now returns validation errors/warnings for admin review
#   * No silent fallbacks - configuration issues must be fixed at source
# - Updated to use DatabaseConnection via connection_manager
# - Added support for where_clause in table-based queries
# - Improved error handling and logging
# Description: Engine for fetching data from DB and API sources
# =============================================================================
"""
DataSource engine for executing queries and API calls.

Supports:
- MySQL database queries via DatabaseConnection
- External REST API calls with various auth methods
- Response caching with TTL
- Cascading/parent-child filtering
"""

import time
import logging
import requests
from typing import List, Dict, Any, Optional
from django.utils import timezone

from .models import DataSource, DataSourceLog, DataSourceType, AuthType

logger = logging.getLogger(__name__)


class DataSourceEngine:
    """
    Engine for fetching options from data sources.
    
    Usage:
        engine = DataSourceEngine(datasource)
        options = engine.fetch_options(parent_value='USA')
    """
    
    def __init__(self, datasource: DataSource):
        """
        Initialize engine with a data source.
        
        @param datasource: DataSource model instance.
        """
        self.datasource = datasource
        self.max_retries = 3
        self.retry_delay = 1  # seconds
    
    def fetch_options(
        self, 
        parent_value: Optional[str] = None, 
        force_refresh: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Fetch options from the data source.
        
        @param parent_value: Value of parent field for cascading dropdowns.
        @param force_refresh: Force cache refresh even if valid.
        @return: List of option dicts with 'value' and 'label' keys.
        """
        # Check cache first (if no parent filtering)
        if not parent_value and not force_refresh and self.datasource.is_cache_valid():
            return self.datasource.cached_data
        
        start_time = time.time()
        options = []
        error_message = ''
        success = True
        
        try:
            if self.datasource.type == DataSourceType.DATABASE:
                options = self._fetch_from_database(parent_value)
            elif self.datasource.type == DataSourceType.API:
                options = self._fetch_from_api(parent_value)
            
            # Update cache (only for non-cascading queries)
            if not parent_value and self.datasource.cache_ttl > 0:
                self.datasource.cached_data = options
                self.datasource.last_cached = timezone.now()
                self.datasource.save(update_fields=['cached_data', 'last_cached'])
                
        except Exception as e:
            logger.error(f"DataSource fetch error [{self.datasource.id}]: {str(e)}")
            success = False
            error_message = str(e)
            options = []
        
        # Log the operation
        duration_ms = int((time.time() - start_time) * 1000)
        DataSourceLog.objects.create(
            datasource=self.datasource,
            success=success,
            duration_ms=duration_ms,
            record_count=len(options),
            error_message=error_message,
            parent_value=parent_value or ''
        )
        
        return options
    
    def _fetch_from_database(self, parent_value: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Execute database query to fetch options.
        
        Uses the DatabaseConnection model for credentials.
        
        @param parent_value: Value for parent column filtering.
        @return: List of option dicts.
        """
        from .connection_manager import get_connection_manager
        
        # Ensure we have a connection
        if not self.datasource.connection:
            raise ValueError("No database connection configured for this datasource")
        
        if not self.datasource.connection.is_active:
            raise ValueError("Database connection is not active")
        
        # Get connection manager
        conn_manager = get_connection_manager(self.datasource.connection)
        
        # Build query
        if self.datasource.allow_custom_query and self.datasource.db_query:
            # Use custom query (admin-approved)
            query = self.datasource.db_query
            params = []
            
            # Replace {parent_value} placeholder
            if '{parent_value}' in query:
                if parent_value:
                    query = query.replace('{parent_value}', '%s')
                    params.append(parent_value)
                else:
                    # No parent value - return empty for cascading
                    return []
        else:
            # Build query from table/columns
            query, params = self._build_table_query(parent_value)
            if query is None:
                return []
        
        # Execute query
        rows = conn_manager.execute_query(query, params)
        
        # Convert to options format
        value_col = self.datasource.value_column
        label_col = self.datasource.label_column
        
        logger.info(f"DataSource [{self.datasource.id}] Query returned {len(rows)} rows")
        if rows:
            logger.info(f"DataSource [{self.datasource.id}] First row keys: {list(rows[0].keys())}")
            logger.info(f"DataSource [{self.datasource.id}] First row: {rows[0]}")
        
        options = []
        for idx, row in enumerate(rows):
            # Case-insensitive lookup for 'value' and 'label'
            # Try lowercase first (standard), then check case-insensitive
            value = None
            label = None
            
            # Create case-insensitive key map
            key_map = {k.lower(): k for k in row.keys()}
            
            # Look for 'value' (case-insensitive)
            if 'value' in key_map:
                actual_key = key_map['value']
                value = row[actual_key]
            else:
                if idx == 0:  # Only warn once
                    logger.error(f"DataSource [{self.datasource.id}] Missing 'value' column! Available keys: {list(row.keys())}")
                    logger.error(f"DataSource [{self.datasource.id}] Your SQL query must use: SELECT ... AS value (lowercase)")
            
            # Look for 'label' (case-insensitive)
            if 'label' in key_map:
                actual_key = key_map['label']
                label = row[actual_key]
            else:
                if idx == 0:  # Only warn once
                    logger.error(f"DataSource [{self.datasource.id}] Missing 'label' column! Available keys: {list(row.keys())}")
                    logger.error(f"DataSource [{self.datasource.id}] Your SQL query must use: SELECT ... AS label (lowercase)")
            
            if value is None and idx < 3:
                logger.warning(f"DataSource [{self.datasource.id}] Row {idx}: 'value' is None. Row: {row}")
            if label is None and idx < 3:
                logger.warning(f"DataSource [{self.datasource.id}] Row {idx}: 'label' is None. Row: {row}")
            
            option = {
                'value': str(value) if value is not None else '',
                'label': str(label) if label is not None else ''
            }
            
            # Include all columns if return_all_columns is enabled
            if self.datasource.return_all_columns:
                # Convert all row values to strings for JSON serialization
                option['data'] = {k: str(v) if v is not None else '' for k, v in row.items()}
            
            options.append(option)
        
        logger.info(f"DataSource [{self.datasource.id}] Returning {len(options)} options")
        if options:
            logger.info(f"DataSource [{self.datasource.id}] First option: {options[0]}")
        
        return options
    
    def _build_table_query(self, parent_value: Optional[str] = None) -> tuple:
        """
        Build a SELECT query from table configuration.
        
        @param parent_value: Value for parent filtering.
        @return: Tuple of (query, params) or (None, None) if invalid.
        """
        if not self.datasource.db_table:
            raise ValueError("No table configured for this datasource")
        
        table = self.datasource.db_table
        value_col = self.datasource.value_column
        label_col = self.datasource.label_column
        
        if not value_col or not label_col:
            raise ValueError("Value and label columns are required")
        
        # Build SELECT
        if self.datasource.return_all_columns:
            # Return all columns, but ensure value and label are properly aliased
            query = f"SELECT *, `{value_col}` as value, `{label_col}` as label FROM `{table}`"
        else:
            # Only return value and label
            query = f"SELECT `{value_col}` as value, `{label_col}` as label FROM `{table}`"
        params = []
        
        # Build WHERE clause
        where_parts = []
        
        # Add static where clause if present
        if self.datasource.where_clause:
            where_parts.append(f"({self.datasource.where_clause})")
        
        # Add parent filter for cascading
        if self.datasource.parent_column and parent_value is not None:
            if parent_value:
                where_parts.append(f"`{self.datasource.parent_column}` = %s")
                params.append(parent_value)
            else:
                # Empty parent value for cascading - return empty
                return None, None
        
        if where_parts:
            query += " WHERE " + " AND ".join(where_parts)
        
        # Add ordering
        order_col = self.datasource.order_column or label_col
        query += f" ORDER BY `{order_col}`"
        
        return query, params
    
    def _fetch_from_api(self, parent_value: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Fetch options from external API.
        
        @param parent_value: Value for parent filtering (sent as query param).
        @return: List of option dicts.
        """
        url = self.datasource.api_url
        method = self.datasource.api_method
        headers = dict(self.datasource.api_headers or {})
        body = dict(self.datasource.api_body or {})
        
        # Add parent_value to request
        params = {}
        if parent_value:
            params['parent_value'] = parent_value
            body['parent_value'] = parent_value
        
        # Add authentication
        headers = self._add_auth_headers(headers)
        
        # Execute request with retries
        for attempt in range(self.max_retries):
            try:
                if method == 'GET':
                    response = requests.get(url, headers=headers, params=params, timeout=30)
                else:
                    response = requests.post(url, headers=headers, json=body, timeout=30)
                
                response.raise_for_status()
                data = response.json()
                
                # Extract options array from response
                options_data = self._extract_from_path(data, self.datasource.response_path)
                
                if not isinstance(options_data, list):
                    options_data = [options_data] if options_data else []
                
                # Map to value/label format
                options = []
                for item in options_data:
                    if isinstance(item, dict):
                        value = self._extract_from_path(item, self.datasource.value_path)
                        label = self._extract_from_path(item, self.datasource.label_path)
                    else:
                        value = label = str(item)
                    
                    options.append({
                        'value': str(value) if value is not None else '',
                        'label': str(label) if label is not None else ''
                    })
                
                return options
                
            except requests.exceptions.RequestException as e:
                if attempt < self.max_retries - 1:
                    logger.warning(f"API request attempt {attempt + 1} failed: {e}")
                    time.sleep(self.retry_delay * (attempt + 1))  # Exponential backoff
                else:
                    raise
        
        return []
    
    def _add_auth_headers(self, headers: Dict[str, str]) -> Dict[str, str]:
        """
        Add authentication headers based on auth_type.
        
        @param headers: Existing headers dict.
        @return: Updated headers dict.
        """
        auth_type = self.datasource.auth_type
        auth_config = self.datasource.auth_config or {}
        
        if auth_type == AuthType.API_KEY:
            # API key in header or query param
            key_name = auth_config.get('key_name', 'X-API-Key')
            key_value = auth_config.get('key_value', '')
            headers[key_name] = key_value
            
        elif auth_type == AuthType.BEARER:
            token = auth_config.get('token', '')
            headers['Authorization'] = f'Bearer {token}'
            
        elif auth_type == AuthType.BASIC:
            import base64
            username = auth_config.get('username', '')
            password = auth_config.get('password', '')
            credentials = base64.b64encode(f'{username}:{password}'.encode()).decode()
            headers['Authorization'] = f'Basic {credentials}'
            
        elif auth_type == AuthType.OAUTH2:
            # OAuth2 - use access_token (refresh handled separately)
            token = auth_config.get('access_token', '')
            headers['Authorization'] = f'Bearer {token}'
        
        return headers
    
    def _extract_from_path(self, data: Any, path: str) -> Any:
        """
        Extract value from nested dict using dot notation path.
        
        @param data: Source data (dict or list).
        @param path: Dot-notation path (e.g., "data.items" or "results[0].name").
        @return: Extracted value or None.
        """
        if not path:
            return data
        
        current = data
        for part in path.split('.'):
            if current is None:
                return None
            
            # Handle array index notation: items[0]
            if '[' in part:
                key, index = part.rstrip(']').split('[')
                if key and isinstance(current, dict):
                    current = current.get(key)
                if current and isinstance(current, list):
                    try:
                        current = current[int(index)]
                    except (IndexError, ValueError):
                        return None
            elif isinstance(current, dict):
                current = current.get(part)
            elif isinstance(current, list) and part.isdigit():
                try:
                    current = current[int(part)]
                except IndexError:
                    return None
            else:
                return None
        
        return current
    
    def test_connection(self) -> Dict[str, Any]:
        """
        Test the data source connection and validate data structure.
        
        @return: Dict with success status, sample data, warnings, and error if any.
        """
        try:
            options = self.fetch_options(force_refresh=True)
            
            # Validate data structure
            warnings = []
            errors = []
            
            if not options:
                warnings.append('No data returned from datasource')
            else:
                # Check first few items for structure issues
                for idx, item in enumerate(options[:5]):
                    if not isinstance(item, dict):
                        errors.append(f'Item {idx}: Not a dictionary (got {type(item).__name__})')
                        continue
                    
                    # Check required fields
                    if 'value' not in item:
                        errors.append(f'Item {idx}: Missing "value" field. Available fields: {list(item.keys())}')
                    elif item['value'] is None or item['value'] == '':
                        warnings.append(f'Item {idx}: "value" field is empty or None')
                    
                    if 'label' not in item:
                        errors.append(f'Item {idx}: Missing "label" field. Available fields: {list(item.keys())}')
                    elif item['label'] is None or item['label'] == '':
                        warnings.append(f'Item {idx}: "label" field is empty or None')
            
            # Build response
            has_errors = len(errors) > 0
            has_warnings = len(warnings) > 0
            
            if has_errors:
                status_message = f'⚠️ CONFIGURATION ERROR: {len(errors)} error(s) found'
            elif has_warnings:
                status_message = f'⚠️ {len(warnings)} warning(s) - data may not display correctly'
            else:
                status_message = f'✅ Successfully fetched {len(options)} records'
            
            return {
                'success': True,
                'has_errors': has_errors,
                'has_warnings': has_warnings,
                'record_count': len(options),
                'sample': options[:5] if options else [],
                'warnings': warnings,
                'errors': errors,
                'message': status_message
            }
        except Exception as e:
            logger.error(f"DataSource test failed [{self.datasource.id}]: {str(e)}")
            return {
                'success': False,
                'has_errors': True,
                'has_warnings': False,
                'record_count': 0,
                'sample': [],
                'warnings': [],
                'errors': [str(e)],
                'message': f'❌ Connection failed: {str(e)}'
            }


def get_options_for_question(question) -> List[Dict[str, Any]]:
    """
    Get options for a question with dynamic data source.
    
    @param question: Question model instance.
    @return: List of option dicts.
    """
    if not question.datasource_id:
        # Return static options
        return [{'value': opt.value, 'label': opt.label} for opt in question.options.all()]
    
    from .models import DataSource
    try:
        datasource = DataSource.objects.get(id=question.datasource_id)
        engine = DataSourceEngine(datasource)
        return engine.fetch_options()
    except DataSource.DoesNotExist:
        return []


def get_cascading_options(question, parent_value: str) -> List[Dict[str, Any]]:
    """
    Get cascading dropdown options filtered by parent value.
    
    @param question: Question model instance with datasource_id.
    @param parent_value: Selected value from parent dropdown.
    @return: List of option dicts filtered by parent.
    """
    if not question.datasource_id:
        return []
    
    from .models import DataSource
    try:
        datasource = DataSource.objects.get(id=question.datasource_id)
        engine = DataSourceEngine(datasource)
        return engine.fetch_options(parent_value=parent_value)
    except DataSource.DoesNotExist:
        return []

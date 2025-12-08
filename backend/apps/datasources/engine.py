# =============================================================================
# Form Builder - DataSource Engine
# Updated: 2025-12-07
# Description: Engine for fetching data from DB and API sources
# =============================================================================
"""
DataSource engine for executing queries and API calls.

Supports:
- MySQL database queries (raw SQL or table-based)
- External REST API calls with various auth methods
- Response caching with TTL
- Cascading/parent-child filtering
"""

import time
import logging
import requests
from typing import List, Dict, Any, Optional
from django.db import connection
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
        
        Args:
            datasource: DataSource model instance
        """
        self.datasource = datasource
        self.max_retries = 5
        self.retry_delay = 1  # seconds
    
    def fetch_options(self, parent_value: Optional[str] = None, force_refresh: bool = False) -> List[Dict[str, Any]]:
        """
        Fetch options from the data source.
        
        Args:
            parent_value: Value of parent field for cascading dropdowns
            force_refresh: Force cache refresh even if valid
            
        Returns:
            List of option dicts with 'value' and 'label' keys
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
            error_message=error_message
        )
        
        return options
    
    def _fetch_from_database(self, parent_value: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Execute database query to fetch options.
        
        Args:
            parent_value: Value for parent column filtering
            
        Returns:
            List of option dicts
        """
        # Build query
        if self.datasource.db_query:
            # Use custom query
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
            query = f"SELECT {self.datasource.value_column} as value, {self.datasource.label_column} as label"
            query += f" FROM {self.datasource.db_table}"
            params = []
            
            # Add parent filter for cascading
            if self.datasource.parent_column and parent_value:
                query += f" WHERE {self.datasource.parent_column} = %s"
                params.append(parent_value)
            
            # Add ordering
            if self.datasource.order_column:
                query += f" ORDER BY {self.datasource.order_column}"
            else:
                query += f" ORDER BY {self.datasource.label_column}"
        
        # Execute query with retries
        for attempt in range(self.max_retries):
            try:
                with connection.cursor() as cursor:
                    cursor.execute(query, params)
                    columns = [col[0] for col in cursor.description]
                    rows = cursor.fetchall()
                
                # Convert to list of dicts
                options = []
                for row in rows:
                    row_dict = dict(zip(columns, row))
                    options.append({
                        'value': str(row_dict.get('value', row_dict.get(self.datasource.value_column, ''))),
                        'label': str(row_dict.get('label', row_dict.get(self.datasource.label_column, '')))
                    })
                
                return options
                
            except Exception as e:
                if attempt < self.max_retries - 1:
                    logger.warning(f"DB query attempt {attempt + 1} failed: {e}")
                    time.sleep(self.retry_delay)
                else:
                    raise
        
        return []
    
    def _fetch_from_api(self, parent_value: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Fetch options from external API.
        
        Args:
            parent_value: Value for parent filtering (sent as query param)
            
        Returns:
            List of option dicts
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
        
        Args:
            headers: Existing headers dict
            
        Returns:
            Updated headers dict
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
        
        Args:
            data: Source data (dict or list)
            path: Dot-notation path (e.g., "data.items" or "results[0].name")
            
        Returns:
            Extracted value or None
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
        Test the data source connection.
        
        Returns:
            Dict with success status, sample data, and error if any
        """
        try:
            options = self.fetch_options(force_refresh=True)
            return {
                'success': True,
                'record_count': len(options),
                'sample': options[:5] if options else [],
                'message': f'Successfully fetched {len(options)} records'
            }
        except Exception as e:
            return {
                'success': False,
                'record_count': 0,
                'sample': [],
                'message': str(e)
            }


def get_options_for_question(question) -> List[Dict[str, Any]]:
    """
    Get options for a question with dynamic data source.
    
    Args:
        question: Question model instance
        
    Returns:
        List of option dicts
    """
    if not question.datasource:
        # Return static options
        return [{'value': opt.value, 'label': opt.label} for opt in question.options.all()]
    
    engine = DataSourceEngine(question.datasource)
    return engine.fetch_options()


def get_cascading_options(question, parent_value: str) -> List[Dict[str, Any]]:
    """
    Get cascading dropdown options filtered by parent value.
    
    Args:
        question: Question model instance with datasource
        parent_value: Selected value from parent dropdown
        
    Returns:
        List of option dicts filtered by parent
    """
    if not question.datasource:
        return []
    
    engine = DataSourceEngine(question.datasource)
    return engine.fetch_options(parent_value=parent_value)

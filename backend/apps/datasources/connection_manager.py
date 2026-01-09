# =============================================================================
# Form Builder - Database Connection Manager
# Created: 2025-12-23
# Description: Manages database connections for dynamic datasources
# =============================================================================
"""
Database connection manager for dynamic datasources.

Provides secure connections to external databases configured by admins.
Uses MySQL-specific connection handling (expandable to other DBs later).
"""

import logging
import time
from contextlib import contextmanager
from typing import Dict, List, Any, Optional, Generator

from django.conf import settings

from .models import DatabaseConnection

logger = logging.getLogger(__name__)


class ConnectionError(Exception):
    """Raised when database connection fails."""
    pass


class QueryError(Exception):
    """Raised when query execution fails."""
    pass


class MySQLConnectionManager:
    """
    Manager for MySQL database connections.
    
    Creates connections on-demand using DatabaseConnection model credentials.
    Connections are not pooled - each fetch creates a new connection.
    This is simpler and safer for infrequent datasource queries.
    """
    
    def __init__(self, connection_model: DatabaseConnection):
        """
        Initialize the connection manager.
        
        @param connection_model: DatabaseConnection model instance.
        """
        self.connection_model = connection_model
        self.query_timeout = connection_model.query_timeout
        self.max_rows = connection_model.max_rows
    
    @contextmanager
    def get_connection(self) -> Generator:
        """
        Context manager for getting a database connection.
        
        @yields: MySQLdb connection object.
        @raises: ConnectionError if connection fails.
        """
        import MySQLdb
        
        conn = None
        try:
            conn = MySQLdb.connect(
                host=self.connection_model.host,
                port=self.connection_model.port,
                db=self.connection_model.database,
                user=self.connection_model.username,
                passwd=self.connection_model.get_decrypted_password(),
                charset='utf8mb4',
                connect_timeout=10,
                read_timeout=self.query_timeout,
                write_timeout=self.query_timeout,
            )
            yield conn
        except MySQLdb.Error as e:
            logger.error(f"MySQL connection error [{self.connection_model.name}]: {e}")
            raise ConnectionError(f"Failed to connect to database: {e}")
        finally:
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass
    
    def execute_query(
        self, 
        query: str, 
        params: Optional[List] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute a query and return results as list of dicts.
        
        @param query: SQL query to execute.
        @param params: Query parameters for parameterized queries.
        @param limit: Max rows to return (overrides model max_rows).
        @return: List of row dicts.
        @raises: QueryError if query fails.
        """
        effective_limit = limit or self.max_rows
        
        # Add LIMIT if not present and query is SELECT
        query_upper = query.upper().strip()
        if query_upper.startswith('SELECT') and 'LIMIT' not in query_upper:
            query = f"{query.rstrip(';')} LIMIT {effective_limit}"
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                start_time = time.time()
                cursor.execute(query, params or [])
                
                # Get column names
                columns = [col[0] for col in cursor.description] if cursor.description else []
                
                # Fetch rows
                rows = cursor.fetchall()
                
                duration_ms = int((time.time() - start_time) * 1000)
                logger.debug(
                    f"Query executed [{self.connection_model.name}]: "
                    f"{len(rows)} rows in {duration_ms}ms"
                )
                
                # Convert to list of dicts
                return [dict(zip(columns, row)) for row in rows]
                
            except Exception as e:
                logger.error(f"Query error [{self.connection_model.name}]: {e}")
                raise QueryError(f"Query execution failed: {e}")
            finally:
                cursor.close()
    
    def test_connection(self) -> Dict[str, Any]:
        """
        Test the database connection.
        
        @return: Dict with success status and message.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                cursor.close()
            
            return {
                'success': True,
                'message': f'Successfully connected to {self.connection_model.database}'
            }
        except Exception as e:
            return {
                'success': False,
                'message': str(e)
            }
    
    def list_tables(self) -> List[str]:
        """
        List all tables in the database.
        
        @return: List of table names.
        """
        query = "SHOW TABLES"
        rows = self.execute_query(query)
        
        # SHOW TABLES returns rows with a single column named 'Tables_in_<dbname>'
        if rows:
            # Get the first column value from each row
            return [list(row.values())[0] for row in rows]
        return []
    
    def list_columns(self, table_name: str) -> List[Dict[str, str]]:
        """
        List columns for a table.
        
        @param table_name: Name of the table.
        @return: List of column info dicts with 'name' and 'type'.
        """
        # Validate table name to prevent SQL injection
        if not self._is_valid_identifier(table_name):
            raise QueryError(f"Invalid table name: {table_name}")
        
        query = f"DESCRIBE `{table_name}`"
        rows = self.execute_query(query)
        
        return [
            {
                'name': row.get('Field', ''),
                'type': row.get('Type', ''),
                'nullable': row.get('Null', 'NO') == 'YES',
                'key': row.get('Key', ''),
            }
            for row in rows
        ]
    
    def _is_valid_identifier(self, name: str) -> bool:
        """
        Check if a name is a valid SQL identifier.
        
        @param name: Identifier to check.
        @return: True if valid, False otherwise.
        """
        import re
        # Only allow alphanumeric and underscore
        return bool(re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', name))


def get_connection_manager(connection: DatabaseConnection) -> MySQLConnectionManager:
    """
    Get the appropriate connection manager for a database connection.
    
    @param connection: DatabaseConnection model instance.
    @return: Connection manager instance.
    @raises: ValueError if db_type is not supported.
    """
    if connection.db_type == DatabaseConnection.DbType.MYSQL:
        return MySQLConnectionManager(connection)
    else:
        raise ValueError(f"Unsupported database type: {connection.db_type}")


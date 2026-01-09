# =============================================================================
# Form Builder - SQL Builder with Security
# Created: 2026-01-07
# Description: Secure SQL generation for INSERT/UPDATE/UPSERT/BULK operations
# =============================================================================
"""
SQL builder for database actions with security features.

Supports 4 operation types:
1. INSERT - Single row insertion
2. UPDATE - Update existing rows with WHERE clause
3. UPSERT - Insert or update (MySQL ON DUPLICATE KEY, PostgreSQL ON CONFLICT)
4. BULK INSERT - Multiple row insertion with limits

Security Features:
- Parameterized queries (SQL injection prevention)
- Column whitelist validation
- Table name validation
- Row limits for bulk operations
- No dynamic SQL execution (prepared statements only)

Usage:
    from apps.database_actions.sql_builder import SQLBuilder
    
    builder = SQLBuilder(db_type='mysql')
    sql, params = builder.build_insert(
        table='users',
        data={'email': 'test@example.com', 'name': 'John'},
        allowed_columns=['email', 'name', 'age']
    )
"""

import re
from typing import Any, Dict, List, Tuple, Optional
from apps.datasources.models import DatabaseConnection


class SQLBuilderError(Exception):
    """Raised when SQL building fails."""
    pass


class SQLBuilder:
    """
    Secure SQL builder for database actions.
    
    Generates parameterized SQL statements with security validations.
    """
    
    # Maximum rows for bulk operations
    MAX_BULK_ROWS = 1000
    
    # Valid identifier pattern (table names, column names)
    IDENTIFIER_PATTERN = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]*$')
    
    def __init__(self, db_type: str = 'mysql'):
        """
        Initialize SQL builder.
        
        @param db_type: Database type ('mysql' or 'postgresql').
        """
        self.db_type = db_type.lower()
        
        if self.db_type not in ('mysql', 'postgresql'):
            raise SQLBuilderError(f"Unsupported database type: {db_type}")
    
    # =========================================================================
    # VALIDATION & SECURITY
    # =========================================================================
    
    def validate_identifier(self, identifier: str, name: str = 'identifier') -> None:
        """
        Validate table/column name to prevent SQL injection.
        
        @param identifier: Table or column name.
        @param name: Name for error messages.
        @raises SQLBuilderError: If identifier is invalid.
        """
        if not identifier:
            raise SQLBuilderError(f"{name} cannot be empty")
        
        if not self.IDENTIFIER_PATTERN.match(identifier):
            raise SQLBuilderError(
                f"Invalid {name}: '{identifier}'. "
                "Must start with letter/underscore and contain only alphanumeric/underscore."
            )
    
    def validate_columns(self, columns: List[str], allowed_columns: List[str]) -> None:
        """
        Validate that all columns are in whitelist.
        
        @param columns: Columns to validate.
        @param allowed_columns: Whitelist of allowed columns.
        @raises SQLBuilderError: If any column is not allowed.
        """
        if not allowed_columns:
            # If no whitelist, allow all (trust admin configuration)
            return
        
        for col in columns:
            if col not in allowed_columns:
                raise SQLBuilderError(
                    f"Column '{col}' is not in allowed columns list. "
                    f"Allowed: {', '.join(allowed_columns)}"
                )
    
    def escape_identifier(self, identifier: str) -> str:
        """
        Escape identifier (table/column name) for safe SQL.
        
        @param identifier: Identifier to escape.
        @return: Escaped identifier.
        """
        self.validate_identifier(identifier)
        
        if self.db_type == 'mysql':
            return f"`{identifier}`"
        else:  # postgresql
            return f'"{identifier}"'
    
    # =========================================================================
    # INSERT OPERATION
    # =========================================================================
    
    def build_insert(
        self,
        table: str,
        data: Dict[str, Any],
        allowed_columns: Optional[List[str]] = None
    ) -> Tuple[str, List[Any]]:
        """
        Build INSERT statement.
        
        @param table: Target table name.
        @param data: Column-value pairs to insert.
        @param allowed_columns: Whitelist of allowed columns (optional).
        @return: Tuple of (SQL string, parameters list).
        @raises SQLBuilderError: If validation fails.
        """
        self.validate_identifier(table, 'table name')
        
        if not data:
            raise SQLBuilderError("INSERT requires at least one column")
        
        # Validate columns
        columns = list(data.keys())
        self.validate_columns(columns, allowed_columns or [])
        
        # Build SQL
        escaped_table = self.escape_identifier(table)
        escaped_columns = [self.escape_identifier(col) for col in columns]
        
        # Placeholders for parameterized query
        if self.db_type == 'mysql':
            placeholders = ['%s'] * len(columns)
        else:  # postgresql
            placeholders = [f'${i+1}' for i in range(len(columns))]
        
        sql = f"INSERT INTO {escaped_table} ({', '.join(escaped_columns)}) VALUES ({', '.join(placeholders)})"
        params = [data[col] for col in columns]
        
        return sql, params
    
    # =========================================================================
    # UPDATE OPERATION
    # =========================================================================
    
    def build_update(
        self,
        table: str,
        data: Dict[str, Any],
        where_conditions: List[Dict],
        allowed_columns: Optional[List[str]] = None
    ) -> Tuple[str, List[Any]]:
        """
        Build UPDATE statement with WHERE clause.
        
        @param table: Target table name.
        @param data: Column-value pairs to update.
        @param where_conditions: List of WHERE conditions.
        @param allowed_columns: Whitelist of allowed columns (optional).
        @return: Tuple of (SQL string, parameters list).
        @raises SQLBuilderError: If validation fails.
        """
        self.validate_identifier(table, 'table name')
        
        if not data:
            raise SQLBuilderError("UPDATE requires at least one column to update")
        
        if not where_conditions:
            raise SQLBuilderError("UPDATE requires WHERE conditions (safety check)")
        
        # Validate columns
        columns = list(data.keys())
        self.validate_columns(columns, allowed_columns or [])
        
        # Build SET clause
        escaped_table = self.escape_identifier(table)
        set_clauses = []
        params = []
        
        for idx, col in enumerate(columns):
            escaped_col = self.escape_identifier(col)
            if self.db_type == 'mysql':
                set_clauses.append(f"{escaped_col} = %s")
            else:  # postgresql
                set_clauses.append(f"{escaped_col} = ${idx + 1}")
            params.append(data[col])
        
        # Build WHERE clause
        where_sql, where_params = self._build_where_clause(
            where_conditions,
            start_param_idx=len(params)
        )
        params.extend(where_params)
        
        sql = f"UPDATE {escaped_table} SET {', '.join(set_clauses)} WHERE {where_sql}"
        
        return sql, params
    
    def _build_where_clause(
        self,
        conditions: List[Dict],
        start_param_idx: int = 0
    ) -> Tuple[str, List[Any]]:
        """
        Build WHERE clause from conditions.
        
        @param conditions: List of condition dicts with 'db_column', 'operator', 'value'.
        @param start_param_idx: Starting parameter index (for PostgreSQL).
        @return: Tuple of (WHERE SQL string, parameters list).
        @raises SQLBuilderError: If conditions are invalid.
        """
        if not conditions:
            raise SQLBuilderError("WHERE clause requires at least one condition")
        
        clauses = []
        params = []
        
        for idx, condition in enumerate(conditions):
            if 'db_column' not in condition:
                raise SQLBuilderError(f"WHERE condition {idx}: missing 'db_column'")
            
            col = condition['db_column']
            operator = condition.get('operator', 'equals')
            value = condition.get('value')
            
            self.validate_identifier(col, f"WHERE column '{col}'")
            escaped_col = self.escape_identifier(col)
            
            # Map operator to SQL
            sql_operator_map = {
                'equals': '=',
                'not_equals': '!=',
                'greater_than': '>',
                'less_than': '<',
                'greater_or_equal': '>=',
                'less_or_equal': '<=',
                'like': 'LIKE',
                'not_like': 'NOT LIKE',
            }
            
            if operator not in sql_operator_map:
                raise SQLBuilderError(f"Unsupported WHERE operator: {operator}")
            
            sql_op = sql_operator_map[operator]
            
            # Add placeholder
            if self.db_type == 'mysql':
                placeholder = '%s'
            else:  # postgresql
                placeholder = f'${start_param_idx + len(params) + 1}'
            
            clauses.append(f"{escaped_col} {sql_op} {placeholder}")
            params.append(value)
        
        # Join with AND
        where_sql = ' AND '.join(clauses)
        
        return where_sql, params
    
    # =========================================================================
    # UPSERT OPERATION
    # =========================================================================
    
    def build_upsert(
        self,
        table: str,
        data: Dict[str, Any],
        unique_keys: List[str],
        on_conflict: str = 'UPDATE',
        allowed_columns: Optional[List[str]] = None
    ) -> Tuple[str, List[Any]]:
        """
        Build UPSERT statement (INSERT with conflict handling).
        
        MySQL: INSERT ... ON DUPLICATE KEY UPDATE
        PostgreSQL: INSERT ... ON CONFLICT DO UPDATE
        
        @param table: Target table name.
        @param data: Column-value pairs to insert/update.
        @param unique_keys: Columns that define uniqueness.
        @param on_conflict: 'UPDATE' or 'IGNORE'.
        @param allowed_columns: Whitelist of allowed columns (optional).
        @return: Tuple of (SQL string, parameters list).
        @raises SQLBuilderError: If validation fails.
        """
        self.validate_identifier(table, 'table name')
        
        if not data:
            raise SQLBuilderError("UPSERT requires at least one column")
        
        if not unique_keys:
            raise SQLBuilderError("UPSERT requires unique_keys for conflict detection")
        
        if on_conflict not in ('UPDATE', 'IGNORE'):
            raise SQLBuilderError(f"Invalid on_conflict: {on_conflict} (must be UPDATE or IGNORE)")
        
        # Validate columns
        columns = list(data.keys())
        self.validate_columns(columns, allowed_columns or [])
        self.validate_columns(unique_keys, allowed_columns or [])
        
        # Build INSERT part (same as regular INSERT)
        insert_sql, insert_params = self.build_insert(table, data, allowed_columns)
        
        # Build conflict handling based on database type
        if self.db_type == 'mysql':
            return self._build_upsert_mysql(
                insert_sql, insert_params, data, unique_keys, on_conflict
            )
        else:  # postgresql
            return self._build_upsert_postgresql(
                insert_sql, insert_params, data, unique_keys, on_conflict
            )
    
    def _build_upsert_mysql(
        self,
        insert_sql: str,
        insert_params: List[Any],
        data: Dict[str, Any],
        unique_keys: List[str],
        on_conflict: str
    ) -> Tuple[str, List[Any]]:
        """
        Build MySQL UPSERT using ON DUPLICATE KEY UPDATE.
        
        @param insert_sql: Base INSERT statement.
        @param insert_params: INSERT parameters.
        @param data: Column-value pairs.
        @param unique_keys: Unique columns (for documentation).
        @param on_conflict: 'UPDATE' or 'IGNORE'.
        @return: Tuple of (SQL string, parameters list).
        """
        if on_conflict == 'IGNORE':
            # MySQL: INSERT IGNORE
            sql = insert_sql.replace('INSERT INTO', 'INSERT IGNORE INTO')
            return sql, insert_params
        
        # on_conflict == 'UPDATE'
        # Build ON DUPLICATE KEY UPDATE clause
        update_clauses = []
        params = insert_params.copy()
        
        # Update all columns except unique keys (they define the conflict)
        for col, value in data.items():
            if col not in unique_keys:
                escaped_col = self.escape_identifier(col)
                update_clauses.append(f"{escaped_col} = %s")
                params.append(value)
        
        if not update_clauses:
            # All columns are unique keys, nothing to update
            # Just do INSERT IGNORE
            sql = insert_sql.replace('INSERT INTO', 'INSERT IGNORE INTO')
            return sql, insert_params
        
        sql = f"{insert_sql} ON DUPLICATE KEY UPDATE {', '.join(update_clauses)}"
        
        return sql, params
    
    def _build_upsert_postgresql(
        self,
        insert_sql: str,
        insert_params: List[Any],
        data: Dict[str, Any],
        unique_keys: List[str],
        on_conflict: str
    ) -> Tuple[str, List[Any]]:
        """
        Build PostgreSQL UPSERT using ON CONFLICT.
        
        @param insert_sql: Base INSERT statement.
        @param insert_params: INSERT parameters.
        @param data: Column-value pairs.
        @param unique_keys: Unique columns for conflict detection.
        @param on_conflict: 'UPDATE' or 'IGNORE'.
        @return: Tuple of (SQL string, parameters list).
        """
        # Build conflict target
        escaped_unique_keys = [self.escape_identifier(key) for key in unique_keys]
        conflict_target = f"({', '.join(escaped_unique_keys)})"
        
        if on_conflict == 'IGNORE':
            # PostgreSQL: ON CONFLICT DO NOTHING
            sql = f"{insert_sql} ON CONFLICT {conflict_target} DO NOTHING"
            return sql, insert_params
        
        # on_conflict == 'UPDATE'
        # Build DO UPDATE SET clause
        update_clauses = []
        params = insert_params.copy()
        
        param_idx = len(insert_params)
        
        for col, value in data.items():
            if col not in unique_keys:
                escaped_col = self.escape_identifier(col)
                param_idx += 1
                update_clauses.append(f"{escaped_col} = ${param_idx}")
                params.append(value)
        
        if not update_clauses:
            # All columns are unique keys, nothing to update
            sql = f"{insert_sql} ON CONFLICT {conflict_target} DO NOTHING"
            return sql, insert_params
        
        sql = f"{insert_sql} ON CONFLICT {conflict_target} DO UPDATE SET {', '.join(update_clauses)}"
        
        return sql, params
    
    # =========================================================================
    # BULK INSERT OPERATION
    # =========================================================================
    
    def build_bulk_insert(
        self,
        table: str,
        rows: List[Dict[str, Any]],
        allowed_columns: Optional[List[str]] = None,
        max_rows: Optional[int] = None
    ) -> Tuple[str, List[Any]]:
        """
        Build BULK INSERT statement.
        
        @param table: Target table name.
        @param rows: List of row dicts (column-value pairs).
        @param allowed_columns: Whitelist of allowed columns (optional).
        @param max_rows: Maximum rows to insert (default MAX_BULK_ROWS).
        @return: Tuple of (SQL string, parameters list).
        @raises SQLBuilderError: If validation fails or too many rows.
        """
        self.validate_identifier(table, 'table name')
        
        if not rows:
            raise SQLBuilderError("BULK INSERT requires at least one row")
        
        # Enforce row limit
        max_rows = max_rows or self.MAX_BULK_ROWS
        if len(rows) > max_rows:
            raise SQLBuilderError(
                f"BULK INSERT exceeds row limit: {len(rows)} > {max_rows}. "
                "Split into multiple operations or increase limit."
            )
        
        # Get columns from first row
        columns = list(rows[0].keys())
        
        if not columns:
            raise SQLBuilderError("BULK INSERT requires at least one column")
        
        # Validate all rows have same columns
        for idx, row in enumerate(rows):
            if list(row.keys()) != columns:
                raise SQLBuilderError(
                    f"Row {idx} has different columns. "
                    "All rows must have identical column structure."
                )
        
        # Validate columns
        self.validate_columns(columns, allowed_columns or [])
        
        # Build SQL
        escaped_table = self.escape_identifier(table)
        escaped_columns = [self.escape_identifier(col) for col in columns]
        
        # Build value placeholders
        value_groups = []
        params = []
        
        for row_idx, row in enumerate(rows):
            if self.db_type == 'mysql':
                placeholders = ['%s'] * len(columns)
            else:  # postgresql
                start_idx = row_idx * len(columns)
                placeholders = [f'${start_idx + i + 1}' for i in range(len(columns))]
            
            value_groups.append(f"({', '.join(placeholders)})")
            params.extend([row[col] for col in columns])
        
        sql = f"INSERT INTO {escaped_table} ({', '.join(escaped_columns)}) VALUES {', '.join(value_groups)}"
        
        return sql, params
    
    # =========================================================================
    # UTILITY METHODS
    # =========================================================================
    
    def get_parameter_style(self) -> str:
        """
        Get parameter style for this database type.
        
        @return: 'qmark' for MySQL (%s), 'numeric' for PostgreSQL ($1, $2).
        """
        return 'qmark' if self.db_type == 'mysql' else 'numeric'
    
    def format_sql_preview(self, sql: str, params: List[Any]) -> str:
        """
        Format SQL with parameters for preview (NOT for execution).
        
        @param sql: SQL statement with placeholders.
        @param params: Parameter values.
        @return: SQL with parameters substituted (for display only).
        """
        # WARNING: This is for display only, never use for actual execution!
        preview = sql
        
        for param in params:
            # Format param value
            if param is None:
                param_str = 'NULL'
            elif isinstance(param, str):
                param_str = f"'{param}'"
            elif isinstance(param, (int, float)):
                param_str = str(param)
            else:
                param_str = f"'{str(param)}'"
            
            # Replace first placeholder
            if self.db_type == 'mysql':
                preview = preview.replace('%s', param_str, 1)
            else:  # postgresql
                # Replace $1, $2, etc.
                import re
                match = re.search(r'\$\d+', preview)
                if match:
                    preview = preview.replace(match.group(), param_str, 1)
        
        return preview


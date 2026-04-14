"""SQL statement builders.

Responsibility: Build safe SQL strings for common DDL/DML operations.
Usage: Use to avoid ad-hoc SQL string assembly in examples and tooling.
Boundary: Does not execute SQL or manage connections.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'append_where_clause',
    'build_create_table_sql',
    'build_delete_all_sql',
    'build_drop_table_sql',
    'build_insert_sql',
    'build_replace_sql',
    'build_select_literal_sql',
    'build_select_sql',
    'build_where_clause',
    'build_where_comparison',
    'build_where_equal',
    'build_where_in',
    'build_where_like',
    'normalize_identifier',
]

# ============================================================================
# Types and Constants
# ============================================================================

_IDENTIFIER_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*(?:\\.[A-Za-z_][A-Za-z0-9_]*)*$')
_SELECT_WILDCARD_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*\.\*$')
_NUMERIC_LITERAL_RE = re.compile(r'^[0-9]+(?:\\.[0-9]+)?$')
_PLACEHOLDER_STYLES = {'qmark': '?', 'format': '%s', 'named': None}

# ============================================================================
# Public API
# ============================================================================


def normalize_identifier(value: str, *, field: str = 'identifier') -> str:
    """Normalize SQL identifiers."""
    value = normalize_non_empty_str(value, field=field)
    if not _IDENTIFIER_RE.match(value):
        raise ValueError(f'{field} must be a valid SQL identifier')
    return value


def build_drop_table_sql(
    table: str,
    *,
    if_exists: bool = True,
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build DROP TABLE SQL."""
    table = _format_identifier(
        table,
        field='table',
        quote=_resolve_quote(quote_identifiers, quote_char),
    )
    if if_exists:
        return f'DROP TABLE IF EXISTS {table}'
    return f'DROP TABLE {table}'


def build_create_table_sql(
    table: str,
    columns: Sequence[Tuple[str, str]],
    *,
    if_not_exists: bool = False,
    primary_key: Optional[Sequence[str]] = None,
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build CREATE TABLE SQL."""
    quote = _resolve_quote(quote_identifiers, quote_char)
    table = _format_identifier(table, field='table', quote=quote)
    if not columns:
        raise ValueError('columns must not be empty')
    column_defs: List[str] = []
    for name, type_spec in columns:
        col_name = _format_identifier(name, field='column', quote=quote)
        column_type = normalize_non_empty_str(type_spec, field='column_type')
        column_defs.append(f'{col_name} {column_type}')
    if primary_key:
        pk_cols = _format_identifiers(primary_key, field='primary_key', quote=quote)
        column_defs.append('PRIMARY KEY ({0})'.format(', '.join(pk_cols)))
    clause = 'CREATE TABLE'
    if if_not_exists:
        clause += ' IF NOT EXISTS'
    return '{0} {1} ({2})'.format(clause, table, ', '.join(column_defs))


def build_insert_sql(
    table: str,
    columns: Sequence[str],
    *,
    values: Optional[Sequence[str]] = None,
    placeholder_style: str = 'qmark',
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build INSERT INTO SQL."""
    quote = _resolve_quote(quote_identifiers, quote_char)
    table = _format_identifier(table, field='table', quote=quote)
    normalized_cols = _format_identifiers(columns, field='column', quote=quote)
    if values is None:
        placeholders = _resolve_placeholders(len(normalized_cols), placeholder_style, columns)
    else:
        if len(values) != len(normalized_cols):
            raise ValueError('values must match columns length')
        placeholders = ', '.join(normalize_non_empty_str(value, field='value') for value in values)
    # Identifiers/placeholders are normalized above; SQL string assembly is intentional.
    return 'INSERT INTO {0} ({1}) VALUES ({2})'.format(  # noqa: S608
        table,
        ', '.join(normalized_cols),
        placeholders,
    )


def build_replace_sql(
    table: str,
    columns: Sequence[str],
    *,
    values: Optional[Sequence[str]] = None,
    placeholder_style: str = 'format',
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build REPLACE INTO SQL."""
    quote = _resolve_quote(quote_identifiers, quote_char)
    table = _format_identifier(table, field='table', quote=quote)
    normalized_cols = _format_identifiers(columns, field='column', quote=quote)
    if values is None:
        placeholders = _resolve_placeholders(len(normalized_cols), placeholder_style, columns)
    else:
        if len(values) != len(normalized_cols):
            raise ValueError('values must match columns length')
        placeholders = ', '.join(normalize_non_empty_str(value, field='value') for value in values)
    # Identifiers/placeholders are normalized above; SQL string assembly is intentional.
    return 'REPLACE INTO {0} ({1}) VALUES ({2})'.format(  # noqa: S608
        table,
        ', '.join(normalized_cols),
        placeholders,
    )


def build_delete_all_sql(
    table: str,
    *,
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build DELETE FROM <table> SQL without predicates."""
    table = _format_identifier(
        table,
        field='table',
        quote=_resolve_quote(quote_identifiers, quote_char),
    )
    # Identifiers are normalized above; SQL string assembly is intentional.
    return f'DELETE FROM {table}'  # noqa: S608


def build_select_sql(
    table: str,
    columns: Sequence[str],
    *,
    order_by: Optional[Sequence[str]] = None,
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build SELECT SQL with optional ORDER BY."""
    quote = _resolve_quote(quote_identifiers, quote_char)
    table = _format_identifier(table, field='table', quote=quote)
    normalized_cols = _format_select_items(columns, quote=quote)
    # Identifiers are normalized above; SQL string assembly is intentional.
    sql = 'SELECT {0} FROM {1}'.format(', '.join(normalized_cols), table)  # noqa: S608
    if order_by:
        normalized_order = _format_identifiers(order_by, field='order_by', quote=quote)
        sql += ' ORDER BY {0}'.format(', '.join(normalized_order))
    return sql


def build_select_literal_sql(
    literal: str,
    *,
    alias: Optional[str] = None,
) -> str:
    """Build SELECT SQL for numeric literals."""
    literal = normalize_non_empty_str(literal, field='literal')
    if not _NUMERIC_LITERAL_RE.match(literal):
        raise ValueError('literal must be numeric')
    if alias:
        alias = normalize_identifier(alias, field='alias')
        return 'SELECT {0} AS {1}'.format(literal, alias)
    return 'SELECT {0}'.format(literal)


def build_where_comparison(
    column: str,
    operator: str,
    *,
    placeholder: str = '?',
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build WHERE clause fragment for comparisons."""
    quote = _resolve_quote(quote_identifiers, quote_char)
    column = _format_identifier(column, field='column', quote=quote)
    operator = normalize_non_empty_str(operator, field='operator')
    if operator not in ('=', '!=', '<>', '<', '<=', '>', '>='):
        raise ValueError('operator must be a comparison operator')
    placeholder = normalize_non_empty_str(placeholder, field='placeholder')
    return '{0} {1} {2}'.format(column, operator, placeholder)


def build_where_equal(
    column: str,
    *,
    placeholder: str = '?',
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build WHERE clause fragment for equality."""
    return build_where_comparison(
        column,
        '=',
        placeholder=placeholder,
        quote_identifiers=quote_identifiers,
        quote_char=quote_char,
    )


def build_where_like(
    column: str,
    *,
    placeholder: str = '?',
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build WHERE clause fragment for LIKE."""
    quote = _resolve_quote(quote_identifiers, quote_char)
    column = _format_identifier(column, field='column', quote=quote)
    placeholder = normalize_non_empty_str(placeholder, field='placeholder')
    return '{0} LIKE {1}'.format(column, placeholder)


def build_where_in(
    column: str,
    count: int,
    *,
    placeholder: str = '?',
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build WHERE clause fragment for IN lists."""
    quote = _resolve_quote(quote_identifiers, quote_char)
    column = _format_identifier(column, field='column', quote=quote)
    placeholders = _repeat_placeholder(placeholder, count)
    return '{0} IN ({1})'.format(column, placeholders)


def build_where_clause(clauses: Sequence[str]) -> str:
    """Build a WHERE clause from clause fragments."""
    if not clauses:
        raise ValueError('clauses must not be empty')
    normalized = [normalize_non_empty_str(value, field='clause') for value in clauses]
    return 'WHERE {0}'.format(' AND '.join(normalized))


def append_where_clause(sql: str, clauses: Sequence[str]) -> str:
    """Append a WHERE clause to a base SQL statement."""
    sql = normalize_non_empty_str(sql, field='sql')
    if not clauses:
        return sql
    return '{0} {1}'.format(sql, build_where_clause(clauses))


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_quote(enabled: bool, quote_char: str) -> Optional[str]:
    if not enabled:
        return None
    quote_char = normalize_non_empty_str(quote_char, field='quote_char')
    if len(quote_char) != 1:
        raise ValueError('quote_char must be a single character')
    return quote_char


def _format_identifier(value: str, *, field: str, quote: Optional[str] = None) -> str:
    normalized = normalize_identifier(value, field=field)
    if not quote:
        return normalized
    parts = normalized.split('.')
    return '.'.join('{0}{1}{0}'.format(quote, part) for part in parts)


def _format_identifiers(
    values: Sequence[str],
    *,
    field: str,
    quote: Optional[str] = None,
) -> List[str]:
    if not values:
        raise ValueError(f'{field} must not be empty')
    return [_format_identifier(value, field=field, quote=quote) for value in values]


def _format_select_items(values: Sequence[str], *, quote: Optional[str]) -> List[str]:
    if not values:
        raise ValueError('column must not be empty')
    normalized: List[str] = []
    for value in values:
        if value == '*':
            normalized.append(value)
            continue
        if _SELECT_WILDCARD_RE.match(value):
            if quote:
                table = value.split('.', 1)[0]
                normalized.append('{0}{1}{0}.*'.format(quote, table))
            else:
                normalized.append(value)
            continue
        normalized.append(_format_identifier(value, field='column', quote=quote))
    return normalized


def _repeat_placeholder(token: str, count: int) -> str:
    token = normalize_non_empty_str(token, field='placeholder')
    if count <= 0:
        raise ValueError('placeholder count must be positive')
    return ', '.join([token] * count)


def _resolve_placeholders(count: int, style: str, columns: Optional[Sequence[str]]) -> str:
    if count <= 0:
        raise ValueError('placeholder count must be positive')
    if style == 'named':
        if not columns:
            raise ValueError('named placeholders require columns')
        normalized = _format_identifiers(columns, field='column')
        return ', '.join(':{0}'.format(value) for value in normalized)
    token = _PLACEHOLDER_STYLES.get(style)
    if token is None:
        raise ValueError('placeholder_style must be qmark, format, or named')
    return ', '.join([token] * count)

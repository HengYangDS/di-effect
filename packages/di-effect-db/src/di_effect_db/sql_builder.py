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
    'build_create_table_sql',
    'build_delete_all_sql',
    'build_drop_table_sql',
    'build_insert_sql',
    'build_replace_sql',
    'build_select_sql',
    'normalize_identifier',
]

# ============================================================================
# Types and Constants
# ============================================================================

_IDENTIFIER_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*(?:\\.[A-Za-z_][A-Za-z0-9_]*)*$')
_SELECT_WILDCARD_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*\\.\\*$')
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
    placeholder_style: str = 'qmark',
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build INSERT INTO SQL."""
    quote = _resolve_quote(quote_identifiers, quote_char)
    table = _format_identifier(table, field='table', quote=quote)
    normalized_cols = _format_identifiers(columns, field='column', quote=quote)
    placeholders = _resolve_placeholders(len(normalized_cols), placeholder_style, columns)
    return 'INSERT INTO {0} ({1}) VALUES ({2})'.format(
        table,
        ', '.join(normalized_cols),
        placeholders,
    )


def build_replace_sql(
    table: str,
    columns: Sequence[str],
    *,
    placeholder_style: str = 'format',
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build REPLACE INTO SQL."""
    quote = _resolve_quote(quote_identifiers, quote_char)
    table = _format_identifier(table, field='table', quote=quote)
    normalized_cols = _format_identifiers(columns, field='column', quote=quote)
    placeholders = _resolve_placeholders(len(normalized_cols), placeholder_style, columns)
    return 'REPLACE INTO {0} ({1}) VALUES ({2})'.format(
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
    return f'DELETE FROM {table}'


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
    sql = 'SELECT {0} FROM {1}'.format(', '.join(normalized_cols), table)
    if order_by:
        normalized_order = _format_identifiers(order_by, field='order_by', quote=quote)
        sql += ' ORDER BY {0}'.format(', '.join(normalized_order))
    return sql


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

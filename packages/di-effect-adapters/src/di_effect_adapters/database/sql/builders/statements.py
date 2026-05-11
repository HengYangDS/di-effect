"""SQL statement builders.

Responsibility: Build normalized DDL and DML SQL statements.
Usage: Use to avoid ad-hoc statement assembly in adapters and examples.
Boundary: No SQL execution, clause composition, or package-root aggregation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_adapters.database.sql.syntax.formatting import format_identifier
from di_effect_adapters.database.sql.syntax.formatting import format_identifiers
from di_effect_adapters.database.sql.syntax.formatting import format_select_items
from di_effect_adapters.database.sql.syntax.formatting import resolve_quote
from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier
from di_effect_adapters.database.sql.syntax.literals import normalize_numeric_literal
from di_effect_adapters.database.sql.syntax.parameters import resolve_placeholders
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Public API
# ============================================================================


def build_drop_table_sql(
    table: str,
    *,
    if_exists: bool = True,
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build DROP TABLE SQL."""
    table = format_identifier(
        table,
        field='table',
        quote=resolve_quote(quote_identifiers, quote_char),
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
    quote = resolve_quote(quote_identifiers, quote_char)
    table = format_identifier(table, field='table', quote=quote)
    if not columns:
        raise ValueError('columns must not be empty')
    column_defs: List[str] = []
    for name, type_spec in columns:
        col_name = format_identifier(name, field='column', quote=quote)
        column_type = normalize_non_empty_str(type_spec, field='column_type')
        column_defs.append(f'{col_name} {column_type}')
    if primary_key:
        pk_cols = format_identifiers(primary_key, field='primary_key', quote=quote)
        column_defs.append('PRIMARY KEY ({})'.format(', '.join(pk_cols)))
    clause = 'CREATE TABLE'
    if if_not_exists:
        clause += ' IF NOT EXISTS'
    return '{} {} ({})'.format(clause, table, ', '.join(column_defs))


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
    quote = resolve_quote(quote_identifiers, quote_char)
    table = format_identifier(table, field='table', quote=quote)
    normalized_cols = format_identifiers(columns, field='column', quote=quote)
    if values is None:
        placeholders = resolve_placeholders(
            len(normalized_cols),
            placeholder_style,
            columns,
        )
    else:
        if len(values) != len(normalized_cols):
            raise ValueError('values must match columns length')
        placeholders = ', '.join(normalize_non_empty_str(value, field='value') for value in values)
    # Identifiers/placeholders are normalized above; SQL string assembly is intentional.
    return 'INSERT INTO {} ({}) VALUES ({})'.format(  # noqa: S608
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
    quote = resolve_quote(quote_identifiers, quote_char)
    table = format_identifier(table, field='table', quote=quote)
    normalized_cols = format_identifiers(columns, field='column', quote=quote)
    if values is None:
        placeholders = resolve_placeholders(
            len(normalized_cols),
            placeholder_style,
            columns,
        )
    else:
        if len(values) != len(normalized_cols):
            raise ValueError('values must match columns length')
        placeholders = ', '.join(normalize_non_empty_str(value, field='value') for value in values)
    # Identifiers/placeholders are normalized above; SQL string assembly is intentional.
    return 'REPLACE INTO {} ({}) VALUES ({})'.format(  # noqa: S608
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
    table = format_identifier(
        table,
        field='table',
        quote=resolve_quote(quote_identifiers, quote_char),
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
    quote = resolve_quote(quote_identifiers, quote_char)
    table = format_identifier(table, field='table', quote=quote)
    normalized_cols = format_select_items(columns, quote=quote)
    # Identifiers are normalized above; SQL string assembly is intentional.
    sql = 'SELECT {} FROM {}'.format(', '.join(normalized_cols), table)  # noqa: S608
    if order_by:
        normalized_order = format_identifiers(order_by, field='order_by', quote=quote)
        sql += ' ORDER BY {}'.format(', '.join(normalized_order))
    return sql


def build_select_literal_sql(
    literal: str,
    *,
    alias: Optional[str] = None,
) -> str:
    """Build SELECT SQL for numeric literals."""
    literal = normalize_numeric_literal(literal)
    if alias:
        alias = normalize_identifier(alias, field='alias')
        return f'SELECT {literal} AS {alias}'
    return f'SELECT {literal}'

"""SQL clause builders.

Responsibility: Build normalized WHERE clause fragments and clause wrappers.
Usage: Use to compose predicates without ad-hoc string concatenation.
Boundary: No full-statement DDL/DML assembly or SQL execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_adapters.database.sql.syntax.formatting import format_identifier
from di_effect_adapters.database.sql.syntax.formatting import resolve_quote
from di_effect_adapters.database.sql.syntax.parameters import repeat_placeholder
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Public API
# ============================================================================


def build_where_comparison(
    column: str,
    operator: str,
    *,
    placeholder: str = '?',
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build one WHERE clause fragment for comparisons."""
    quote = resolve_quote(quote_identifiers, quote_char)
    column = format_identifier(column, field='column', quote=quote)
    operator = normalize_non_empty_str(operator, field='operator')
    if operator not in ('=', '!=', '<>', '<', '<=', '>', '>='):
        raise ValueError('operator must be a comparison operator')
    placeholder = normalize_non_empty_str(placeholder, field='placeholder')
    return f'{column} {operator} {placeholder}'


def build_where_equal(
    column: str,
    *,
    placeholder: str = '?',
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build one WHERE equality fragment."""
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
    """Build one WHERE LIKE fragment."""
    quote = resolve_quote(quote_identifiers, quote_char)
    column = format_identifier(column, field='column', quote=quote)
    placeholder = normalize_non_empty_str(placeholder, field='placeholder')
    return f'{column} LIKE {placeholder}'


def build_where_in(
    column: str,
    count: int,
    *,
    placeholder: str = '?',
    quote_identifiers: bool = False,
    quote_char: str = '"',
) -> str:
    """Build one WHERE IN fragment."""
    quote = resolve_quote(quote_identifiers, quote_char)
    column = format_identifier(column, field='column', quote=quote)
    placeholders = repeat_placeholder(placeholder, count)
    return f'{column} IN ({placeholders})'


def build_where_clause(clauses: Sequence[str]) -> str:
    """Build one WHERE clause from normalized fragments."""
    if not clauses:
        raise ValueError('clauses must not be empty')
    normalized = [normalize_non_empty_str(value, field='clause') for value in clauses]
    return 'WHERE {}'.format(' AND '.join(normalized))


def append_where_clause(sql: str, clauses: Sequence[str]) -> str:
    """Append one WHERE clause to a base SQL statement."""
    sql = normalize_non_empty_str(sql, field='sql')
    if not clauses:
        return sql
    return f'{sql} {build_where_clause(clauses)}'

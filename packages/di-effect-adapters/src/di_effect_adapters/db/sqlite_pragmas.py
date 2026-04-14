"""SQLite pragma statement builders.

Responsibility: Build normalized SQLite PRAGMA SQL strings.
Usage: Import to construct PRAGMA statements or table_info queries.
Boundary: No database IO; string formatting only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_adapters.db.sql_builder import normalize_identifier

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_sqlite_pragma',
    'build_sqlite_table_info_sql',
]

# ============================================================================
# Public API
# ============================================================================


def build_sqlite_pragma(name: str, value: Optional[object] = None) -> str:
    """Build a SQLite PRAGMA statement.

    Args:
        name (str): PRAGMA name.
        value (Optional[object]): Optional pragma value.

    Returns:
        str: PRAGMA SQL statement.

    Raises:
        ValueError: If the pragma name or value is invalid.
    """
    try:
        name = normalize_identifier(name, field='pragma')
    except ValueError as exc:
        raise ValueError('pragma name is invalid') from exc
    if value is None:
        return 'PRAGMA {0}'.format(name)
    try:
        value_text = normalize_non_empty_str(str(value), field='pragma_value')
    except ValueError as exc:
        raise ValueError('pragma value is invalid') from exc
    return 'PRAGMA {0} = {1}'.format(name, value_text)


def build_sqlite_table_info_sql(table: str) -> str:
    """Build PRAGMA table_info SQL for a table.

    Args:
        table (str): Table name.

    Returns:
        str: PRAGMA table_info SQL.

    Raises:
        ValueError: If the table name is invalid.
    """
    try:
        table = normalize_identifier(table, field='table')
    except ValueError as exc:
        raise ValueError('table name is invalid') from exc
    return 'PRAGMA table_info({0})'.format(table)

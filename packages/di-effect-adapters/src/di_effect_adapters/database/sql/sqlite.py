"""SQLite pragma statement builders.

Responsibility: Build normalized SQLite PRAGMA SQL strings.
Usage: Import to construct PRAGMA statements or table_info queries.
Boundary: No database IO; string formatting only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Public API
# ============================================================================


def build_sqlite_pragma(name: str, value: Optional[object] = None) -> str:
    """Build a SQLite PRAGMA statement."""
    try:
        name = normalize_identifier(name, field='pragma')
    except ValueError as exc:
        raise ValueError('pragma name is invalid') from exc
    if value is None:
        return f'PRAGMA {name}'
    try:
        value_text = normalize_non_empty_str(str(value), field='pragma_value')
    except ValueError as exc:
        raise ValueError('pragma value is invalid') from exc
    return f'PRAGMA {name} = {value_text}'


def build_sqlite_table_info_sql(table: str) -> str:
    """Build PRAGMA table_info SQL for a table."""
    try:
        table = normalize_identifier(table, field='table')
    except ValueError as exc:
        raise ValueError('table name is invalid') from exc
    return f'PRAGMA table_info({table})'

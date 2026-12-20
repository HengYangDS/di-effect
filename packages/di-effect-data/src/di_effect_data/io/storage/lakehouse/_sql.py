"""SQL text shared by the lakehouse modules.

Responsibility: Render quoted names, string literals and date literals in DuckDB's dialect.
Usage: Internal to the lakehouse package.
Boundary: Text only; no connection.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date

# ============================================================================
# Private Helpers
# ============================================================================


def quoted(name: str) -> str:
    """Return an identifier ``plain_identifier`` accepted, quoted for DuckDB."""
    return f'"{name}"'


def literal(value: str) -> str:
    """Return a value as a quoted DuckDB string literal."""
    return "'" + value.replace("'", "''") + "'"


def date_literal(day: date) -> str:
    """Return a date as a DuckDB date literal."""
    return f"DATE '{day.isoformat()}'"

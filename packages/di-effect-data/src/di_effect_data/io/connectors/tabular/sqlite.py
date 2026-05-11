"""SQLite typing helpers shared by tabular connectors.

Responsibility: Infer SQLite column types from sample Python values.
Usage: Import when a connector materializes SQLite-compatible schemas.
Boundary: No SQL execution, row coercion, or file encoding.
"""

# ============================================================================
# Public API
# ============================================================================


def sqlite_type(value: object) -> str:
    """Return the SQLite type for a sample value."""
    if isinstance(value, bool):
        return 'INTEGER'
    if isinstance(value, int):
        return 'INTEGER'
    if isinstance(value, float):
        return 'REAL'
    return 'TEXT'

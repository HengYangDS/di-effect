"""SQLite connection helpers for di-effect (standard-library client).

Responsibility: Open a SQLite connection whose rows are addressable by column name.
Usage: Import to open a SQLite database file; the caller closes the connection.
Boundary: No statement building or execution beyond the connection itself.
"""

# ============================================================================
# Imports
# ============================================================================

import sqlite3

# ============================================================================
# Public API
# ============================================================================


def create_sqlite_connection(database: str) -> sqlite3.Connection:
    """Open a SQLite connection to the file named as given, returning `sqlite3.Row` rows."""
    if not database:
        message = "database must be a non-empty string"
        raise ValueError(message)
    conn = sqlite3.connect(database)
    conn.row_factory = sqlite3.Row
    return conn

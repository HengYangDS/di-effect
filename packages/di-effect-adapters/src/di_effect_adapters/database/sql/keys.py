"""SQL execution key constants.

Responsibility: Define canonical execution keys for SQL-related metadata settings.
Usage: Import when reading or writing SQL-related metadata.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Final

# ============================================================================
# Types and Constants
# ============================================================================

SQL_DIALECT: Final[str] = 'sql.dialect'
SQL_MODE: Final[str] = 'sql.mode'
SQL_PARAMS: Final[str] = 'sql.params'

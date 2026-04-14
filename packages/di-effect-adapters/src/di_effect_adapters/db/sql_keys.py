"""SQL metadata key constants.

Responsibility: Define canonical metadata keys for SQL execution settings.
Usage: Import when reading or writing SQL-related metadata.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Final

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SQL_DIALECT',
    'SQL_MODE',
    'SQL_PARAMS',
]

# ============================================================================
# Types and Constants
# ============================================================================

SQL_DIALECT: Final[str] = 'sql.dialect'
SQL_MODE: Final[str] = 'sql.mode'
SQL_PARAMS: Final[str] = 'sql.params'

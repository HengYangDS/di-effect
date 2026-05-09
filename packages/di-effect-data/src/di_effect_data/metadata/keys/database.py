"""Database-oriented metadata key constants.

Responsibility: Define canonical DolphinDB metadata keys for data-platform flows.
Usage: Import when reading or writing DolphinDB-oriented metadata.
Boundary: Constants only; no runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Final

# ============================================================================
# Types and Constants
# ============================================================================

DDB_TARGET_TABLE: Final[str] = 'ddb.target.table'
DDB_DATABASE: Final[str] = 'ddb.database'
DDB_PARAMS: Final[str] = 'ddb.params'
DDB_TABLE_TYPE: Final[str] = 'ddb.table.type'
DDB_TABLE_PARTITION: Final[str] = 'ddb.table.partition'
DDB_TABLE_OPTIONS: Final[str] = 'ddb.table.options'
DDB_PLUGIN_NAME: Final[str] = 'ddb.plugin.name'

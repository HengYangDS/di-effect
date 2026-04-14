"""Metadata key constants.

Responsibility: Define canonical metadata keys aligned with the policy registry.
Usage: Import to avoid hard-coded metadata key strings.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Final

from di_effect_adapters.db.sql_keys import SQL_DIALECT
from di_effect_adapters.db.sql_keys import SQL_MODE
from di_effect_adapters.db.sql_keys import SQL_PARAMS

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DDB_DATABASE',
    'DDB_PARAMS',
    'DDB_PLUGIN_NAME',
    'DDB_TABLE_OPTIONS',
    'DDB_TABLE_PARTITION',
    'DDB_TABLE_TYPE',
    'DDB_TARGET_TABLE',
    'PIPELINE_IR_HASH',
    'QUERY_IR_LOGICAL_HASH',
    'QUERY_IR_PHYSICAL_HASH',
    'RESOURCE_CID',
    'RESOURCE_PACK',
    'RESOURCE_TYPE',
    'RESOURCE_URI',
    'SQL_DIALECT',
    'SQL_MODE',
    'SQL_PARAMS',
]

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

RESOURCE_URI: Final[str] = 'resource.uri'
RESOURCE_TYPE: Final[str] = 'resource.type'
RESOURCE_PACK: Final[str] = 'resource.pack'
RESOURCE_CID: Final[str] = 'resource.cid'

PIPELINE_IR_HASH: Final[str] = 'pipeline.ir.hash'
QUERY_IR_LOGICAL_HASH: Final[str] = 'query.ir.logical.hash'
QUERY_IR_PHYSICAL_HASH: Final[str] = 'query.ir.physical.hash'

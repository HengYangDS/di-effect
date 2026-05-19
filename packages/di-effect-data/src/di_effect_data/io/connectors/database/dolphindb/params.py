"""DolphinDB connector parameter helpers.

Responsibility: Merge DolphinDB-specific metadata defaults into explicit connector params.
Usage: Import when a connector maps metadata fields into DolphinDB runtime params.
Boundary: No client execution, script dispatch, or generic metadata coercion.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import MutableMapping

from di_effect_data.metadata.keys.database import DDB_DATABASE
from di_effect_data.metadata.keys.database import DDB_PLUGIN_NAME
from di_effect_data.metadata.keys.database import DDB_TABLE_OPTIONS
from di_effect_data.metadata.keys.database import DDB_TABLE_PARTITION
from di_effect_data.metadata.keys.database import DDB_TABLE_TYPE
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE

# ============================================================================
# Types and Constants
# ============================================================================

_DDB_PARAM_KEYS = (
    DDB_DATABASE,
    DDB_TARGET_TABLE,
    DDB_TABLE_TYPE,
    DDB_TABLE_PARTITION,
    DDB_TABLE_OPTIONS,
    DDB_PLUGIN_NAME,
)

# ============================================================================
# Public API
# ============================================================================


def merge_ddb_params(
    metadata: Mapping[str, object],
    params: Mapping[str, object],
) -> MutableMapping[str, object]:
    """Merge DolphinDB metadata defaults without overriding explicit params."""
    merged = dict(params)
    for key in _DDB_PARAM_KEYS:
        if key in metadata and key not in merged:
            merged[key] = metadata.get(key)
    return merged

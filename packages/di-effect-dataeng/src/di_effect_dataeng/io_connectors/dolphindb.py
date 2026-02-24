"""DolphinDB connector helpers.

Responsibility: Read from DolphinDB sources via scripts.
Usage: Use when metadata targets DolphinDB.
Boundary: No client lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_data.metadata_keys import DDB_PARAMS
from di_effect_data.metadata_keys import DDB_SCRIPT_PATH
from di_effect_dataeng.io_connectors.base import _merge_ddb_params
from di_effect_dataeng.io_connectors.base import _resolve_params
from di_effect_db.dolphindb.client import DolphinDbClient

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'read_dolphindb_source',
]

# ============================================================================
# Public API
# ============================================================================


def read_dolphindb_source(
    metadata: Mapping[str, object],
    *,
    client: Optional[DolphinDbClient] = None,
) -> object:
    """Read from DolphinDB via a script path and client."""
    script_path = metadata.get(DDB_SCRIPT_PATH) or metadata.get('source.script.path')
    params = (
        _resolve_params(metadata, DDB_PARAMS)
        if DDB_PARAMS in metadata
        else _resolve_params(metadata, 'source.params')
    )
    params = _merge_ddb_params(metadata, params)
    if client is None:
        raise ValueError('dolphindb source requires client')
    if not script_path:
        message = 'dolphindb source requires {0}'.format(DDB_SCRIPT_PATH)
        raise ValueError(message)
    return client.run_script(str(script_path), params)

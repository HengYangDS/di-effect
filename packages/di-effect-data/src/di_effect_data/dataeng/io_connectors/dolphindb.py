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
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.dataeng.io_connectors.base import _merge_ddb_params
from di_effect_data.dataeng.io_connectors.base import _resolve_params
from di_effect_adapters.db.dolphindb.client import DolphinDbClient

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
    """Read from DolphinDB via a script path and client.

    Args:
        metadata (Mapping[str, object]): Source metadata describing the DolphinDB script resource.
        client (Optional[DolphinDbClient]): Optional client override used to execute the script.

    Returns:
        object: Result returned by the DolphinDB client.

    Raises:
        ValueError: If required metadata or a client is missing, or the resource type is invalid.
    """
    script_path = metadata.get(RESOURCE_URI)
    params = (
        _resolve_params(metadata, DDB_PARAMS)
        if DDB_PARAMS in metadata
        else _resolve_params(metadata, 'source.params')
    )
    params = _merge_ddb_params(metadata, params)
    if client is None:
        raise ValueError('dolphindb source requires client')
    if not script_path:
        message = 'dolphindb source requires {0}'.format(RESOURCE_URI)
        raise ValueError(message)
    resource_type = metadata.get(RESOURCE_TYPE)
    if resource_type is not None and str(resource_type) != 'ddb':
        raise ValueError('resource.type must be ddb for dolphindb source')
    return client.run_script(str(script_path), params)

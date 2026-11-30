"""DolphinDB source connector.

Responsibility: Read from DolphinDB sources via canonical resource URIs.
Usage: Use when metadata targets DolphinDB source execution.
Boundary: No client lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_adapters.database.dolphindb.sessions.protocol import DolphinDbClient
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.database.dolphindb.params import merge_ddb_params
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.metadata.keys.database import DDB_PARAMS
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_DDB
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_stdlib.resources.resolver import is_resource_uri

# ============================================================================
# Public API
# ============================================================================


def read_dolphindb_source(
    metadata: Mapping[str, object],
    *,
    client: DolphinDbClient | None = None,
) -> object:
    """Read from DolphinDB via a resource URI and client."""
    resource_uri = metadata.get(RESOURCE_URI)
    params = (
        resolve_params(metadata, DDB_PARAMS)
        if DDB_PARAMS in metadata
        else resolve_params(metadata, SOURCE_PARAMS_KEY)
    )
    params = merge_ddb_params(metadata, params)
    if client is None:
        raise ValueError("dolphindb source requires client")
    if not resource_uri:
        message = f"dolphindb source requires {RESOURCE_URI}"
        raise ValueError(message)
    if not isinstance(resource_uri, str) or not is_resource_uri(resource_uri):
        msg = f"{RESOURCE_URI} must be a res:// URI for dolphindb source"
        raise ValueError(msg)
    resource_type = metadata.get(RESOURCE_TYPE)
    if resource_type is not None and str(resource_type) != RESOURCE_TYPE_DDB:
        message = f"{RESOURCE_TYPE} must be {RESOURCE_TYPE_DDB} for dolphindb source"
        raise ValueError(message)
    result = client.run_script(resource_uri, params)
    if result is None:
        message = f"dolphindb source script returned no result: {resource_uri}"
        raise ValueError(message)
    return result

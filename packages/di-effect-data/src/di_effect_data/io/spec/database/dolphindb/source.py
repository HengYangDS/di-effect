"""DolphinDB source spec builder.

Responsibility: Build DolphinDB source specs for pipeline metadata.
Usage: Use when describing DolphinDB source IO in pipeline specs.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.semantics import CONNECTOR_DOLPHINDB
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.io.spec.parameters import merge_params
from di_effect_data.metadata.keys.database import DDB_DATABASE
from di_effect_data.metadata.keys.database import DDB_PARAMS
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_DDB
from di_effect_data.metadata.keys.resource import RESOURCE_URI

# ============================================================================
# Public API
# ============================================================================


def dolphindb_source(
    *,
    resource_uri: str,
    target_table: str,
    database: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
    ddb_params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build a DolphinDB source spec."""
    resolved_uri = normalize_non_empty_str(resource_uri, field=RESOURCE_URI)
    payload: Dict[str, object] = {
        SOURCE_TYPE_KEY: CONNECTOR_DOLPHINDB,
        RESOURCE_URI: resolved_uri,
        RESOURCE_TYPE: RESOURCE_TYPE_DDB,
    }
    payload[DDB_TARGET_TABLE] = normalize_non_empty_str(target_table, field=DDB_TARGET_TABLE)
    if database is not None:
        payload[DDB_DATABASE] = normalize_non_empty_str(database, field=DDB_DATABASE)
    merged = merge_params(params)
    if merged:
        payload[SOURCE_PARAMS_KEY] = merged
    if ddb_params:
        payload[DDB_PARAMS] = dict(ddb_params)
    return payload

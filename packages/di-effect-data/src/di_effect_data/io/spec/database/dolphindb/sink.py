"""DolphinDB sink spec builder.

Responsibility: Build DolphinDB sink specs for pipeline metadata.
Usage: Use when describing DolphinDB sink IO in pipeline specs.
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
from di_effect_data.io.connectors.semantics import SINK_DATABASE_KEY
from di_effect_data.io.connectors.semantics import SINK_MODE_KEY
from di_effect_data.io.connectors.semantics import SINK_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SINK_PATH_KEY
from di_effect_data.io.connectors.semantics import SINK_TABLE_KEY
from di_effect_data.io.connectors.semantics import SINK_TYPE_KEY
from di_effect_data.io.spec.parameters import merge_params
from di_effect_data.metadata.keys.database import DDB_PLUGIN_NAME
from di_effect_data.metadata.keys.database import DDB_TABLE_OPTIONS
from di_effect_data.metadata.keys.database import DDB_TABLE_PARTITION
from di_effect_data.metadata.keys.database import DDB_TABLE_TYPE

# ============================================================================
# Public API
# ============================================================================


def dolphindb_sink(
    *,
    database: str,
    table: str,
    path: Optional[str] = None,
    mode: Optional[str] = None,
    table_type: Optional[str] = None,
    table_partition: Optional[Mapping[str, object]] = None,
    table_options: Optional[Mapping[str, object]] = None,
    plugin_name: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build a DolphinDB sink spec."""
    payload: Dict[str, object] = {
        SINK_TYPE_KEY: CONNECTOR_DOLPHINDB,
        SINK_DATABASE_KEY: normalize_non_empty_str(database, field=SINK_DATABASE_KEY),
        SINK_TABLE_KEY: normalize_non_empty_str(table, field=SINK_TABLE_KEY),
    }
    if path is not None:
        payload[SINK_PATH_KEY] = normalize_non_empty_str(path, field=SINK_PATH_KEY)
    if mode is not None:
        payload[SINK_MODE_KEY] = normalize_non_empty_str(mode, field=SINK_MODE_KEY)
    if table_type is not None:
        payload[DDB_TABLE_TYPE] = normalize_non_empty_str(
            table_type,
            field=DDB_TABLE_TYPE,
            lower=True,
        )
    if table_partition is not None:
        payload[DDB_TABLE_PARTITION] = dict(table_partition)
    if table_options is not None:
        payload[DDB_TABLE_OPTIONS] = dict(table_options)
    if plugin_name is not None:
        payload[DDB_PLUGIN_NAME] = normalize_non_empty_str(
            plugin_name,
            field=DDB_PLUGIN_NAME,
        )
    merged = merge_params(params)
    if merged:
        payload[SINK_PARAMS_KEY] = merged
    return payload

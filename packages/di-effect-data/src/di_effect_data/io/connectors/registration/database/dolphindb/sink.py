"""DolphinDB sink-handler construction.

Responsibility: Build DolphinDB sink handlers for database connector registration.
Usage: Internal to `di_effect_data.io.connectors.registration.database.dolphindb.register`.
Boundary: No public registration API ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from di_effect_adapters.database.dolphindb.sessions.protocol import DolphinDbClient
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.database.dolphindb.params import merge_ddb_params
from di_effect_data.io.connectors.semantics import SINK_DATABASE_KEY
from di_effect_data.io.connectors.semantics import SINK_MODE_KEY
from di_effect_data.io.connectors.semantics import SINK_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SINK_PATH_KEY
from di_effect_data.io.connectors.semantics import SINK_TABLE_KEY
from di_effect_data.io.connectors.tabular.rows import count_rows
from di_effect_data.io.runtime.handlers import SinkHandler
from di_effect_data.metadata.keys.database import DDB_DATABASE
from di_effect_data.metadata.keys.database import DDB_PARAMS
from di_effect_data.metadata.keys.database import DDB_PLUGIN_NAME
from di_effect_data.metadata.keys.database import DDB_TABLE_OPTIONS
from di_effect_data.metadata.keys.database import DDB_TABLE_PARTITION
from di_effect_data.metadata.keys.database import DDB_TABLE_TYPE
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_DDB
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping

# ============================================================================
# Public API
# ============================================================================


def build_dolphindb_sink_handler(
    *,
    client: DolphinDbClient | None = None,
    writer: SinkHandler | None = None,
) -> SinkHandler:
    """Build one DolphinDB sink handler."""
    if writer is not None:
        return writer

    def _write(meta: Mapping[str, object], data: object) -> object:
        return _write_dolphindb_sink(meta, data, client=client)

    return _write


# ============================================================================
# Private Helpers
# ============================================================================


def _write_dolphindb_sink(
    meta: Mapping[str, object],
    data: object,
    *,
    client: DolphinDbClient | None,
) -> object:
    """Write one DolphinDB sink payload."""
    script_path = meta.get(RESOURCE_URI)
    params = (
        resolve_params(meta, DDB_PARAMS)
        if DDB_PARAMS in meta
        else resolve_params(meta, SINK_PARAMS_KEY)
    )
    params = merge_ddb_params(meta, params)
    if client is not None:
        if not script_path:
            message = f"dolphindb sink requires {RESOURCE_URI} when client is provided"
            raise ValueError(message)
        resource_type = meta.get(RESOURCE_TYPE)
        if resource_type is not None and str(resource_type) != RESOURCE_TYPE_DDB:
            message = f"{RESOURCE_TYPE} must be {RESOURCE_TYPE_DDB} for dolphindb sink"
            raise ValueError(message)
        if count_rows(data) == 0:
            return 0
        return client.run_script(str(script_path), params, data=data)
    sink_path = meta.get(SINK_PATH_KEY)
    if sink_path:
        payload = {
            "database": meta.get(SINK_DATABASE_KEY),
            "table": meta.get(SINK_TABLE_KEY),
            "mode": meta.get(SINK_MODE_KEY),
            "rows": data,
            "metadata": {
                key: meta.get(key)
                for key in (
                    DDB_DATABASE,
                    DDB_TARGET_TABLE,
                    DDB_TABLE_TYPE,
                    DDB_TABLE_PARTITION,
                    DDB_TABLE_OPTIONS,
                    DDB_PLUGIN_NAME,
                )
                if key in meta
            },
        }
        write_json_mapping(Path(str(sink_path)), payload, ensure_parent=True)
        return count_rows(data) or 0
    raise ValueError("dolphindb sink requires client or sink.path fallback")

"""DuckDB sink spec builder.

Responsibility: Build DuckDB sink specs for pipeline metadata.
Usage: Use when describing DuckDB sink IO in pipeline specs.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.semantics import CONNECTOR_DUCKDB
from di_effect_data.io.connectors.semantics import SINK_DATABASE_KEY
from di_effect_data.io.connectors.semantics import SINK_MODE_KEY
from di_effect_data.io.connectors.semantics import SINK_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SINK_TABLE_KEY
from di_effect_data.io.connectors.semantics import SINK_TYPE_KEY
from di_effect_data.io.spec.parameters import merge_params

# ============================================================================
# Public API
# ============================================================================


def duckdb_sink(
    *,
    table: str,
    database: str | None = None,
    mode: str | None = None,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build a DuckDB sink spec."""
    payload: dict[str, object] = {
        SINK_TYPE_KEY: CONNECTOR_DUCKDB,
        SINK_TABLE_KEY: normalize_identifier(table, field=SINK_TABLE_KEY),
    }
    if database is not None:
        payload[SINK_DATABASE_KEY] = normalize_non_empty_str(database, field=SINK_DATABASE_KEY)
    if mode is not None:
        payload[SINK_MODE_KEY] = normalize_non_empty_str(mode, field=SINK_MODE_KEY)
    merged = merge_params(params)
    if merged:
        payload[SINK_PARAMS_KEY] = merged
    return payload

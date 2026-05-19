"""DuckDB source spec builder.

Responsibility: Build DuckDB source specs for pipeline metadata.
Usage: Use when describing DuckDB source IO in pipeline specs.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier
from di_effect_data.io.connectors.semantics import CONNECTOR_DUCKDB
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TABLE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.io.spec.parameters import merge_params

# ============================================================================
# Public API
# ============================================================================


def duckdb_source(
    *,
    table: str | None = None,
    database: str | None = None,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build a DuckDB source spec."""
    payload: dict[str, object] = {SOURCE_TYPE_KEY: CONNECTOR_DUCKDB}
    if table is not None:
        payload[SOURCE_TABLE_KEY] = normalize_identifier(table, field=SOURCE_TABLE_KEY)
    merged = merge_params(params, database=database)
    if merged:
        payload[SOURCE_PARAMS_KEY] = merged
    return payload

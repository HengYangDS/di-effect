"""RDBMS sink spec builder.

Responsibility: Build relational sink specs for pipeline metadata.
Usage: Use when describing RDBMS sink IO in pipeline specs.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.semantics import CONNECTOR_RDBMS
from di_effect_data.io.connectors.semantics import SINK_MODE_KEY
from di_effect_data.io.connectors.semantics import SINK_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SINK_TABLE_KEY
from di_effect_data.io.connectors.semantics import SINK_TYPE_KEY
from di_effect_data.io.connectors.semantics import SINK_URI_KEY
from di_effect_data.io.spec.parameters import merge_params

# ============================================================================
# Public API
# ============================================================================


def rdbms_sink(
    *,
    table: str,
    database: Optional[str] = None,
    uri: Optional[str] = None,
    mode: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build an RDBMS sink spec."""
    payload: Dict[str, object] = {
        SINK_TYPE_KEY: CONNECTOR_RDBMS,
        SINK_TABLE_KEY: normalize_identifier(table, field=SINK_TABLE_KEY),
    }
    if uri is not None:
        payload[SINK_URI_KEY] = normalize_non_empty_str(uri, field=SINK_URI_KEY)
    if mode is not None:
        payload[SINK_MODE_KEY] = normalize_non_empty_str(mode, field=SINK_MODE_KEY)
    merged = merge_params(params, database=database)
    if merged:
        payload[SINK_PARAMS_KEY] = merged
    return payload

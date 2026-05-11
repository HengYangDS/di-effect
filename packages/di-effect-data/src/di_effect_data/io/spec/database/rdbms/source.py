"""RDBMS source spec builder.

Responsibility: Build relational source specs for pipeline metadata.
Usage: Use when describing RDBMS source IO in pipeline specs.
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
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TABLE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_URI_KEY
from di_effect_data.io.spec.parameters import merge_params

# ============================================================================
# Public API
# ============================================================================


def rdbms_source(
    *,
    table: Optional[str] = None,
    database: Optional[str] = None,
    uri: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build an RDBMS source spec."""
    payload: Dict[str, object] = {SOURCE_TYPE_KEY: CONNECTOR_RDBMS}
    if table is not None:
        payload[SOURCE_TABLE_KEY] = normalize_identifier(table, field=SOURCE_TABLE_KEY)
    if uri is not None:
        payload[SOURCE_URI_KEY] = normalize_non_empty_str(uri, field=SOURCE_URI_KEY)
    merged = merge_params(params, database=database)
    if merged:
        payload[SOURCE_PARAMS_KEY] = merged
    return payload

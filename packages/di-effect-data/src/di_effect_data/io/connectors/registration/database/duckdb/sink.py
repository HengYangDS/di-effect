"""DuckDB sink-handler construction.

Responsibility: Build DuckDB sink handlers for database connector registration.
Usage: Internal to `di_effect_data.io.connectors.registration.database.duckdb.register`.
Boundary: No public registration API ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_data.io.connectors.database.duckdb.sink import write_duckdb_sink
from di_effect_data.io.runtime.handlers import SinkHandler

# ============================================================================
# Public API
# ============================================================================


def build_duckdb_sink_handler(
    *,
    module: Optional[object] = None,
) -> SinkHandler:
    """Build one DuckDB sink handler."""

    def _write(meta: Mapping[str, object], data: object) -> object:
        return write_duckdb_sink(meta, data, module=module)

    return _write

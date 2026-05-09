"""DuckDB connector-registration helpers.

Responsibility: Register DuckDB IO handlers on an IOManager.
Usage: Import when wiring DuckDB connector support.
Boundary: No RDBMS, DolphinDB, object-store, local-file, HTTP API, or Redis registration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_data.io.connectors.registration.database.duckdb.sink import build_duckdb_sink_handler
from di_effect_data.io.connectors.registration.database.duckdb.source import (
    build_duckdb_source_handler,
)
from di_effect_data.io.connectors.semantics import CONNECTOR_DUCKDB
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Public API
# ============================================================================


def register_duckdb_io(
    io_manager: IOManager,
    *,
    module: Optional[object] = None,
) -> None:
    """Register DuckDB IO handlers on an IOManager."""
    io_manager.register_source(CONNECTOR_DUCKDB, build_duckdb_source_handler(module=module))
    io_manager.register_sink(CONNECTOR_DUCKDB, build_duckdb_sink_handler(module=module))

"""DolphinDB connector-registration helpers.

Responsibility: Register DolphinDB IO handlers on an IOManager.
Usage: Import when wiring DolphinDB connector support.
Boundary: No RDBMS, DuckDB, object-store, local-file, HTTP API, or Redis registration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_adapters.database.dolphindb.sessions.protocol import DolphinDbClient
from di_effect_data.io.connectors.registration.database.dolphindb.sink import (
    build_dolphindb_sink_handler,
)
from di_effect_data.io.connectors.registration.database.dolphindb.source import (
    build_dolphindb_source_handler,
)
from di_effect_data.io.connectors.semantics import CONNECTOR_DOLPHINDB
from di_effect_data.io.runtime.handlers import SinkHandler
from di_effect_data.io.runtime.handlers import SourceHandler
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Public API
# ============================================================================


def register_dolphindb_io(
    io_manager: IOManager,
    *,
    client: Optional[DolphinDbClient] = None,
    reader: Optional[SourceHandler] = None,
    writer: Optional[SinkHandler] = None,
) -> None:
    """Register DolphinDB source/sink handlers on an IOManager."""
    if reader is not None or client is not None:
        io_manager.register_source(
            CONNECTOR_DOLPHINDB,
            build_dolphindb_source_handler(client=client, reader=reader),
        )
    io_manager.register_sink(
        CONNECTOR_DOLPHINDB,
        build_dolphindb_sink_handler(client=client, writer=writer),
    )

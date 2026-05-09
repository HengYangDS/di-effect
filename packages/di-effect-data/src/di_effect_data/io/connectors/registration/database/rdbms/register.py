"""RDBMS connector-registration helpers.

Responsibility: Register RDBMS IO handlers on an IOManager.
Usage: Import when wiring relational database connector support.
Boundary: No DuckDB, DolphinDB, object-store, local-file, HTTP API, or Redis registration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_data.io.connectors.registration.database.rdbms.sink import build_rdbms_sink_handler
from di_effect_data.io.connectors.registration.database.rdbms.source import (
    build_rdbms_source_handler,
)
from di_effect_data.io.connectors.semantics import CONNECTOR_RDBMS
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Public API
# ============================================================================


def register_rdbms_io(
    io_manager: IOManager,
    *,
    executor: Optional[object] = None,
    sqlalchemy_module: Optional[object] = None,
) -> None:
    """Register RDBMS IO handlers on an IOManager."""
    io_manager.register_source(
        CONNECTOR_RDBMS,
        build_rdbms_source_handler(executor=executor, sqlalchemy_module=sqlalchemy_module),
    )
    io_manager.register_sink(
        CONNECTOR_RDBMS,
        build_rdbms_sink_handler(executor=executor, sqlalchemy_module=sqlalchemy_module),
    )

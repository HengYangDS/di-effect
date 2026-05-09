"""RDBMS sink-handler construction.

Responsibility: Build RDBMS sink handlers for database connector registration.
Usage: Internal to `di_effect_data.io.connectors.registration.database.rdbms.register`.
Boundary: No public registration API ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_data.io.connectors.database.rdbms.sink import write_rdbms_sink
from di_effect_data.io.runtime.handlers import SinkHandler

# ============================================================================
# Public API
# ============================================================================


def build_rdbms_sink_handler(
    *,
    executor: Optional[object] = None,
    sqlalchemy_module: Optional[object] = None,
) -> SinkHandler:
    """Build one RDBMS sink handler."""

    def _write(meta: Mapping[str, object], data: object) -> object:
        return write_rdbms_sink(meta, data, executor=executor, sqlalchemy_module=sqlalchemy_module)

    return _write

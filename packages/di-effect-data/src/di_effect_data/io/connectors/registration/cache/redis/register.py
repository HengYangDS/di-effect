"""Redis snapshot connector-registration helpers.

Responsibility: Register Redis-backed snapshot IO handlers on an IOManager.
Usage: Import when wiring Redis snapshot connector support.
Boundary: No database, object-store, local-file, or HTTP API registration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_data.io.connectors.registration.cache.redis.source import (
    build_redis_snapshot_source_handler,
)
from di_effect_data.io.connectors.semantics import CONNECTOR_REDIS
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Public API
# ============================================================================


def register_redis_snapshot_io(
    io_manager: IOManager,
    *,
    client: Optional[object] = None,
    module: Optional[object] = None,
) -> None:
    """Register Redis snapshot source handler on an IOManager."""
    io_manager.register_source(
        CONNECTOR_REDIS,
        build_redis_snapshot_source_handler(client=client, module=module),
    )

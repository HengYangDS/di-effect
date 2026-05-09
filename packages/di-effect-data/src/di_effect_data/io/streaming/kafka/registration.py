"""Kafka IO registration helpers.

Responsibility: Register Kafka source handlers against the IO runtime manager.
Usage: Import from examples, bootstrap code, and focused tests.
Boundary: Registration only; Kafka source execution lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.optional.core import require_callable
from di_effect_data.io.connectors.semantics import CONNECTOR_KAFKA
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.io.streaming.kafka.config import _Metadata
from di_effect_data.io.streaming.kafka.events import _EventList
from di_effect_data.io.streaming.kafka.source import read_kafka_source

# ============================================================================
# Public API
# ============================================================================


def register_kafka_io(io_manager: IOManager, *, module: Optional[object] = None) -> None:
    """Register a Kafka source handler with an IO manager."""
    message = 'io_manager must support register_source'
    try:
        register_source = require_callable(
            getattr(io_manager, 'register_source', None),
            message=message,
        )
    except AttributeError as exc:
        raise AttributeError(message) from exc

    def _read(metadata: _Metadata) -> _EventList:
        return read_kafka_source(metadata, module=module)

    register_source(CONNECTOR_KAFKA, _read)

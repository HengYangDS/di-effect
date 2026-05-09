"""IO runtime manager.

Responsibility: Register and dispatch source and sink handlers for IO-backed pipelines.
Usage: Import from IO execution, connector registration, and focused tests.
Boundary: IO handler registry only; no pipeline compilation or execution semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.semantics import SINK_TYPE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.io.runtime.handlers import SinkHandler
from di_effect_data.io.runtime.handlers import SourceHandler

# ============================================================================
# Public API
# ============================================================================


class IOManager:
    """Simple IO registry keyed by source/sink type."""

    def __init__(
        self,
        *,
        sources: Optional[Mapping[str, SourceHandler]] = None,
        sinks: Optional[Mapping[str, SinkHandler]] = None,
    ) -> None:
        """Initialize an IO manager."""
        self._sources: Dict[str, SourceHandler] = dict(sources or {})
        self._sinks: Dict[str, SinkHandler] = dict(sinks or {})

    def register_source(self, source_type: str, handler: SourceHandler) -> None:
        """Register a source handler by type."""
        self._sources[normalize_non_empty_str(source_type, field=SOURCE_TYPE_KEY)] = handler

    def register_sink(self, sink_type: str, handler: SinkHandler) -> None:
        """Register a sink handler by type."""
        self._sinks[normalize_non_empty_str(sink_type, field=SINK_TYPE_KEY)] = handler

    def read(self, meta: Mapping[str, object]) -> object:
        """Read data using a registered source handler."""
        value = meta.get(SOURCE_TYPE_KEY)
        if value is None:
            message = f'{SOURCE_TYPE_KEY} is required'
            raise ValueError(message)
        source_type = normalize_non_empty_str(value, field=SOURCE_TYPE_KEY)
        handler = self._sources.get(source_type)
        if handler is None:
            raise KeyError(f'No source handler for {source_type!r}')
        return handler(meta)

    def write(self, meta: Mapping[str, object], data: object) -> object:
        """Write data using a registered sink handler."""
        value = meta.get(SINK_TYPE_KEY)
        if value is None:
            message = f'{SINK_TYPE_KEY} is required'
            raise ValueError(message)
        sink_type = normalize_non_empty_str(value, field=SINK_TYPE_KEY)
        handler = self._sinks.get(sink_type)
        if handler is None:
            raise KeyError(f'No sink handler for {sink_type!r}')
        return handler(meta, data)

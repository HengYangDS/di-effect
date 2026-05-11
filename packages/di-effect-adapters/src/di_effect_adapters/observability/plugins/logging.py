"""Logging hook integration.

Responsibility: Integrate structured logging with core hooks.
Usage: Use to register logging hooks in core.
Boundary: Does not configure logging handlers.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import logging
from contextlib import suppress
from typing import Mapping
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.hooks.core import hookimpl
from di_effect_core.optional.core import optional_available
from di_effect_core.serde.core import safe_encode
from di_effect_observability.plugins.manifest import PluginManifest
from di_effect_observability.runtime.integrations.dependencies import (
    observability_optional_dependency,
)
from di_effect_observability.runtime.integrations.registry import DEPENDENCY_STDLIB_LOGGING
from di_effect_observability.runtime.integrations.registry import DEPENDENCY_STRUCTLOG

# ============================================================================
# Types and Constants
# ============================================================================

_STDLIB_LOGGING = observability_optional_dependency(DEPENDENCY_STDLIB_LOGGING)
_STRUCTLOG = observability_optional_dependency(DEPENDENCY_STRUCTLOG)

# ============================================================================
# Public API
# ============================================================================


def get_logger(name: str = 'di-effect') -> DynamicValue:
    """Return a structured logger if available."""
    if optional_available(_STDLIB_LOGGING) and optional_available(_STRUCTLOG):
        with suppress(DependencyError, RuntimeError):
            stdlib_logging = _STDLIB_LOGGING.require('StructuredLoggingPlugin')
            return stdlib_logging.get_logger(name)
    if optional_available(_STRUCTLOG):
        structlog = _STRUCTLOG.require('StructuredLoggingPlugin')
        return structlog.get_logger(name)
    return logging.getLogger(name)


class StructuredLoggingPlugin:
    """Hook plugin emitting structured logs."""

    def __init__(self, logger: Optional[DynamicValue] = None, enabled: bool = True) -> None:
        """Initialize the logging plugin."""
        self._logger = logger or get_logger()
        self.enabled = enabled

    @hookimpl
    def on_event(self, event: EventEnvelope) -> None:
        """Handle hook events and emit structured logs."""
        if not self.enabled:
            return
        payload = _safe_encode_mapping(event.payload)
        payload['context'] = _safe_encode_mapping(event.context)
        payload['tags'] = [safe_encode(tag) for tag in event.tags]
        payload['timestamp'] = safe_encode(event.timestamp)
        level = getattr(self._logger, event.severity, None)
        if level is None:
            level = self._logger.info
        level(event.name, **payload)

    def manifest(self) -> PluginManifest:
        """Return plugin manifest metadata."""
        return PluginManifest(
            name='logging.structured',
            plugin_type='observability',
            capabilities=(
                'hooks.on_event',
                'logging',
                'logging.structured',
            ),
            events=('di.*',),
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _safe_encode_mapping(values: Mapping[str, object]) -> dict:
    """Return a safely encoded mapping."""
    return {key: safe_encode(value) for key, value in values.items()}


def _load_stdlib_logging() -> Optional[object]:
    """Return the tracked stdlib logging module when importable.

    Returns:
        Optional[object]: Imported module handle when available, else None.
    """
    try:
        return importlib.import_module('di_effect_stdlib.logging')
    except ImportError:
        return None

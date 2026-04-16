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
from typing import Any
from typing import Mapping
from typing import Optional

from di_effect_adapters.observability.manifest import PluginManifest
from di_effect_core.hooks import hookimpl
from di_effect_core.optional import optional
from di_effect_core.optional import optional_available
from di_effect_core.serde import safe_encode

# ============================================================================
# Dependency Guard
# ============================================================================

_STRUCTLOG = optional('structlog')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'StructuredLoggingPlugin',
    'get_logger',
]

# ============================================================================
# Public API
# ============================================================================


def get_logger(name: str = 'di-effect') -> Any:
    """Return a structured logger if available.

    Args:
        name (str): Logger name.

    Returns:
        Any: Logger instance.
    """
    if optional_available(_STRUCTLOG):
        stdlib_logging = _load_stdlib_logging()
        if stdlib_logging is not None:
            get_logger_fn = getattr(stdlib_logging, 'get_logger', None)
            if not callable(get_logger_fn):
                get_logger_fn = None
        else:
            get_logger_fn = None
        if get_logger_fn is not None:
            try:
                return get_logger_fn(name)
            except RuntimeError:
                pass
    if optional_available(_STRUCTLOG):
        structlog = _STRUCTLOG.require('StructuredLoggingPlugin')
        return structlog.get_logger(name)
    return logging.getLogger(name)


class StructuredLoggingPlugin:
    """Hook plugin emitting structured logs."""

    def __init__(self, logger: Optional[Any] = None, enabled: bool = True) -> None:
        """Initialize the logging plugin.

        Args:
            logger (Optional[Any]): Optional logger override.
            enabled (bool): Whether logging is enabled.
        """
        self._logger = logger or get_logger()
        self.enabled = enabled

    @hookimpl
    def on_event(self, event: Any) -> None:
        """Handle hook events and emit structured logs.

        Args:
            event (Any): Hook event envelope to encode and log.
        """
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
        """Return plugin manifest metadata.

        Returns:
            PluginManifest: Plugin manifest metadata.
        """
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


def _safe_encode_mapping(values: Mapping[str, Any]) -> dict:
    """Return a safely encoded mapping.

    Args:
        values (Mapping[str, Any]): Mapping whose values should be safely encoded.

    Returns:
        dict: Mapping with encoded values.
    """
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

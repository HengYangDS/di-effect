"""Structured logging plugin for core hooks."""

import logging
from typing import Any
from typing import Optional

from di_effect_core.hooks import hookimpl
from di_effect_core.optional import optional
from di_effect_core.optional import optional_available

_STDLIB_LOGGING = optional('di-effect-stdlib', import_path='di_effect_stdlib.logging')
_STRUCTLOG = optional('structlog')


def get_logger(name: str = 'di-effect'):
    if optional_available(_STDLIB_LOGGING) and optional_available(_STRUCTLOG):
        try:
            stdlib_logging = _STDLIB_LOGGING.require('StructuredLoggingPlugin')
            return stdlib_logging.get_logger(name)
        except Exception:
            pass
    if optional_available(_STRUCTLOG):
        structlog = _STRUCTLOG.require('StructuredLoggingPlugin')
        return structlog.get_logger(name)
    return logging.getLogger(name)



class StructuredLoggingPlugin:
    """Hook plugin emitting structured logs."""

    def __init__(self, logger: Optional[Any] = None, enabled: bool = True) -> None:
        self._logger = logger or get_logger()
        self.enabled = enabled

    @hookimpl
    def on_event(self, event):
        if not self.enabled:
            return
        payload = dict(event.payload)
        payload['context'] = dict(event.context)
        payload['tags'] = list(event.tags)
        payload['timestamp'] = event.timestamp
        level = getattr(self._logger, event.severity, None)
        if level is None:
            level = self._logger.info
        level(event.name, **payload)


__all__ = [
    'StructuredLoggingPlugin',
    'get_logger',
]


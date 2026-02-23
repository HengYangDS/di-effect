"""Shared output helpers for examples."""

# ============================================================================
# Imports
# ============================================================================

import logging
from typing import Any
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_observability.logging import get_logger

# ============================================================================
# Dependency Guard
# ============================================================================

_RICH = optional('rich')
_STRUCTLOG = optional('structlog')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ExampleOutput',
]

# ============================================================================
# Constants
# ============================================================================

_DEFAULT_LEVEL = 'INFO'

_CONFIGURED = {'value': False}

# ============================================================================
# Public API
# ============================================================================


class ExampleOutput:
    """Standardized output for examples."""

    def __init__(self, name: str = 'di-effect.examples', level: str = _DEFAULT_LEVEL) -> None:
        """Initialize example output.

        Args:
            name: Logger name.
            level: Log level for output.
        """
        _configure_output(level)
        self._logger = get_logger(name)
        self._is_structlog = not isinstance(self._logger, logging.Logger)

    def info(self, message: str, **fields: Any) -> None:
        """Emit a structured info message.

        Args:
            message: Message text.
            **fields: Structured fields (structlog) or formatted key/value pairs.
        """
        if self._is_structlog:
            self._logger.info(message, **fields)
            return
        self._logger.info(_format_message(message, fields))

    def blank(self) -> None:
        """Emit a blank line."""
        self.info('')

    def section(self, title: str, *, width: int = 70, char: str = '=') -> None:
        """Emit a section header.

        Args:
            title: Section title.
            width: Line width.
            char: Line character.
        """
        line = char * width
        self.info(line)
        self.info(title)
        self.info(line)

    def kv(self, key: str, value: Any) -> None:
        """Emit a key/value pair.

        Args:
            key: Field name.
            value: Field value.
        """
        self.info('{key}: {value}', key=key, value=value)

    def items(self, pairs: Sequence[Tuple[str, Any]]) -> None:
        """Emit multiple key/value pairs.

        Args:
            pairs: Sequence of (key, value) tuples.
        """
        for key, value in pairs:
            self.kv(key, value)

    def payload(self, payload: Mapping[str, Any], keys: Sequence[str]) -> None:
        """Emit selected payload fields.

        Args:
            payload: Payload mapping.
            keys: Keys to emit.
        """
        for key in keys:
            self.kv(key, payload[key])

    def block(self, text: str) -> None:
        """Emit a multi-line text block.

        Args:
            text: Text to emit.
        """
        for line in text.splitlines():
            self.info(line)


# ============================================================================
# Private Helpers
# ============================================================================


def _configure_output(level: str) -> None:
    if _CONFIGURED['value']:
        return
    normalized = _normalize_level(level)
    if optional_available(_STRUCTLOG):
        try:
            from di_effect_stdlib.logging.core import configure_development

            configure_development(log_level=normalized)
            _CONFIGURED['value'] = True
            return
        except Exception:
            pass
    _configure_stdlib_logging(normalized)
    _CONFIGURED['value'] = True


def _configure_stdlib_logging(level: str) -> None:
    handler = None
    if optional_available(_RICH):
        try:
            from rich.logging import RichHandler

            handler = RichHandler(rich_tracebacks=True)
        except Exception:
            handler = None
    if handler is None:
        logging.basicConfig(level=level, format='%(message)s')
        return
    logging.basicConfig(level=level, format='%(message)s', handlers=[handler])


def _normalize_level(level: str) -> str:
    if not level:
        return _DEFAULT_LEVEL
    return str(level).upper()


def _format_message(message: str, fields: Mapping[str, Any]) -> str:
    if not fields:
        return message
    if '{' in message:
        try:
            return message.format(**fields)
        except Exception:
            pass
    suffix = _format_fields(fields)
    if not suffix:
        return message
    return '{0} {1}'.format(message, suffix)


def _format_fields(fields: Mapping[str, Any]) -> str:
    parts = []
    for key, value in fields.items():
        parts.append('{0}={1}'.format(key, value))
    return ' '.join(parts)

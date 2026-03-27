"""Console output helpers for structured logging.

Responsibility: Emit structured console output through logging backends.
Usage: Instantiate ConsoleOutput for event logs and CLI-oriented console messages.
Boundary: No filesystem or network I/O beyond logger configuration.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import logging
import os
import sys
from typing import Any
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.logging._shared import _level_to_int
from di_effect_stdlib.logging.formatting import format_fields
from di_effect_stdlib.logging.formatting import format_json_message
from di_effect_stdlib.logging.formatting import format_message

# ============================================================================
# Dependency Guard
# ============================================================================

_RICH = optional('rich')
_STRUCTLOG = optional('structlog')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ConsoleOutput',
]

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_LEVEL = 'INFO'
_LOG_JSON_ENV = 'DI_EFFECT_LOG_JSON'
_CONFIGURED = {'value': False}
_ERRNO_INVALID = 22

# ============================================================================
# Public API
# ============================================================================


class ConsoleOutput:
    """Standardized output for scripts and examples."""

    def __init__(
        self,
        name: str = 'di-effect.output',
        level: str = _DEFAULT_LEVEL,
        json_output: Optional[bool] = None,
        pretty: bool = False,
        stream: Any = sys.stdout,
    ) -> None:
        """Initialize console output.

        Args:
            name (str): Logger name.
            level (str): Log level for output.
            json_output (Optional[bool]): Emit JSON output when True (defaults to DI_EFFECT_LOG_JSON).
            pretty (bool): Pretty-print JSON output when enabled.
            stream (Any): Output stream for console/logging backends.
        """
        self._json_output = _resolve_json_output(json_output)
        _configure_output(level, self._json_output, pretty, stream)
        self._logger = _get_logger(name)
        self._is_structlog = not isinstance(self._logger, logging.Logger)

    def log(self, level: str, message: str, **fields: Any) -> None:
        """Emit a structured message at an arbitrary level.

        Args:
            level (str): Log level.
            message (str): Message text.
            **fields (Any): Structured fields (structlog) or formatted key/value pairs.
        """
        normalized = _normalize_level(level)
        if self._is_structlog:
            method = getattr(self._logger, normalized.lower(), None)
            if not callable(method):
                method = self._logger.info
            method(message, **fields)
            return
        if self._json_output:
            payload = format_json_message(message, normalized.lower(), fields)
            self._logger.log(_level_to_int(normalized), payload)
            return
        if fields:
            message = format_message(message, fields)
        self._logger.log(_level_to_int(normalized), message)

    def info(self, message: str, **fields: Any) -> None:
        """Emit a structured info message.

        Args:
            message (str): Message text.
            **fields (Any): Structured fields (structlog) or formatted key/value pairs.
        """
        self.log('INFO', message, **fields)

    def warning(self, message: str, **fields: Any) -> None:
        """Emit a structured warning message.

        Args:
            message (str): Message text.
            **fields (Any): Structured fields (structlog) or formatted key/value pairs.
        """
        self.log('WARNING', message, **fields)

    def error(self, message: str, **fields: Any) -> None:
        """Emit a structured error message.

        Args:
            message (str): Message text.
            **fields (Any): Structured fields (structlog) or formatted key/value pairs.
        """
        self.log('ERROR', message, **fields)

    def blank(self) -> None:
        """Emit a blank line."""
        self.info('')

    def section(self, title: str, *, width: int = 70, char: str = '=') -> None:
        """Emit a section header.

        Args:
            title (str): Section title.
            width (int): Line width.
            char (str): Line character.
        """
        line = char * width
        self.info(line)
        self.info(title)
        self.info(line)

    def kv(self, key: str, value: Any) -> None:
        """Emit a key/value pair.

        Args:
            key (str): Field name.
            value (Any): Field value.
        """
        self.info('{key}: {value}', key=key, value=value)

    def items(self, pairs: Sequence[Tuple[str, Any]]) -> None:
        """Emit multiple key/value pairs.

        Args:
            pairs (Sequence[Tuple[str, Any]]): Sequence of (key, value) tuples.
        """
        for key, value in pairs:
            self.kv(key, value)

    def payload(self, payload: Mapping[str, Any], keys: Sequence[str]) -> None:
        """Emit selected payload fields.

        Args:
            payload (Mapping[str, Any]): Payload mapping.
            keys (Sequence[str]): Keys to emit.
        """
        for key in keys:
            self.kv(key, payload[key])

    def block(self, text: str) -> None:
        """Emit a multi-line text block.

        Args:
            text (str): Text to emit.
        """
        for line in text.splitlines():
            self.info(line)


# ============================================================================
# Private Helpers
# ============================================================================


def _format_fields(fields: Mapping[str, Any]) -> str:
    return format_fields(fields)


def _format_message(message: str, fields: Mapping[str, Any]) -> str:
    return format_message(message, fields)


def _format_json_message(message: str, level: str, fields: Mapping[str, Any]) -> str:
    return format_json_message(message, level, fields)


def _is_rich_disabled() -> bool:
    value = os.environ.get('RICH_DISABLE')
    if value is None:
        return False
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on')


def _stream_is_tty(stream: Any) -> bool:
    isatty = getattr(stream, 'isatty', None)
    if not callable(isatty):
        return False
    try:
        return bool(isatty())
    except Exception:  # noqa: BLE001
        return False


def _configure_output(
    level: str,
    json_output: bool,
    pretty: bool,
    stream: Any = sys.stdout,
) -> None:
    if _CONFIGURED['value']:
        return
    normalized = _normalize_level(level)
    if optional_available(_STRUCTLOG):
        try:
            from di_effect_stdlib.logging.core import configure

            configure(log_level=normalized, json_output=json_output, pretty=pretty, stream=stream)
            _CONFIGURED['value'] = True
            return
        except Exception:  # noqa: BLE001
            _configure_stdlib_logging(normalized, stream)
            _CONFIGURED['value'] = True
            return
    _configure_stdlib_logging(normalized, stream)
    _CONFIGURED['value'] = True


def _configure_stdlib_logging(level: str, stream: Any = sys.stdout) -> None:
    handler = None
    use_rich = optional_available(_RICH) and not _is_rich_disabled()
    if use_rich and not _stream_is_tty(stream):
        use_rich = False
    if use_rich:
        try:
            rich_logging = importlib.import_module('rich.logging')
            handler_cls = getattr(rich_logging, 'RichHandler', None)
            if handler_cls is not None:
                console = None
                try:
                    rich_console = importlib.import_module('rich.console')
                    console_cls = getattr(rich_console, 'Console', None)
                    if console_cls is not None:
                        console = console_cls(file=stream)
                except Exception:  # noqa: BLE001
                    console = None
                if console is None:
                    handler = handler_cls(rich_tracebacks=True)
                else:
                    handler = handler_cls(rich_tracebacks=True, console=console)
        except Exception:  # noqa: BLE001
            handler = None
    if handler is None:
        safe_handler = _SafeStreamHandler(stream)
        logging.basicConfig(
            level=_level_to_int(level),
            format='%(message)s',
            handlers=[safe_handler],
        )
        return
    logging.basicConfig(level=_level_to_int(level), format='%(message)s', handlers=[handler])


def _get_logger(name: str) -> Any:
    if optional_available(_STRUCTLOG):
        try:
            from di_effect_stdlib.logging.core import get_logger

            return get_logger(name)
        except Exception:  # noqa: BLE001
            return logging.getLogger(name)
    return logging.getLogger(name)


def _resolve_json_output(json_output: Optional[bool]) -> bool:
    if json_output is None:
        return get_env_bool(_LOG_JSON_ENV, default=False)
    return bool(json_output)


def _normalize_level(level: str) -> str:
    if not level:
        return _DEFAULT_LEVEL
    return str(level).upper()


class _SafeStreamHandler(logging.StreamHandler):
    def handleError(self, record: logging.LogRecord) -> None:  # noqa: N802
        """Ignore invalid stream errors while delegating other failures.

        Args:
            record (logging.LogRecord): Log record provided by the logging framework.
        """
        _exc_type, exc, _traceback = sys.exc_info()
        if isinstance(exc, OSError) and getattr(exc, 'errno', None) == _ERRNO_INVALID:
            return
        super().handleError(record)

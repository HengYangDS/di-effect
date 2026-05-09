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
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple
from typing import Union
from typing import cast

from typing_extensions import Protocol

from di_effect_core.optional.core import optional_available
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.logging.backends.dependencies import logging_optional_dependency
from di_effect_stdlib.logging.backends.registry import DEPENDENCY_RICH
from di_effect_stdlib.logging.backends.registry import DEPENDENCY_STRUCTLOG
from di_effect_stdlib.logging.formatting import format_json_message
from di_effect_stdlib.logging.formatting import format_message
from di_effect_stdlib.logging.runtime.levels import level_to_int

# ============================================================================
# Types and Constants
# ============================================================================

_RICH = logging_optional_dependency(DEPENDENCY_RICH)
_STRUCTLOG = logging_optional_dependency(DEPENDENCY_STRUCTLOG)
_DEFAULT_LEVEL = 'INFO'
_LOG_JSON_ENV = 'DI_EFFECT_LOG_JSON'
_CONFIGURED = {'value': False}
_ERRNO_INVALID = 22
_LOGGING_BACKEND_ERRORS = (
    AttributeError,
    ImportError,
    OSError,
    RuntimeError,
    TypeError,
    ValueError,
)
_STREAM_STATE_ERRORS = (
    AttributeError,
    OSError,
    ValueError,
)

# ============================================================================
# Protocols
# ============================================================================


class _StructuredOutputLogger(Protocol):
    """Logger surface shared by structlog output loggers."""

    def info(self, message: str, **fields: object) -> object:
        """Emit an info event."""
        ...

    def log(self, level: int, message: object, *args: object, **kwargs: object) -> object:
        """Emit a numeric-level event."""
        ...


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
        stream: object = sys.stdout,
    ) -> None:
        """Initialize console output."""
        self._json_output = _resolve_json_output(json_output)
        _configure_output(level, self._json_output, pretty, stream)
        self._logger: Union[logging.Logger, _StructuredOutputLogger] = _get_logger(name)
        self._is_structlog = not isinstance(self._logger, logging.Logger)

    def log(self, level: str, message: str, **fields: object) -> None:
        """Emit a structured message at an arbitrary level."""
        normalized = _normalize_level(level)
        if self._is_structlog:
            method = getattr(self._logger, normalized.lower(), None)
            if not callable(method):
                method = self._logger.info
            cast(Callable[..., object], method)(message, **fields)
            return
        if self._json_output:
            payload = format_json_message(message, normalized.lower(), fields)
            self._logger.log(level_to_int(normalized), payload)
            return
        if fields:
            message = format_message(message, fields)
        self._logger.log(level_to_int(normalized), message)

    def info(self, message: str, **fields: object) -> None:
        """Emit a structured info message."""
        self.log('INFO', message, **fields)

    def warning(self, message: str, **fields: object) -> None:
        """Emit a structured warning message."""
        self.log('WARNING', message, **fields)

    def error(self, message: str, **fields: object) -> None:
        """Emit a structured error message."""
        self.log('ERROR', message, **fields)

    def blank(self) -> None:
        """Emit a blank line."""
        self.info('')

    def section(self, title: str, *, width: int = 70, char: str = '=') -> None:
        """Emit a section header."""
        line = char * width
        self.info(line)
        self.info(title)
        self.info(line)

    def kv(self, key: str, value: object) -> None:
        """Emit a key/value pair."""
        self.info('{key}: {value}', key=key, value=value)

    def items(self, pairs: Sequence[Tuple[str, object]]) -> None:
        """Emit multiple key/value pairs."""
        for key, value in pairs:
            self.kv(key, value)

    def payload(self, payload: Mapping[str, object], keys: Sequence[str]) -> None:
        """Emit selected payload fields."""
        for key in keys:
            self.kv(key, payload[key])

    def block(self, text: str) -> None:
        """Emit a multi-line text block."""
        for line in text.splitlines():
            self.info(line)


def emit_payload_summary(
    name: str,
    payload: Mapping[str, object],
    *,
    keys: Sequence[str] = (),
    blocks: Sequence[str] = (),
    extra_items: Sequence[Tuple[str, object]] = (),
    all_items: bool = False,
    payload_label: Optional[str] = None,
) -> None:
    """Emit a standard example-style payload summary."""
    output = ConsoleOutput(name)
    if payload_label is not None:
        output.kv(payload_label, payload)
    elif all_items:
        output.items(tuple(payload.items()))
    elif keys:
        output.payload(payload, keys)
    output.items(extra_items)
    for key in blocks:
        output.block(str(payload[key]))


# ============================================================================
# Private Helpers
# ============================================================================


def _is_rich_disabled() -> bool:
    value = os.environ.get('RICH_DISABLE')
    if value is None:
        return False
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on')


def _stream_is_tty(stream: object) -> bool:
    isatty = getattr(stream, 'isatty', None)
    if not callable(isatty):
        return False
    try:
        return bool(isatty())
    except _STREAM_STATE_ERRORS:
        return False


def _configure_output(
    level: str,
    json_output: bool,
    pretty: bool,
    stream: object = sys.stdout,
) -> None:
    if _CONFIGURED['value']:
        return
    normalized = _normalize_level(level)
    if _configure_structlog_output(
        normalized,
        json_output=json_output,
        pretty=pretty,
        stream=stream,
    ):
        _CONFIGURED['value'] = True
        return
    _configure_stdlib_logging(normalized, stream)
    _CONFIGURED['value'] = True


def _configure_stdlib_logging(level: str, stream: object = sys.stdout) -> None:
    handler = _build_rich_handler(stream)
    if handler is None:
        safe_handler = _SafeStreamHandler(stream)
        logging.basicConfig(
            level=level_to_int(level),
            format='%(message)s',
            handlers=[safe_handler],
        )
        return
    logging.basicConfig(level=level_to_int(level), format='%(message)s', handlers=[handler])


def _get_logger(name: str) -> Union[logging.Logger, _StructuredOutputLogger]:
    logger = _get_structlog_logger(name)
    if logger is not None:
        return logger
    return logging.getLogger(name)


def _resolve_json_output(json_output: Optional[bool]) -> bool:
    if json_output is None:
        return get_env_bool(_LOG_JSON_ENV, default=False)
    return bool(json_output)


def _normalize_level(level: str) -> str:
    if not level:
        return _DEFAULT_LEVEL
    return str(level).upper()


def _configure_structlog_output(
    level: str,
    *,
    json_output: bool,
    pretty: bool,
    stream: object,
) -> bool:
    if not optional_available(_STRUCTLOG):
        return False
    try:
        from di_effect_stdlib.logging.core import configure

        configure(
            log_level=level,
            json_output=json_output,
            pretty=pretty,
            stream=cast(TextIO, stream),
        )
    except _LOGGING_BACKEND_ERRORS:
        return False
    return True


def _build_rich_handler(stream: object) -> Optional[logging.Handler]:
    if not optional_available(_RICH) or _is_rich_disabled() or not _stream_is_tty(stream):
        return None
    try:
        rich_logging = importlib.import_module('rich.logging')
        handler_cls = getattr(rich_logging, 'RichHandler', None)
        if handler_cls is None:
            return None
        console = _build_rich_console(stream)
        if console is None:
            return handler_cls(rich_tracebacks=True)
        return handler_cls(rich_tracebacks=True, console=console)
    except _LOGGING_BACKEND_ERRORS:
        return None


def _build_rich_console(stream: object) -> Optional[object]:
    try:
        rich_console = importlib.import_module('rich.console')
        console_cls = getattr(rich_console, 'Console', None)
        if console_cls is None:
            return None
        return console_cls(file=stream)
    except _LOGGING_BACKEND_ERRORS:
        return None


def _get_structlog_logger(name: str) -> Optional[_StructuredOutputLogger]:
    if not optional_available(_STRUCTLOG):
        return None
    try:
        from di_effect_stdlib.logging.core import get_logger

        return cast(_StructuredOutputLogger, get_logger(name))
    except _LOGGING_BACKEND_ERRORS:
        return None


class _SafeStreamHandler(logging.StreamHandler):
    def handleError(self, record: logging.LogRecord) -> None:
        """Ignore invalid stream errors while delegating other failures."""
        _exc_type, exc, _traceback = sys.exc_info()
        if isinstance(exc, OSError) and getattr(exc, 'errno', None) == _ERRNO_INVALID:
            return
        super().handleError(record)

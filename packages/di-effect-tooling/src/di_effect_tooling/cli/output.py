"""CLI output helpers.

Responsibility: Provide structured console output helpers for CLI scripts.
Usage: Use emit/emit_line to write stdout/stderr with optional JSON.
Boundary: No CLI parsing or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from typing import Any
from typing import Dict
from typing import Optional

from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.logging.formatting import format_json_message
from di_effect_stdlib.logging.formatting import format_message
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'configure_logging',
    'emit',
    'emit_line',
    'format_log_message',
    'is_log_json',
]

# ============================================================================
# Types and Constants
# ============================================================================

LOG_JSON_ENV = 'DI_EFFECT_LOG_JSON'
_OUTPUT_NAME = 'di-effect.cli'
_ERRNO_INVALID = 22

# ============================================================================
# Public API
# ============================================================================


def configure_logging(log_json: bool) -> None:
    """Configure log output mode via environment flag.

    Args:
        log_json (bool): Enable JSON logging when True.
    """
    if log_json:
        os.environ[LOG_JSON_ENV] = '1'
    else:
        os.environ.pop(LOG_JSON_ENV, None)
    _reset_output()


def is_log_json() -> bool:
    """Return True when JSON logging is enabled.

    Returns:
        bool: True when JSON logging is enabled.
    """
    try:
        return get_env_bool(LOG_JSON_ENV, default=False)
    except ConfigError:
        return False


def format_log_message(message: str, *, level: str = 'info', **fields: Any) -> str:
    """Format a message for stream output.

    Args:
        message (str): Message to format.
        level (str): Log level label used for JSON payloads.
        **fields (Any): Structured fields to include.

    Returns:
        str: Rendered log line.
    """
    if not is_log_json():
        return format_message(message, fields)
    return format_json_message(message, level, fields)


def emit(
    message: str,
    *,
    level: str = 'info',
    stream: Optional[Any] = None,
    **fields: Any,
) -> None:
    """Emit a structured log line.

    Args:
        message (str): Message to emit.
        level (str): Log level label.
        stream (Optional[Any]): Stream override; defaults to stdout.
        **fields (Any): Structured fields to include.
    """
    if stream is None:
        _emit_with_output(message, level=level, **fields)
        return
    _emit_to_stream(message, stream, end='\n', flush=True, level=level, **fields)


def emit_line(
    *values: Any,
    sep: str = ' ',
    end: str = '\n',
    file: Optional[Any] = None,
    stream: Optional[Any] = None,
    flush: bool = True,
    level: str = 'info',
    **fields: Any,
) -> None:
    """Emit a line (like print) with optional structured fields.

    Args:
        *values (Any): Values to join into the message.
        sep (str): Separator between values.
        end (str): Line terminator.
        file (Optional[Any]): File-like object, same as print's file.
        stream (Optional[Any]): Stream override; preferred over file when set.
        flush (bool): Flush the stream after writing.
        level (str): Log level label.
        **fields (Any): Structured fields to include.
    """
    message = sep.join(str(value) for value in values)
    if stream is None and file is None and end == '\n':
        _emit_with_output(message, level=level, **fields)
        return
    target = stream or file or sys.stdout
    _emit_to_stream(message, target, end=end, flush=flush, level=level, **fields)


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_with_output(message: str, *, level: str, **fields: Any) -> None:
    _get_output().log(level, message, **fields)


def _emit_to_stream(
    message: str,
    target: Any,
    *,
    end: str,
    flush: bool,
    level: str,
    **fields: Any,
) -> None:
    line = format_log_message(message, level=level, **fields)
    _safe_write(target, line + end)
    if flush:
        _safe_flush(target)


def _safe_write(target: Any, payload: str) -> None:
    try:
        target.write(payload)
    except OSError as exc:
        if getattr(exc, 'errno', None) == _ERRNO_INVALID:
            return
        raise


def _safe_flush(target: Any) -> None:
    try:
        target.flush()
    except OSError as exc:
        if getattr(exc, 'errno', None) == _ERRNO_INVALID:
            return
        raise


def _get_output() -> ConsoleOutput:
    output: Optional[ConsoleOutput] = _OUTPUT['value']
    if output is None:
        output = ConsoleOutput(name=_OUTPUT_NAME, json_output=is_log_json())
        _OUTPUT['value'] = output
    return output


def _reset_output() -> None:
    _OUTPUT['value'] = None


# ============================================================================
# Module State
# ============================================================================

_OUTPUT: Dict[str, Optional[ConsoleOutput]] = {'value': None}

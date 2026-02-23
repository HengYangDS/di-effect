"""CLI output helpers.

Responsibility: Provide structured console output helpers for CLI scripts.
Usage: Use emit/emit_line to write stdout/stderr with optional JSON.
Boundary: No CLI parsing or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
from datetime import datetime
from datetime import timezone
from typing import Any
from typing import Dict
from typing import Optional

from di_effect_core.serde.core import safe_encode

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

_BOOL_TRUE = {'1', 'true', 'yes', 'y', 'on'}
_BOOL_FALSE = {'0', 'false', 'no', 'n', 'off'}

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


def is_log_json() -> bool:
    """Return True when JSON logging is enabled.

    Returns:
        bool: True when JSON logging is enabled.
    """
    return _parse_env_bool(os.environ.get(LOG_JSON_ENV), default=False)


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
        return _format_message(message, fields)
    return _format_json_message(message, level, fields)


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
    target = sys.stdout if stream is None else stream
    line = format_log_message(message, level=level, **fields)
    target.write(line + '\n')
    target.flush()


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
    target = stream or file or sys.stdout
    line = format_log_message(message, level=level, **fields)
    target.write(line + end)
    if flush:
        target.flush()


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_env_bool(value: Optional[str], *, default: bool) -> bool:
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in _BOOL_TRUE:
        return True
    if normalized in _BOOL_FALSE:
        return False
    return default


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _format_fields(fields: Dict[str, Any]) -> str:
    parts = []
    for key, value in fields.items():
        parts.append('{0}={1}'.format(key, value))
    return ' '.join(parts)


def _format_message(message: str, fields: Dict[str, Any]) -> str:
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


def _format_json_message(message: str, level: str, fields: Dict[str, Any]) -> str:
    payload = {
        'ts': _utc_now(),
        'level': level,
        'message': message,
    }
    if fields:
        for key, value in fields.items():
            payload[key] = safe_encode(value)
    return json.dumps(payload, ensure_ascii=True)

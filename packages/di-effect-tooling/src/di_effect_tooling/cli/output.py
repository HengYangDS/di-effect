"""CLI output helpers.

Responsibility: Emit structured CLI log lines and human-facing reports.
Usage: Use emit, emit_line, and emit_report for governed output; use passthrough helpers for raw payloads.
Boundary: No CLI parsing, filesystem access, or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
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
    'emit_json_document',
    'emit_line',
    'emit_passthrough',
    'emit_report',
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
    if _should_emit_plain_multiline(
        message=message,
        fields=fields,
        stream=stream,
        file=file,
        end=end,
    ):
        _emit_to_stream(message, sys.stdout, end=end, flush=flush, level=level, **fields)
        return
    if stream is None and file is None and end == '\n':
        _emit_with_output(message, level=level, **fields)
        return
    target = stream or file or sys.stdout
    _emit_to_stream(message, target, end=end, flush=flush, level=level, **fields)


def emit_report(
    message: str,
    *,
    stream: Optional[Any] = None,
    level: str = 'info',
    flush: bool = True,
    **fields: Any,
) -> None:
    """Emit a human-facing multi-line report directly to a concrete stream.

    Args:
        message (str): Report text to emit.
        stream (Optional[Any]): Stream override; defaults to stdout.
        level (str): Log level label used when JSON logging is enabled.
        flush (bool): Flush the target stream after writing.
        **fields (Any): Structured report metadata emitted in JSON mode only.
    """
    report_fields = fields if is_log_json() else {}
    _emit_to_stream(
        message,
        stream or sys.stdout,
        end='\n',
        flush=flush,
        level=level,
        **report_fields,
    )


def emit_passthrough(
    message: str,
    *,
    stream: Optional[Any] = None,
    end: str = '\n',
    flush: bool = True,
) -> None:
    """Emit exact text without applying CLI log formatting.

    Args:
        message (str): Raw text payload to write.
        stream (Optional[Any]): Stream override; defaults to stdout.
        end (str): Trailing terminator to append.
        flush (bool): Flush the target stream after writing.
    """
    target = stream or sys.stdout
    _safe_write(target, str(message) + end)
    if flush:
        _safe_flush(target)


def emit_json_document(
    payload: Any,
    *,
    stream: Optional[Any] = None,
    flush: bool = True,
    indent: int = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
) -> None:
    """Emit one raw JSON document without CLI log wrapping.

    Args:
        payload (Any): JSON-serializable payload, or a pre-rendered JSON string.
        stream (Optional[Any]): Stream override; defaults to stdout.
        flush (bool): Flush the target stream after writing.
        indent (int): Indentation to use for rendered JSON payloads.
        ensure_ascii (bool): Whether to ASCII-escape output.
        sort_keys (bool): Whether to sort JSON object keys.
    """
    message = payload
    if not isinstance(payload, str):
        message = json.dumps(
            payload,
            indent=indent,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
        )
    emit_passthrough(str(message), stream=stream, flush=flush)


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_with_output(message: str, *, level: str, **fields: Any) -> None:
    _get_output().log(level, message, **fields)


def _should_emit_plain_multiline(
    *,
    message: str,
    fields: Dict[str, Any],
    stream: Optional[Any],
    file: Optional[Any],
    end: str,
) -> bool:
    if stream is not None or file is not None:
        return False
    if end != '\n':
        return False
    if fields:
        return False
    if is_log_json():
        return False
    return '\n' in message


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

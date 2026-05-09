"""CLI output helpers for governed tooling surfaces.

Responsibility: emit structured log lines and human-facing reports for CLI-facing tooling surfaces.
Usage: import from CLI, scripts, and runtime surfaces that need governed output emission.
Boundary: output formatting and stream emission only; no CLI parsing, filesystem access, or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
from contextlib import contextmanager
from typing import Dict
from typing import Iterator
from typing import Optional
from typing import TextIO
from typing import cast

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.logging.formatting import format_json_message
from di_effect_stdlib.logging.formatting import format_message
from di_effect_stdlib.logging.output import ConsoleOutput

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
    """Configure log output mode via environment flag."""
    if log_json:
        os.environ[LOG_JSON_ENV] = '1'
    else:
        os.environ.pop(LOG_JSON_ENV, None)
    _reset_output()


def is_log_json() -> bool:
    """Return True when JSON logging is enabled."""
    try:
        return get_env_bool(LOG_JSON_ENV, default=False)
    except ConfigError:
        return False


def emit(
    message: str,
    *,
    level: str = 'info',
    stream: Optional[object] = None,
    **fields: object,
) -> None:
    """Emit a structured log line."""
    if _output_suppressed():
        return
    if stream is None:
        _emit_with_output(message, level=level, **fields)
        return
    _emit_to_stream(message, stream, end='\n', flush=True, level=level, **fields)


def emit_line(
    *values: object,
    sep: str = ' ',
    end: str = '\n',
    file: Optional[object] = None,
    stream: Optional[object] = None,
    flush: bool = True,
    level: str = 'info',
    **fields: object,
) -> None:
    """Emit a line (like print) with optional structured fields."""
    if _output_suppressed():
        return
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
    stream: Optional[object] = None,
    level: str = 'info',
    flush: bool = True,
    **fields: object,
) -> None:
    """Emit a human-facing multi-line report directly to a concrete stream."""
    if _output_suppressed():
        return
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
    stream: Optional[object] = None,
    end: str = '\n',
    flush: bool = True,
) -> None:
    """Emit exact text without applying CLI log formatting."""
    target = stream or sys.stdout
    _safe_write(target, str(message) + end)
    if flush:
        _safe_flush(target)


def emit_json_document(
    payload: object,
    *,
    stream: Optional[object] = None,
    flush: bool = True,
    indent: int = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
) -> None:
    """Emit one raw JSON document without CLI log wrapping."""
    message = payload
    if not isinstance(payload, str):
        message = json.dumps(
            payload,
            indent=indent,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
        )
    emit_passthrough(str(message), stream=stream, flush=flush)


@contextmanager
def suppress_output() -> Iterator[None]:
    """Temporarily suppress governed output emitters."""
    global _SUPPRESS_COUNT  # noqa: PLW0603
    _SUPPRESS_COUNT += 1
    try:
        yield
    finally:
        _SUPPRESS_COUNT = max(0, _SUPPRESS_COUNT - 1)


# ============================================================================
# Private Helpers
# ============================================================================


def _format_log_message(message: str, *, level: str = 'info', **fields: object) -> str:
    if not is_log_json():
        return format_message(message, fields)
    return format_json_message(message, level, fields)


def _output_suppressed() -> bool:
    return _SUPPRESS_COUNT > 0


def _emit_with_output(message: str, *, level: str, **fields: object) -> None:
    _get_output().log(level, message, **fields)


def _should_emit_plain_multiline(
    *,
    message: str,
    fields: Dict[str, object],
    stream: Optional[object],
    file: Optional[object],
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
    target: object,
    *,
    end: str,
    flush: bool,
    level: str,
    **fields: object,
) -> None:
    line = _format_log_message(message, level=level, **fields)
    _safe_write(target, line + end)
    if flush:
        _safe_flush(target)


def _safe_write(target: object, payload: str) -> None:
    stream = cast(TextIO, target)
    try:
        stream.write(payload)
    except OSError as exc:
        if getattr(exc, 'errno', None) == _ERRNO_INVALID:
            return
        raise


def _safe_flush(target: object) -> None:
    stream = cast(TextIO, target)
    try:
        stream.flush()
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

_SUPPRESS_COUNT = 0
_OUTPUT: Dict[str, Optional[ConsoleOutput]] = {'value': None}

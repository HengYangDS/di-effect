"""Shared logging helpers for repo scripts."""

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

from di_effect_stdlib.config.env import get_env_bool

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
# Config
# ============================================================================

LOG_JSON_ENV = 'DI_EFFECT_LOG_JSON'

# ============================================================================
# Public API
# ============================================================================


def configure_logging(log_json: bool) -> None:
    if log_json:
        os.environ[LOG_JSON_ENV] = '1'
    else:
        os.environ.pop(LOG_JSON_ENV, None)


def is_log_json() -> bool:
    return get_env_bool(LOG_JSON_ENV, default=False)


def format_log_message(message: str, *, level: str = 'info', **fields: Any) -> str:
    if not is_log_json():
        return message
    payload: Dict[str, Any] = {
        'ts': _utc_now(),
        'level': level,
        'message': message,
    }
    if fields:
        payload.update(fields)
    return json.dumps(payload, ensure_ascii=True)


def emit(
    message: str,
    *,
    level: str = 'info',
    stream: Any = None,
    **fields: Any,
) -> None:
    if stream is None:
        stream = sys.stdout
    line = format_log_message(message, level=level, **fields)
    stream.write(line + '\n')
    stream.flush()


def emit_line(
    *values: Any,
    sep: str = ' ',
    end: str = '\n',
    file: Any = None,
    stream: Any = None,
    flush: bool = True,
    level: str = 'info',
    **fields: Any,
) -> None:
    message = sep.join(str(value) for value in values)
    line = format_log_message(message, level=level, **fields)
    if stream is None and file is not None:
        stream = file
    if stream is None:
        stream = sys.stdout
    stream.write(line + end)
    if flush:
        stream.flush()


# ============================================================================
# Helpers
# ============================================================================


def _utc_now() -> str:
    """Return utc now."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

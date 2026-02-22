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

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'configure_logging',
    'emit',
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
    raw = os.getenv(LOG_JSON_ENV, '')
    if not raw:
        return False
    return _truthy(raw)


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


# ============================================================================
# Helpers
# ============================================================================


def _utc_now() -> str:
    """Return utc now."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _truthy(value: str) -> bool:
    """Return truthy."""
    return value.strip().lower() in ('1', 'true', 'yes', 'on')

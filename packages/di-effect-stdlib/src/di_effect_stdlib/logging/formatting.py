"""Logging formatting helpers.

Responsibility: Format event messages and JSON payloads consistently.
Usage: Use from ConsoleOutput and CLI output for machine-facing log rendering.
Boundary: No logging configuration or stream I/O.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Dict
from typing import Mapping

import di_effect_stdlib.runtime.time as stdlib_time
from di_effect_core.serde.core import safe_encode

# ============================================================================
# Public API
# ============================================================================


def format_fields(fields: Mapping[str, object]) -> str:
    """Format fields as key=value pairs."""
    parts = []
    for key, value in fields.items():
        parts.append(f'{key}={_format_field_value(value)}')
    return ' '.join(parts)


def format_message(message: str, fields: Mapping[str, object]) -> str:
    """Format message with optional fields."""
    if not fields:
        return message
    if '{' in message:
        try:
            formatted = message.format(**fields)
        except Exception:  # noqa: BLE001
            formatted = None
        if formatted is not None:
            return formatted
    suffix = format_fields(fields)
    if not suffix:
        return message
    return f'{message} {suffix}'


def format_json_message(message: str, level: str, fields: Mapping[str, object]) -> str:
    """Format message as JSON payload."""
    payload: Dict[str, object] = {
        'ts': stdlib_time.utc_now(),
        'level': level,
        'message': message,
    }
    if fields:
        for key, value in fields.items():
            payload[key] = safe_encode(value)
    return json.dumps(payload, ensure_ascii=True)


# ============================================================================
# Private Helpers
# ============================================================================


def _format_field_value(value: object) -> str:
    encoded = safe_encode(value)
    if encoded is None:
        return '-'
    if isinstance(encoded, bool):
        return 'true' if encoded else 'false'
    if isinstance(encoded, (float, int)):
        return str(encoded)
    if isinstance(encoded, str):
        if not encoded:
            return '""'
        if _needs_quoting(encoded):
            return json.dumps(encoded, ensure_ascii=True)
        return encoded
    return json.dumps(encoded, ensure_ascii=True, sort_keys=True)


def _needs_quoting(value: str) -> bool:
    return any(char.isspace() or char in '"=:' for char in value)

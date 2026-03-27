"""Logging formatting helpers.

Responsibility: Format event messages and JSON payloads consistently.
Usage: Use from ConsoleOutput and CLI output for machine-facing log rendering.
Boundary: No logging configuration or stream I/O.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from typing import Any
from typing import Mapping

from di_effect_core.serde.core import safe_encode

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'format_fields',
    'format_message',
    'format_json_message',
    'utc_now',
]

# ============================================================================
# Public API
# ============================================================================


def utc_now() -> str:
    """Return UTC timestamp string.

    Returns:
        str: UTC timestamp in ISO-8601 format.
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def format_fields(fields: Mapping[str, Any]) -> str:
    """Format fields as key=value pairs.

    Args:
        fields (Mapping[str, Any]): Fields to format.

    Returns:
        str: Joined key=value string.
    """
    parts = []
    for key, value in fields.items():
        parts.append('{0}={1}'.format(key, _format_field_value(value)))
    return ' '.join(parts)


def format_message(message: str, fields: Mapping[str, Any]) -> str:
    """Format message with optional fields.

    Args:
        message (str): Message template or text.
        fields (Mapping[str, Any]): Structured fields to include.

    Returns:
        str: Rendered message string.
    """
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
    return '{0} {1}'.format(message, suffix)


def format_json_message(message: str, level: str, fields: Mapping[str, Any]) -> str:
    """Format message as JSON payload.

    Args:
        message (str): Message text.
        level (str): Log level label.
        fields (Mapping[str, Any]): Structured fields to include.

    Returns:
        str: JSON string payload.
    """
    payload = {
        'ts': utc_now(),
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


def _format_field_value(value: Any) -> str:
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

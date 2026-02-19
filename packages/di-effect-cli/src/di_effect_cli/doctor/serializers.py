"""Doctor output serialization.

Responsibility: Normalize values and emit JSON for doctor outputs.
Usage: Use to produce JSON-safe payloads in doctor commands.
Boundary: Does not persist data or manage schemas.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from typing import Any

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'emit_json',
    'format_value',
    'safe_json',
]

# ============================================================================
# Public API
# ============================================================================


def safe_json(value: object) -> object:
    """Normalize values into JSON-safe primitives.

    Args:
        value: Value to normalize for JSON serialization.

    Returns:
        A JSON-safe value composed of primitives, lists, and dicts.
    """
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): safe_json(val) for key, val in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [safe_json(item) for item in value]
    return str(value)


def format_value(value: object) -> str:
    """Format a value for CLI display.

    Args:
        value: Value to format for display.

    Returns:
        A JSON string when possible, falling back to repr.
    """
    if value is None:
        return 'null'
    try:
        return json.dumps(value, ensure_ascii=True)
    except TypeError:
        return repr(value)


def emit_json(payload: Any) -> None:
    """Emit JSON to stdout.

    Args:
        payload: Payload to serialize to JSON.
    """
    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + '\n')
    sys.stdout.flush()

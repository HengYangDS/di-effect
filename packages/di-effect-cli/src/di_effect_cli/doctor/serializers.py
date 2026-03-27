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
from pathlib import Path
from typing import Any

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'dump_json',
    'emit_json',
    'format_value',
    'json_line',
    'safe_json',
    'write_json',
]

# ============================================================================
# Public API
# ============================================================================


def safe_json(value: object) -> object:
    """Normalize values into JSON-safe primitives.

    Args:
        value (object): Value to normalize for JSON serialization.

    Returns:
        object: JSON-safe value composed of primitives, lists, and dicts.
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


def dump_json(payload: Any, *, indent: int = 2, sort_keys: bool = True) -> str:
    """Serialize a payload to JSON with doctor defaults.

    Args:
        payload (Any): Payload to serialize.
        indent (int): Indentation level for output.
        sort_keys (bool): Whether to sort keys for deterministic output.

    Returns:
        str: JSON-encoded payload.
    """
    return json.dumps(payload, ensure_ascii=True, indent=indent, sort_keys=sort_keys)


def json_line(payload: Any, *, indent: int = 2, sort_keys: bool = True) -> str:
    """Return a JSON string with a trailing newline.

    Args:
        payload (Any): Payload to serialize.
        indent (int): Indentation level for output.
        sort_keys (bool): Whether to sort keys for deterministic output.

    Returns:
        str: JSON-encoded payload with newline.
    """
    return dump_json(payload, indent=indent, sort_keys=sort_keys) + '\n'


def write_json(path: Path, payload: Any, *, indent: int = 2, sort_keys: bool = True) -> None:
    """Write JSON to a file with a trailing newline.

    Args:
        path (Path): File path to write.
        payload (Any): Payload to serialize.
        indent (int): Indentation level for output.
        sort_keys (bool): Whether to sort keys for deterministic output.
    """
    path.write_text(json_line(payload, indent=indent, sort_keys=sort_keys), encoding='utf-8')


def format_value(value: object) -> str:
    """Format a value for CLI display.

    Args:
        value (object): Value to format for display.

    Returns:
        str: JSON string when possible, falling back to repr.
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
        payload (Any): Payload to serialize to JSON.
    """
    sys.stdout.write(json_line(payload))
    sys.stdout.flush()

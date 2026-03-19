"""control-plane JSON helpers.

Responsibility: Serialize and persist control-plane JSON payloads.
Usage: Use dump_json/json_line/read_json/write_json for control-plane log files.
Boundary: No validation of payload semantics.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'dump_json',
    'json_line',
    'read_json',
    'write_json',
]

# ============================================================================
# Public API
# ============================================================================


def dump_json(
    payload: Mapping[str, Any],
    *,
    indent: Optional[int] = None,
    compact: bool = False,
) -> str:
    """Serialize a payload to JSON with standard repo defaults.

    Args:
        payload (Mapping[str, Any]): Payload to serialize.
        indent (Optional[int]): Indentation level (None for compact output).
        compact (bool): When True, emit compact separators.

    Returns:
        str: JSON string.
    """
    if compact:
        return json.dumps(payload, ensure_ascii=True, separators=(',', ':'))
    if indent is not None:
        return json.dumps(payload, ensure_ascii=True, indent=indent)
    return json.dumps(payload, ensure_ascii=True)


def json_line(payload: Mapping[str, Any]) -> str:
    """Return a compact JSON line with a trailing newline.

    Args:
        payload (Mapping[str, Any]): Payload to serialize.

    Returns:
        str: JSON-encoded line.
    """
    return dump_json(payload, compact=True) + '\n'


def write_json(
    path: Path,
    payload: Mapping[str, Any],
    *,
    indent: int = 2,
    mode: str = 'w',
) -> None:
    """Write a JSON payload to a file with a trailing newline.

    Args:
        path (Path): JSON file path.
        payload (Mapping[str, Any]): Payload to serialize.
        indent (int): Indentation level for the JSON output.
        mode (str): File mode (use 'x' for exclusive creation).
    """
    payload_text = dump_json(payload, indent=indent) + '\n'
    with path.open(mode, encoding='utf-8', newline='\n') as handle:
        handle.write(payload_text)


def read_json(path: Path) -> Optional[Dict[str, Any]]:
    """Read a JSON file and return a mapping.

    Args:
        path (Path): JSON file path.

    Returns:
        Optional[Dict[str, Any]]: Parsed JSON mapping or None on failure.
    """
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if isinstance(data, dict):
            return data
        return None
    except (OSError, json.JSONDecodeError):
        return None


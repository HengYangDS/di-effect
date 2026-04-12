"""Control-plane JSON helpers.

Responsibility: Serialize and persist control-plane JSON payloads.
Usage: Use dump_json/json_line/read_json/write_json for control-plane log files.
Boundary: No validation of payload semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_stdlib.config.loaders.files import dump_json_mapping
from di_effect_stdlib.config.loaders.files import jsonl_mapping_line
from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping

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
    return dump_json_mapping(
        payload,
        indent=None if compact else indent,
        ensure_ascii=True,
        sort_keys=False,
    )


def json_line(payload: Mapping[str, Any]) -> str:
    """Return a compact JSON line with a trailing newline.

    Args:
        payload (Mapping[str, Any]): Payload to serialize.

    Returns:
        str: JSON-encoded line.
    """
    return jsonl_mapping_line(payload, ensure_ascii=True, sort_keys=False)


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
    write_json_mapping(
        path,
        payload,
        indent=indent,
        ensure_ascii=True,
        sort_keys=False,
        mode=mode,
    )


def read_json(path: Path) -> Optional[Dict[str, Any]]:
    """Read a JSON file and return a mapping.

    Args:
        path (Path): JSON file path.

    Returns:
        Optional[Dict[str, Any]]: Parsed JSON mapping or None on failure.
    """
    try:
        return load_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return None

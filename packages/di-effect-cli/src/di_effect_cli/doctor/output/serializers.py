"""Doctor output serialization.

Responsibility: Normalize values and emit JSON for doctor outputs.
Usage: Use to produce JSON-safe payloads in doctor commands.
Boundary: Does not persist data or manage schemas.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document

# ============================================================================
# Public API
# ============================================================================


def safe_json(value: object) -> object:
    """Normalize values into JSON-safe primitives."""
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): safe_json(val) for key, val in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [safe_json(item) for item in value]
    return str(value)


def dump_json(payload: object, *, indent: int = 2, sort_keys: bool = True) -> str:
    """Serialize a payload to JSON with doctor defaults."""
    return dump_json_document(
        payload,
        indent=indent,
        ensure_ascii=True,
        sort_keys=sort_keys,
    )


def json_line(payload: object, *, indent: int = 2, sort_keys: bool = True) -> str:
    """Return a JSON string with a trailing newline."""
    return dump_json(payload, indent=indent, sort_keys=sort_keys) + '\n'


def write_json(path: Path, payload: object, *, indent: int = 2, sort_keys: bool = True) -> None:
    """Write JSON to a file with a trailing newline."""
    write_json_document(
        path,
        payload,
        indent=indent,
        ensure_ascii=True,
        sort_keys=sort_keys,
    )


def format_value(value: object) -> str:
    """Format a value for CLI display."""
    if value is None:
        return 'null'
    try:
        return dump_json_document(value, indent=None, ensure_ascii=True)
    except TypeError:
        return repr(value)


def emit_json(payload: object) -> None:
    """Emit JSON to stdout."""
    sys.stdout.write(json_line(payload))
    sys.stdout.flush()

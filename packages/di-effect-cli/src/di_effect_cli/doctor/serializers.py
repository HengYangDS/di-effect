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

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _safe_json(value: object) -> object:
    """Internal helper for safe JSON."""
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): _safe_json(val) for key, val in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_safe_json(item) for item in value]
    return str(value)


def _format_value(value: object) -> str:
    """Internal helper for format value."""
    if value is None:
        return 'null'
    try:
        return json.dumps(value, ensure_ascii=True)
    except TypeError:
        return repr(value)


def _emit_json(payload: Any) -> None:
    """Emit JSON."""
    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + '\n')
    sys.stdout.flush()

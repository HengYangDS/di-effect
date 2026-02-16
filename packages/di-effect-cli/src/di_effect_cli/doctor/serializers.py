"""Serialization helpers for doctor outputs."""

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
    '_emit_json',
    '_format_value',
    '_safe_json',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _safe_json(value: object) -> object:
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
    if value is None:
        return 'null'
    try:
        return json.dumps(value, ensure_ascii=True)
    except TypeError:
        return repr(value)


def _emit_json(payload: Any) -> None:
    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + '\n')
    sys.stdout.flush()

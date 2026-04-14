"""IR canonicalization helpers.

Responsibility: Canonicalize IR payloads for deterministic hashing.
Usage: Use to normalize IR payloads before CAS storage.
Boundary: Serialization only; no filesystem or network side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_core.serde.core import safe_encode

try:
    import di_effect_ir_canonicalizer  # type: ignore[import]
except ImportError:
    di_effect_ir_canonicalizer = None

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'canonicalize_ir',
    'canonicalize_value',
]

# ============================================================================
# Public API
# ============================================================================


def canonicalize_value(value: Any) -> Any:
    """Canonicalize values for deterministic IR payloads.

    Args:
        value (Any): Value to normalize for serialization.

    Returns:
        Any: Canonicalized value.
    """
    to_dict = getattr(value, 'to_dict', None)
    if callable(to_dict):
        try:
            mapped = to_dict()
        except Exception:  # noqa: BLE001
            mapped = None
        if mapped is not None:
            return canonicalize_value(mapped)
    encoded = safe_encode(value)
    if isinstance(encoded, Mapping):
        return _canonicalize_mapping(encoded)
    if isinstance(encoded, (list, tuple)):
        return [canonicalize_value(item) for item in encoded]
    if isinstance(encoded, set):
        return _canonicalize_sequence(sorted(encoded, key=_sort_key))
    return encoded


# ============================================================================
# Private Helpers
# ============================================================================


def canonicalize_ir(payload: Mapping[str, object]) -> str:
    """Canonicalize and hash one IR payload using the best available engine.

    Args:
        payload (Mapping[str, object]): IR payload to hash.

    Returns:
        str: Hexadecimal hash of the canonicalized payload.
    """
    import json

    canonical = canonicalize_value(payload)
    if di_effect_ir_canonicalizer:
        try:
            return cast(str, di_effect_ir_canonicalizer.canonicalize_ir(json.dumps(canonical)))
        except Exception:  # noqa: BLE001, S110
            # Fallback to pure-Python hashing if Rust engine fails
            pass

    # Fallback to pure-Python hashing
    import hashlib

    content = json.dumps(canonical, sort_keys=True)
    return hashlib.sha256(content.encode('utf-8')).hexdigest()


def _canonicalize_mapping(value: Mapping[object, object]) -> Dict[str, object]:
    payload: Dict[str, object] = {}
    for key in sorted(value.keys(), key=_sort_key):
        payload[str(key)] = canonicalize_value(value[key])
    return payload


def _canonicalize_sequence(value: Sequence[object]) -> Sequence[object]:
    return [canonicalize_value(item) for item in value]


def _sort_key(value: object) -> Tuple[str, str]:
    return (str(type(value).__name__), str(value))

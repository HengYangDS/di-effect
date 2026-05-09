"""Runtime shape normalization helpers.

Responsibility: Normalize dynamic JSON, TOML, and CLI payload fragments into typed shapes.
Usage: Import at dynamic payload boundaries before reading mapping keys or scalar values.
Boundary: No file IO, rendering, policy, or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable as IterableABC
from collections.abc import Mapping as MappingABC
from os import PathLike
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_tooling.process.commands.results.access import decode_external_text

# ============================================================================
# Public API
# ============================================================================


def mapping_or_empty(value: object) -> Dict[str, object]:
    """Return a string-keyed mapping copy or an empty mapping."""
    if not isinstance(value, MappingABC):
        return {}
    value_mapping = cast(Mapping[object, object], value)
    return {str(key): item for key, item in value_mapping.items()}


def mapping_values(value: object) -> List[Dict[str, object]]:
    """Return string-keyed mapping values from a dynamic mapping-like object."""
    if not isinstance(value, MappingABC):
        return []
    values = []
    for item in value.values():
        if isinstance(item, MappingABC):
            values.append(mapping_or_empty(item))
    return values


def mapping_sequence(value: object) -> List[Dict[str, object]]:
    """Return string-keyed mappings from a dynamic sequence-like object."""
    if not isinstance(value, (list, tuple)):
        return []
    return [mapping_or_empty(item) for item in value if isinstance(item, MappingABC)]


def string_sequence(value: object) -> List[str]:
    """Return strings from a dynamic sequence-like object."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, bytes):
        return [decode_external_text(value)]
    if not isinstance(value, IterableABC) or isinstance(value, MappingABC):
        return []
    return [str(item) for item in value]


def path_sequence(value: object) -> List[Path]:
    """Return paths from a dynamic scalar or sequence-like object."""
    if value is None:
        return []
    if isinstance(value, PathLike):
        return [Path(cast(PathLike[str], value))]
    return [Path(item) for item in string_sequence(value)]


def optional_text(value: object) -> Optional[str]:
    """Return stripped text or ``None``."""
    token = str(value or '').strip()
    return token or None


def int_value(value: object, *, default: int) -> int:
    """Return an integer from a dynamic scalar value."""
    if value is None:
        return default
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    text = str(value).strip()
    return int(text) if text else default


def float_value(value: object) -> float:
    """Return a float from a dynamic scalar value."""
    if isinstance(value, (int, float)):
        return float(value)
    return float(str(value).strip())

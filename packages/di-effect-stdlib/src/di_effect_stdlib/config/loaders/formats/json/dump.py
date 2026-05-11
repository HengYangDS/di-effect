"""JSON rendering helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Mapping as MappingABC
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional

# ============================================================================
# Public API
# ============================================================================


def dump_json_document(
    payload: object,
    *,
    indent: Optional[int] = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Optional[Callable[[object], object]] = None,
) -> str:
    """Serialize one JSON document with canonical file-boundary defaults."""
    return json.dumps(
        payload,
        ensure_ascii=ensure_ascii,
        indent=indent,
        sort_keys=sort_keys,
        default=default,
        separators=(',', ':') if indent is None else None,
    )


def dump_json_mapping(
    payload: Mapping[str, object],
    *,
    indent: Optional[int] = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Optional[Callable[[object], object]] = None,
) -> str:
    """Serialize one top-level JSON mapping with canonical defaults."""
    return dump_json_document(
        _require_mapping(payload, label='JSON payload'),
        indent=indent,
        ensure_ascii=ensure_ascii,
        sort_keys=sort_keys,
        default=default,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _require_mapping(payload: object, *, label: str) -> Dict[str, object]:
    """Return one mapping payload as a concrete dictionary."""
    if not isinstance(payload, MappingABC):
        raise TypeError(f'{label} must be a top-level object.')
    return {str(key): value for key, value in payload.items()}

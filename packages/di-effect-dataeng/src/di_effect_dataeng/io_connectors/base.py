"""Shared helpers for IO connector implementations.

Responsibility: Adapt shared helpers for IO connector implementations.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Iterable
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_PLUGIN_NAME
from di_effect_data.metadata_keys import DDB_TABLE_OPTIONS
from di_effect_data.metadata_keys import DDB_TABLE_PARTITION
from di_effect_data.metadata_keys import DDB_TABLE_TYPE
from di_effect_data.metadata_keys import DDB_TARGET_TABLE

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_DDB_PARAM_KEYS = (
    DDB_DATABASE,
    DDB_TARGET_TABLE,
    DDB_TABLE_TYPE,
    DDB_TABLE_PARTITION,
    DDB_TABLE_OPTIONS,
    DDB_PLUGIN_NAME,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_bytes(value: object) -> bytes:
    """Coerce bytes."""
    if isinstance(value, bytes):
        return value
    if isinstance(value, bytearray):
        return bytes(value)
    if isinstance(value, memoryview):
        return value.tobytes()
    if isinstance(value, str):
        return value.encode('utf-8')
    raise TypeError('payload must be bytes or str')


def _coerce_int(value: object, default: int) -> int:
    """Coerce int."""
    if value is None:
        return default
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    return default


def _coerce_float(value: object) -> float:
    """Coerce float."""
    if value is None:
        return 0.0
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return 0.0
    return float(str(value))


def _resolve_params(metadata: Mapping[str, object], key: str) -> MutableMapping[str, object]:
    """Resolve params."""
    params = metadata.get(key)
    if params is None:
        return {}
    if not isinstance(params, Mapping):
        raise TypeError(f'{key} must be a mapping')
    return dict(params)


def _resolve_path(metadata: Mapping[str, object], key: str) -> str:
    """Resolve path."""
    value = metadata.get(key)
    if value is None:
        raise ValueError(f'{key} is required')
    return str(value)


def _merge_ddb_params(
    metadata: Mapping[str, object], params: Mapping[str, object]
) -> MutableMapping[str, object]:
    """Merge ddb params."""
    merged = dict(params)
    for key in _DDB_PARAM_KEYS:
        if key in metadata and key not in merged:
            merged[key] = metadata.get(key)
    return merged


def _normalize_rows(rows: object) -> object:
    """Normalize rows."""
    if not isinstance(rows, (list, tuple)):
        return rows
    normalized = []
    for row in rows:
        if hasattr(row, '_mapping'):
            normalized.append(dict(row._mapping))  # SQLAlchemy rows
        elif isinstance(row, Mapping):
            normalized.append(dict(row))
        else:
            normalized.append(row)
    return normalized


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, object]], *, encoding: str) -> None:
    """Write jsonl."""
    with path.open('w', encoding=encoding) as handle:
        for row in rows:
            handle.write(json.dumps(row))
            handle.write('\n')


def _count_rows(data: object) -> Optional[int]:
    """Return count rows."""
    if isinstance(data, (list, tuple)):
        return len(data)
    return None


def _encode_jsonl(rows: Iterable[Mapping[str, object]], *, encoding: str) -> bytes:
    """Encode jsonl."""
    payload = []
    for row in rows:
        payload.append(json.dumps(row))
    return '\n'.join(payload).encode(encoding)


def _sqlite_type(value: object) -> str:
    """Return SQLite type."""
    if isinstance(value, bool):
        return 'INTEGER'
    if isinstance(value, int):
        return 'INTEGER'
    if isinstance(value, float):
        return 'REAL'
    return 'TEXT'


def _coerce_row_payload(rows: object) -> Tuple[Sequence[Mapping[str, object]], Optional[int]]:
    """Coerce row payload."""
    if isinstance(rows, (list, tuple)) and (not rows or isinstance(rows[0], Mapping)):
        return rows, len(rows)
    raise TypeError('rdbms sink expects a list of mappings')

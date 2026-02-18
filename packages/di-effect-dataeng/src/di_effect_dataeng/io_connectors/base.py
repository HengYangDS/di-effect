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

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_DDB_PARAM_KEYS = (
    'ddb.database',
    'ddb.target.table',
    'ddb.table.type',
    'ddb.table.partition',
    'ddb.table.options',
    'ddb.plugin.name',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_bytes(value: object) -> bytes:
    if isinstance(value, bytes):
        return value
    if isinstance(value, bytearray):
        return bytes(value)
    if isinstance(value, memoryview):
        return value.tobytes()
    if isinstance(value, str):
        return value.encode('utf-8')
    raise TypeError('payload must be bytes or str')


def _resolve_params(metadata: Mapping[str, object], key: str) -> MutableMapping[str, object]:
    params = metadata.get(key)
    if params is None:
        return {}
    if not isinstance(params, Mapping):
        raise TypeError(f'{key} must be a mapping')
    return dict(params)


def _resolve_path(metadata: Mapping[str, object], key: str) -> str:
    value = metadata.get(key)
    if value is None:
        raise ValueError(f'{key} is required')
    return str(value)


def _merge_ddb_params(
    metadata: Mapping[str, object], params: Mapping[str, object]
) -> MutableMapping[str, object]:
    merged = dict(params)
    for key in _DDB_PARAM_KEYS:
        if key in metadata and key not in merged:
            merged[key] = metadata.get(key)
    return merged


def _normalize_rows(rows: object) -> object:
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
    with path.open('w', encoding=encoding) as handle:
        for row in rows:
            handle.write(json.dumps(row))
            handle.write('\n')


def _count_rows(data: object) -> Optional[int]:
    if isinstance(data, (list, tuple)):
        return len(data)
    return None


def _encode_jsonl(rows: Iterable[Mapping[str, object]], *, encoding: str) -> bytes:
    payload = []
    for row in rows:
        payload.append(json.dumps(row))
    return '\n'.join(payload).encode(encoding)

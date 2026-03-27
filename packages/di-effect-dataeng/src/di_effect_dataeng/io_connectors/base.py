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
    """Coerce a payload into bytes.

    Args:
        value (object): Payload value to coerce.

    Returns:
        bytes: Byte representation of the payload.

    Raises:
        TypeError: If `value` is not bytes-like or string-like.
    """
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
    """Coerce a value into an integer.

    Args:
        value (object): Value to coerce.
        default (int): Fallback integer when coercion fails.

    Returns:
        int: Coerced integer value.
    """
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
    """Coerce a value into a float.

    Args:
        value (object): Value to coerce.

    Returns:
        float: Coerced float value.
    """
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
    """Resolve connector parameters from metadata.

    Args:
        metadata (Mapping[str, object]): Metadata mapping that may contain connector params.
        key (str): Metadata key that stores parameter mappings.

    Returns:
        MutableMapping[str, object]: Resolved parameter mapping.

    Raises:
        TypeError: If the metadata value for `key` is not a mapping.
    """
    params = metadata.get(key)
    if params is None:
        return {}
    if not isinstance(params, Mapping):
        raise TypeError(f'{key} must be a mapping')
    return dict(params)


def _resolve_path(metadata: Mapping[str, object], key: str) -> str:
    """Resolve a required path value from metadata.

    Args:
        metadata (Mapping[str, object]): Metadata mapping that may contain the path.
        key (str): Metadata key that stores the path value.

    Returns:
        str: Resolved path value.

    Raises:
        ValueError: If the metadata value for `key` is missing.
    """
    value = metadata.get(key)
    if value is None:
        raise ValueError(f'{key} is required')
    return str(value)


def _merge_ddb_params(
    metadata: Mapping[str, object], params: Mapping[str, object]
) -> MutableMapping[str, object]:
    """Merge DolphinDB parameters from metadata and explicit params.

    Args:
        metadata (Mapping[str, object]): Metadata mapping that may contain default DolphinDB params.
        params (Mapping[str, object]): Explicit parameter overrides.

    Returns:
        MutableMapping[str, object]: Merged DolphinDB parameter mapping.
    """
    merged = dict(params)
    for key in _DDB_PARAM_KEYS:
        if key in metadata and key not in merged:
            merged[key] = metadata.get(key)
    return merged


def _normalize_rows(rows: object) -> object:
    """Normalize row containers into mapping-like payloads when possible.

    Args:
        rows (object): Row payload to normalize.

    Returns:
        object: Normalized rows or the original value.
    """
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
    """Write rows to a JSONL file.

    Args:
        path (Path): Destination JSONL path.
        rows (Iterable[Mapping[str, object]]): Row mappings to serialize.
        encoding (str): Text encoding used when writing the file.
    """
    with path.open('w', encoding=encoding) as handle:
        for row in rows:
            handle.write(json.dumps(row))
            handle.write('\n')


def _count_rows(data: object) -> Optional[int]:
    """Return a row count for sequence-like data.

    Args:
        data (object): Candidate row payload.

    Returns:
        Optional[int]: Row count when `data` is list-like, otherwise `None`.
    """
    if isinstance(data, (list, tuple)):
        return len(data)
    return None


def _encode_jsonl(rows: Iterable[Mapping[str, object]], *, encoding: str) -> bytes:
    """Encode rows into JSONL bytes.

    Args:
        rows (Iterable[Mapping[str, object]]): Row mappings to serialize.
        encoding (str): Target byte encoding.

    Returns:
        bytes: Encoded JSONL payload.
    """
    payload = []
    for row in rows:
        payload.append(json.dumps(row))
    return '\n'.join(payload).encode(encoding)


def _sqlite_type(value: object) -> str:
    """Return the SQLite type for a sample value.

    Args:
        value (object): Sample value to inspect.

    Returns:
        str: SQLite column type name.
    """
    if isinstance(value, bool):
        return 'INTEGER'
    if isinstance(value, int):
        return 'INTEGER'
    if isinstance(value, float):
        return 'REAL'
    return 'TEXT'


def _coerce_row_payload(rows: object) -> Tuple[Sequence[Mapping[str, object]], Optional[int]]:
    """Coerce row payload into a sequence of mappings.

    Args:
        rows (object): Row payload to validate and normalize.

    Returns:
        Tuple[Sequence[Mapping[str, object]], Optional[int]]: Normalized row payload and optional row count.

    Raises:
        TypeError: If `rows` is not a sequence of mappings.
    """
    if isinstance(rows, (list, tuple)) and (not rows or isinstance(rows[0], Mapping)):
        return rows, len(rows)
    raise TypeError('rdbms sink expects a list of mappings')

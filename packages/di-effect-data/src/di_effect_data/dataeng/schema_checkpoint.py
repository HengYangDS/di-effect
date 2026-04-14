"""Schema checkpoint helpers.

Responsibility: Build and validate schema checkpoints from column lists.
Usage: Use to detect schema drift in data workflows.
Boundary: Does not manage schema registries.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from typing import Any
from typing import Mapping
from typing import Sequence
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_schema_checkpoint',
    'validate_schema_checkpoint',
]

# ============================================================================
# Public API
# ============================================================================


def build_schema_checkpoint(
    data: Any,
    *,
    name: str = 'unknown',
    version: str = 'unknown',
) -> Mapping[str, object]:
    """Build a schema checkpoint from data columns.

    Args:
        data (Any): Data object with columns/schema.
        name (str): Schema name.
        version (str): Schema version.

    Returns:
        Mapping[str, object]: Schema checkpoint mapping.
    """
    columns = _columns(data)
    return {
        'name': str(name),
        'version': str(version),
        'columns': columns,
        'hash': _hash_columns(columns),
    }


def validate_schema_checkpoint(
    data: Any,
    checkpoint: Mapping[str, object],
    *,
    allow_extra: bool = False,
) -> bool:
    """Validate data against a schema checkpoint.

    Args:
        data (Any): Data object with columns/schema.
        checkpoint (Mapping[str, object]): Schema checkpoint mapping.
        allow_extra (bool): Whether to allow extra columns.

    Returns:
        bool: `True` when data matches the checkpoint.

    Raises:
        TypeError: If checkpoint schema is invalid.
        ValueError: If columns do not match.
    """
    if not isinstance(checkpoint, Mapping):
        raise TypeError('checkpoint must be a mapping')
    expected = checkpoint.get('columns')
    if not isinstance(expected, (list, tuple)):
        raise TypeError('checkpoint columns must be a list')
    expected_set = {str(item) for item in expected}
    actual = _columns(data)
    actual_set = set(actual)
    missing = sorted(expected_set - actual_set)
    extra = sorted(actual_set - expected_set) if not allow_extra else []
    if missing or extra:
        detail = []
        if missing:
            detail.append(f'missing={",".join(missing)}')
        if extra:
            detail.append(f'extra={",".join(extra)}')
        raise ValueError('schema checkpoint mismatch: ' + '; '.join(detail))
    return True


# ============================================================================
# Private Helpers
# ============================================================================


def _columns(data: Any) -> Tuple[str, ...]:
    """Return columns.

    Args:
        data (Any): Data object exposing mapping, `columns`, or `schema.names`.

    Returns:
        Tuple[str, ...]: Normalized column names.

    Raises:
        TypeError: If `data` does not expose supported column metadata.
    """
    if isinstance(data, Mapping):
        return tuple(str(item) for item in data)
    columns = getattr(data, 'columns', None)
    if columns is not None:
        return tuple(str(item) for item in columns)
    schema = getattr(data, 'schema', None)
    names = getattr(schema, 'names', None) if schema is not None else None
    if names is not None:
        return tuple(str(item) for item in names)
    raise TypeError('schema checkpoint requires mapping or columns-like object')


def _hash_columns(columns: Sequence[str]) -> str:
    """Return a stable hash for columns.

    Args:
        columns (Sequence[str]): Ordered column names to hash.

    Returns:
        str: SHA-256 hash for the provided columns.
    """
    payload = ','.join(columns).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()

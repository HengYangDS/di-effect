"""Schema checkpoint helpers for canonical data contracts.

Responsibility: Build and validate schema checkpoints from column lists.
Usage: Use to snapshot tabular schema shape for compatibility gates and replay evidence.
Boundary: Does not manage registries or checkpoint persistence backends.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from typing import Mapping
from typing import Sequence
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


def build_schema_checkpoint(
    data: object,
    *,
    name: str = 'unknown',
    version: str = 'unknown',
) -> Mapping[str, object]:
    """Build a schema checkpoint from data columns."""
    columns = _columns(data)
    return {
        'name': str(name),
        'version': str(version),
        'columns': columns,
        'hash': _hash_columns(columns),
    }


def validate_schema_checkpoint(
    data: object,
    checkpoint: Mapping[str, object],
    *,
    allow_extra: bool = False,
) -> bool:
    """Validate data against a schema checkpoint."""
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


def _columns(data: object) -> Tuple[str, ...]:
    """Return columns."""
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
    """Return a stable hash for columns."""
    payload = ','.join(columns).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()

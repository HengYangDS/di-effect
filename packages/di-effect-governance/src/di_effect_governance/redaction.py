"""Redaction helpers.

Responsibility: Define redaction policies and masking utilities.
Usage: Use when enforcing governance redaction rules.
Boundary: Does not apply storage-level enforcement.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'normalize_redact_keys',
    'redact_from_metadata',
    'redact_record',
    'redact_records',
]

# ============================================================================
# Public API
# ============================================================================


def normalize_redact_keys(keys: Optional[object]) -> Tuple[str, ...]:
    """Normalize redaction keys input into a tuple.

    Args:
        keys (Optional[object]): String, list/tuple, or `None`.

    Returns:
        Tuple[str, ...]: Normalized redaction keys.

    Raises:
        TypeError: If keys is not a supported type.
    """
    if keys is None:
        return ()
    if isinstance(keys, str):
        parts = [item.strip() for item in keys.split(',') if item.strip()]
        return tuple(parts)
    if isinstance(keys, (list, tuple)):
        return tuple(str(item) for item in keys)
    raise TypeError('governance.redact_keys must be a string or list')


def redact_record(
    record: Mapping[str, object], *, keys: Sequence[str], mask: str = '***'
) -> Mapping[str, object]:
    """Redact keys in a single record.

    Args:
        record (Mapping[str, object]): Record mapping to redact.
        keys (Sequence[str]): Keys to redact.
        mask (str): Mask value to apply.

    Returns:
        Mapping[str, object]: Redacted record mapping.

    Raises:
        TypeError: If record is not a mapping.
    """
    if not isinstance(record, Mapping):
        raise TypeError('record must be a mapping')
    redact_keys = {str(key) for key in keys}
    if not redact_keys:
        return dict(record)
    redacted: Dict[str, object] = {}
    for key, value in record.items():
        if str(key) in redact_keys:
            redacted[key] = mask
        else:
            redacted[key] = value
    return redacted


def redact_records(
    records: Iterable[Mapping[str, object]],
    *,
    keys: Sequence[str],
    mask: str = '***',
) -> Tuple[Mapping[str, object], ...]:
    """Redact keys in a collection of records.

    Args:
        records (Iterable[Mapping[str, object]]): Iterable of record mappings.
        keys (Sequence[str]): Keys to redact.
        mask (str): Mask value to apply.

    Returns:
        Tuple[Mapping[str, object], ...]: Tuple of redacted records.
    """
    return tuple(redact_record(record, keys=keys, mask=mask) for record in records)


def redact_from_metadata(
    records: Iterable[Mapping[str, object]],
    metadata: Mapping[str, object],
    *,
    mask: str = '***',
) -> Tuple[Mapping[str, object], ...]:
    """Redact records using metadata-defined keys.

    Args:
        records (Iterable[Mapping[str, object]]): Iterable of record mappings.
        metadata (Mapping[str, object]): Metadata mapping containing redaction keys.
        mask (str): Mask value to apply.

    Returns:
        Tuple[Mapping[str, object], ...]: Tuple of redacted records.

    Raises:
        TypeError: If metadata is not a mapping.
    """
    if not isinstance(metadata, Mapping):
        raise TypeError('metadata must be a mapping')
    keys = normalize_redact_keys(metadata.get('governance.redact_keys'))
    if not keys:
        return tuple(dict(record) for record in records)
    return redact_records(records, keys=keys, mask=mask)

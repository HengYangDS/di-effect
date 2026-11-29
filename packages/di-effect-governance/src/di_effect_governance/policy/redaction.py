"""Redaction helpers.

Responsibility: Mask the values of named keys in records the kit outputs.
Usage: Use to mask keys named directly or by the metadata key ``governance.redact_keys``.
Boundary: Masks values only; it is not access control and decides nothing about who reads data.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence

# ============================================================================
# Public API
# ============================================================================


def normalize_redact_keys(keys: object | None) -> tuple[str, ...]:
    """Normalize redaction keys input into a tuple."""
    if keys is None:
        return ()
    if isinstance(keys, str):
        parts = [item.strip() for item in keys.split(",") if item.strip()]
        return tuple(parts)
    if isinstance(keys, (list, tuple)):
        return tuple(str(item) for item in keys)
    raise TypeError("governance.redact_keys must be a string or list")


def redact_record(
    record: Mapping[str, object], *, keys: Sequence[str], mask: str = "***"
) -> Mapping[str, object]:
    """Redact keys in a single record."""
    if not isinstance(record, Mapping):
        raise TypeError("record must be a mapping")
    redact_keys = {str(key) for key in keys}
    if not redact_keys:
        return dict(record)
    redacted: dict[str, object] = {}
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
    mask: str = "***",
) -> tuple[Mapping[str, object], ...]:
    """Redact keys in a collection of records."""
    return tuple(redact_record(record, keys=keys, mask=mask) for record in records)


def redact_from_metadata(
    records: Iterable[Mapping[str, object]],
    metadata: Mapping[str, object],
    *,
    mask: str = "***",
) -> tuple[Mapping[str, object], ...]:
    """Redact records using metadata-defined keys."""
    if not isinstance(metadata, Mapping):
        raise TypeError("metadata must be a mapping")
    keys = normalize_redact_keys(metadata.get("governance.redact_keys"))
    if not keys:
        return tuple(dict(record) for record in records)
    return redact_records(records, keys=keys, mask=mask)

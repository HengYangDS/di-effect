"""Documentation naming policy exception binding.

Responsibility: validate structured exception rows and bind them into policy namespaces.
Usage: import from doc naming defaults loading and focused policy tests.
Boundary: exception rows only; scalar normalization and TOML loading live in siblings.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import timedelta
from typing import TYPE_CHECKING
from typing import cast

from di_effect_stdlib.runtime.time import utc_today
from di_effect_tooling.repo.docs.governance.naming.model import DocNamingExceptionEntry
from di_effect_tooling.repo.docs.governance.naming.normalization import as_iso_date
from di_effect_tooling.repo.docs.governance.naming.normalization import normalize_exception_value
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string

if TYPE_CHECKING:
    from collections.abc import Mapping

# ============================================================================
# Public API
# ============================================================================


def current_utc_date() -> date:
    """Return the current UTC calendar date for expiry validation."""
    return utc_today()


def validate_exception_expiry(
    *,
    label: str,
    value: str,
    expires_on: date,
    today: date,
    review_window_days: int,
) -> None:
    """Validate one exception expiry against expiration and review-window policy."""
    if expires_on < today:
        raise ValueError(f'{label}.{value}.expires_on expired on {expires_on.isoformat()}')
    review_cutoff = today + timedelta(days=review_window_days)
    if expires_on <= review_cutoff:
        days_remaining = (expires_on - today).days
        message = (
            f'{label}.{value}.expires_on enters the {review_window_days}-day review window on {expires_on.isoformat()} '
            f'({days_remaining} day(s) remaining)'
        )
        raise ValueError(message)


def as_exception_tuple(
    raw: object,
    *,
    label: str,
    value_field: str,
    value_kind: str,
    review_window_days: int,
) -> tuple[DocNamingExceptionEntry, ...]:
    """Return validated structured exception entries from one raw TOML list."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    entries = []
    seen = set()
    today = current_utc_date()
    for raw_item in raw:
        if not isinstance(raw_item, dict):
            raise TypeError(f'Expected {label} list[table]')
        item = cast('Mapping[str, object]', raw_item)
        entry_label = f'{label}.{value_field}'
        value = normalize_exception_value(
            item.get(value_field), label=entry_label, value_kind=value_kind
        )
        if value in seen:
            raise ValueError(f'Duplicate {label} entry: {value}')
        seen.add(value)
        owner = require_string(item.get('owner'), field=f'{label}.{value}.owner')
        reason = require_string(item.get('reason'), field=f'{label}.{value}.reason')
        expires_on = as_iso_date(item.get('expires_on'), label=f'{label}.{value}.expires_on')
        validate_exception_expiry(
            label=label,
            value=value,
            expires_on=expires_on,
            today=today,
            review_window_days=review_window_days,
        )
        entries.append(
            DocNamingExceptionEntry(
                value=value,
                owner=owner,
                reason=reason,
                expires_on=expires_on,
            )
        )
    return tuple(entries)


def entry_values(entries: tuple[DocNamingExceptionEntry, ...]) -> tuple[str, ...]:
    """Return flattened exception values in declaration order."""
    return tuple(entry.value for entry in entries)


def bind_exception_fields(
    namespace: dict[str, object],
    table: dict,
    *,
    review_window_days: int,
    bindings: tuple[tuple[str, str, str, str, str], ...],
) -> None:
    """Bind structured exception rows and their flattened value tuples."""
    for target_name, values_name, key, value_field, value_kind in bindings:
        exceptions = as_exception_tuple(
            table.get(key, []),
            label=f'allow.{key}',
            value_field=value_field,
            value_kind=value_kind,
            review_window_days=review_window_days,
        )
        namespace[target_name] = exceptions
        namespace[values_name] = entry_values(exceptions)

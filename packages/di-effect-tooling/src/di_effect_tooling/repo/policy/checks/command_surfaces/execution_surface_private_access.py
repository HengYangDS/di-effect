"""Execution-surface private-access policy helpers.

Responsibility: Load execution-surface private-access guardrails from policy TOML.
Usage: Import constants in execution-surface private-access checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import timedelta
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Dict
from typing import Mapping
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.stdlib.datetime import date_fromisoformat
from di_effect_stdlib.runtime.time import utc_today
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_bool_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_scalar import require_int
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string

# ============================================================================
# Types and Constants
# ============================================================================

EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_ENV = (
    'DI_EFFECT_EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_PATH'
)
EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/execution_surface_private_access.toml'
)
EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_PATH = (
    EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_DEFAULT_PATH.as_posix()
)
EXECUTION_SURFACE_PRIVATE_ACCESS_EXTENSIONLESS_PATHS: Tuple[str, ...] = (
    GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS
)
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS',
    'EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_SUFFIXES',
    'EXECUTION_SURFACE_PRIVATE_ACCESS_EXCLUDE_PATHS',
    'EXECUTION_SURFACE_PRIVATE_ACCESS_EXCEPTION_REVIEW_WINDOW_DAYS',
    'EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS',
    'EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIRS',
    'EXECUTION_SURFACE_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST',
)

# ============================================================================
# Exceptions
# ============================================================================


@frozen
class ExecutionSurfacePrivateAccessException:
    """One structured execution-surface private-access exception entry."""

    pair: str
    owner: str
    reason: str
    expires_on: date


if TYPE_CHECKING:
    EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS: Tuple[str, ...]
    EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_SUFFIXES: Tuple[str, ...]
    EXECUTION_SURFACE_PRIVATE_ACCESS_EXCLUDE_PATHS: Tuple[str, ...]
    EXECUTION_SURFACE_PRIVATE_ACCESS_EXCEPTION_REVIEW_WINDOW_DAYS: int
    EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS: Tuple[
        ExecutionSurfacePrivateAccessException,
        ...,
    ]
    EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIRS: Tuple[str, ...]
    EXECUTION_SURFACE_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST: bool

# ============================================================================
# Private Helpers
# ============================================================================


def _as_iso_date(raw: object, *, label: str) -> date:
    token = require_string(raw, field=label)
    try:
        return date_fromisoformat(token)
    except ValueError as exc:
        raise ValueError(f'{label} must use YYYY-MM-DD: {token!r}') from exc


def _parse_pair_token(raw: object, *, label: str) -> str:
    token = require_string(raw, field=label)
    if '|' not in token:
        raise ValueError(f'{label} entries must use path|module format')
    raw_path, raw_target = token.split('|', 1)
    path_token = normalize_rel_path(raw_path)
    target_token = raw_target.strip()
    if not path_token or not target_token:
        raise ValueError(f'{label} entries require non-empty path and module')
    return f'{path_token}|{target_token}'


def _validate_exception_expiry(
    *,
    pair: str,
    expires_on: date,
    review_window_days: int,
) -> None:
    today = utc_today()
    if expires_on < today:
        raise ValueError(f'allowed_pairs.{pair}.expires_on expired on {expires_on.isoformat()}')
    review_cutoff = today + timedelta(days=review_window_days)
    if expires_on <= review_cutoff:
        days_remaining = (expires_on - today).days
        message = (
            f'allowed_pairs.{pair}.expires_on enters the {review_window_days}-day review window on {expires_on.isoformat()} '
            f'({days_remaining} day(s) remaining)'
        )
        raise ValueError(message)


def _parse_allowed_pairs(
    raw: object,
    *,
    review_window_days: int,
) -> Tuple[ExecutionSurfacePrivateAccessException, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected allowed_pairs list, got {type(raw).__name__}')
    pairs = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected allowed_pairs list[table], got {type(item).__name__}')
        row = cast(Mapping[str, object], item)
        pair = _parse_pair_token(row.get('pair'), label='allowed_pairs.pair')
        if pair in seen:
            raise ValueError(f'Duplicate allowed_pairs entry: {pair}')
        seen.add(pair)
        expires_on = _as_iso_date(row.get('expires_on'), label=f'allowed_pairs.{pair}.expires_on')
        _validate_exception_expiry(
            pair=pair,
            expires_on=expires_on,
            review_window_days=review_window_days,
        )
        pairs.append(
            ExecutionSurfacePrivateAccessException(
                pair=pair,
                owner=require_string(
                    row.get('owner'),
                    field=f'allowed_pairs.{pair}.owner',
                ),
                reason=require_string(
                    row.get('reason'),
                    field=f'allowed_pairs.{pair}.reason',
                ),
                expires_on=expires_on,
            )
        )
    return tuple(pairs)


def _flatten_pairs(entries: Tuple[ExecutionSurfacePrivateAccessException, ...]) -> Tuple[str, ...]:
    return tuple(entry.pair for entry in entries)


def _apply_payload(namespace: Dict[str, object], payload: dict) -> None:
    module_globals = namespace
    scan = payload['scan']
    bind_path_tuple_fields(
        module_globals,
        scan,
        section='scan',
        bindings=(
            ('EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS', 'roots'),
            ('EXECUTION_SURFACE_PRIVATE_ACCESS_EXCLUDE_PATHS', 'exclude_paths'),
        ),
    )
    bind_string_tuple_fields(
        module_globals,
        scan,
        section='scan',
        bindings=(('EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_SUFFIXES', 'suffixes'),),
    )

    governance = payload.get('governance') or {}
    review_window_days = require_int(
        governance.get('review_window_days', 30),
        field='governance.review_window_days',
        minimum=1,
    )
    module_globals['EXECUTION_SURFACE_PRIVATE_ACCESS_EXCEPTION_REVIEW_WINDOW_DAYS'] = (
        review_window_days
    )

    rules = payload['rules']
    pair_exceptions = _parse_allowed_pairs(
        rules['allowed_pairs'],
        review_window_days=review_window_days,
    )
    module_globals['EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS'] = pair_exceptions
    module_globals['EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIRS'] = _flatten_pairs(
        pair_exceptions
    )
    bind_bool_fields(
        module_globals,
        rules,
        section='rules',
        bindings=(
            ('EXECUTION_SURFACE_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST', 'fail_on_stale_allowlist'),
        ),
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_ENV,
    default_rel=EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)

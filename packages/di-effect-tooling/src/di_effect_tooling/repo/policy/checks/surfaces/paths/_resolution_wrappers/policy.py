"""Path-resolution wrapper policy helpers.

Responsibility: load path-resolution wrapper guardrails from policy TOML.
Usage: import constants in wrapper-regression checks.
Boundary: parse policy file with strict validation only.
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

PATH_RESOLUTION_WRAPPER_POLICY_ENV = 'DI_EFFECT_PATH_RESOLUTION_WRAPPER_POLICY_PATH'
PATH_RESOLUTION_WRAPPER_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/path_resolution_wrappers.toml'
)
PATH_RESOLUTION_WRAPPER_POLICY_PATH = PATH_RESOLUTION_WRAPPER_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'PATH_RESOLUTION_WRAPPER_SCAN_ROOTS',
    'PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES',
    'PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS',
    'PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES',
    'PATH_RESOLUTION_WRAPPER_EXCEPTION_REVIEW_WINDOW_DAYS',
    'PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPER_EXCEPTIONS',
    'PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS',
    'PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST',
)

# ============================================================================
# Exceptions
# ============================================================================


@frozen
class PathResolutionWrapperException:
    """One structured path-resolution wrapper exception entry."""

    wrapper: str
    owner: str
    reason: str
    expires_on: date


if TYPE_CHECKING:
    PATH_RESOLUTION_WRAPPER_SCAN_ROOTS: Tuple[str, ...]
    PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES: Tuple[str, ...]
    PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS: Tuple[str, ...]
    PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES: Tuple[str, ...]
    PATH_RESOLUTION_WRAPPER_EXCEPTION_REVIEW_WINDOW_DAYS: int
    PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPER_EXCEPTIONS: Tuple[
        PathResolutionWrapperException,
        ...,
    ]
    PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS: Tuple[str, ...]
    PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST: bool

# ============================================================================
# Private Helpers
# ============================================================================


def _as_iso_date(raw: object, *, label: str) -> date:
    token = require_string(raw, field=label)
    try:
        return date_fromisoformat(token)
    except ValueError as exc:
        raise ValueError(f'{label} must use YYYY-MM-DD: {token!r}') from exc


def _parse_wrapper_token(raw: object, *, label: str) -> str:
    token = require_string(raw, field=label)
    if ':' not in token:
        raise ValueError(f'{label} entries must use path:function_name format')
    raw_path, raw_name = token.split(':', 1)
    path_token = normalize_rel_path(raw_path)
    name_token = raw_name.strip()
    if not path_token or not name_token:
        raise ValueError(f'{label} entries require non-empty path and function name')
    return f'{path_token}:{name_token}'


def _validate_exception_expiry(
    *,
    wrapper: str,
    expires_on: date,
    review_window_days: int,
) -> None:
    today = utc_today()
    if expires_on < today:
        raise ValueError(
            f'allowed_wrappers.{wrapper}.expires_on expired on {expires_on.isoformat()}'
        )
    review_cutoff = today + timedelta(days=review_window_days)
    if expires_on <= review_cutoff:
        days_remaining = (expires_on - today).days
        message = (
            f'allowed_wrappers.{wrapper}.expires_on enters the {review_window_days}-day review window on {expires_on.isoformat()} '
            f'({days_remaining} day(s) remaining)'
        )
        raise ValueError(message)


def _parse_allowed_wrappers(
    raw: object,
    *,
    review_window_days: int,
) -> Tuple[PathResolutionWrapperException, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected allowed_wrappers list, got {type(raw).__name__}')
    wrappers = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected allowed_wrappers list[table], got {type(item).__name__}')
        row = cast(Mapping[str, object], item)
        wrapper = _parse_wrapper_token(row.get('wrapper'), label='allowed_wrappers.wrapper')
        if wrapper in seen:
            raise ValueError(f'Duplicate allowed_wrappers entry: {wrapper}')
        seen.add(wrapper)
        expires_on = _as_iso_date(
            row.get('expires_on'),
            label=f'allowed_wrappers.{wrapper}.expires_on',
        )
        _validate_exception_expiry(
            wrapper=wrapper,
            expires_on=expires_on,
            review_window_days=review_window_days,
        )
        wrappers.append(
            PathResolutionWrapperException(
                wrapper=wrapper,
                owner=require_string(
                    row.get('owner'),
                    field=f'allowed_wrappers.{wrapper}.owner',
                ),
                reason=require_string(
                    row.get('reason'),
                    field=f'allowed_wrappers.{wrapper}.reason',
                ),
                expires_on=expires_on,
            )
        )
    return tuple(wrappers)


def _flatten_wrappers(
    entries: Tuple[PathResolutionWrapperException, ...],
) -> Tuple[str, ...]:
    return tuple(entry.wrapper for entry in entries)


def _apply_payload(namespace: Dict[str, object], payload: dict) -> None:
    scan = payload['scan']
    bind_path_tuple_fields(
        namespace,
        scan,
        section='scan',
        bindings=(
            ('PATH_RESOLUTION_WRAPPER_SCAN_ROOTS', 'roots'),
            ('PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS', 'exclude_paths'),
        ),
    )
    bind_string_tuple_fields(
        namespace,
        scan,
        section='scan',
        bindings=(('PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES', 'suffixes'),),
    )

    governance = payload.get('governance') or {}
    review_window_days = require_int(
        governance.get('review_window_days', 30),
        field='governance.review_window_days',
        minimum=1,
    )
    namespace['PATH_RESOLUTION_WRAPPER_EXCEPTION_REVIEW_WINDOW_DAYS'] = review_window_days

    rules = payload['rules']
    bind_string_tuple_fields(
        namespace,
        rules,
        section='rules',
        bindings=(('PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES', 'resolver_function_names'),),
    )
    namespace['PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPER_EXCEPTIONS'] = _parse_allowed_wrappers(
        rules['allowed_wrappers'],
        review_window_days=review_window_days,
    )
    namespace['PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS'] = _flatten_wrappers(
        namespace['PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPER_EXCEPTIONS']
    )
    bind_bool_fields(
        namespace,
        rules,
        section='rules',
        bindings=(('PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST', 'fail_on_stale_allowlist'),),
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=PATH_RESOLUTION_WRAPPER_POLICY_ENV,
    default_rel=PATH_RESOLUTION_WRAPPER_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)

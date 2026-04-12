"""Path-resolution wrapper policy helpers.

Responsibility: Load path-resolution wrapper guardrails from policy TOML.
Usage: Import constants in wrapper-regression checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Any
from typing import Mapping
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_compat.datetime import date_fromisoformat
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPER_EXCEPTIONS',
    'PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS',
    'PATH_RESOLUTION_WRAPPER_EXCEPTION_REVIEW_WINDOW_DAYS',
    'PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS',
    'PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST',
    'PATH_RESOLUTION_WRAPPER_POLICY_DEFAULT_PATH',
    'PATH_RESOLUTION_WRAPPER_POLICY_ENV',
    'PATH_RESOLUTION_WRAPPER_POLICY_PATH',
    'PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES',
    'PATH_RESOLUTION_WRAPPER_SCAN_ROOTS',
    'PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES',
    'PathResolutionWrapperException',
]

# ============================================================================
# Types and Constants
# ============================================================================

PATH_RESOLUTION_WRAPPER_POLICY_ENV = 'DI_EFFECT_PATH_RESOLUTION_WRAPPER_POLICY_PATH'
PATH_RESOLUTION_WRAPPER_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/path_resolution_wrappers.toml'
)
PATH_RESOLUTION_WRAPPER_POLICY_PATH = PATH_RESOLUTION_WRAPPER_POLICY_DEFAULT_PATH.as_posix()
PATH_RESOLUTION_WRAPPER_SCAN_ROOTS: Tuple[str, ...] = ()
PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES: Tuple[str, ...] = ()
PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS: Tuple[str, ...] = ()
PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES: Tuple[str, ...] = ()
PATH_RESOLUTION_WRAPPER_EXCEPTION_REVIEW_WINDOW_DAYS = 30
PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPER_EXCEPTIONS: Tuple[
    'PathResolutionWrapperException', ...
] = ()
PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS: Tuple[str, ...] = ()
PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST = True


@frozen
class PathResolutionWrapperException:
    """One structured path-resolution wrapper exception entry.

    Attributes:
        wrapper (str): Allowed wrapper in ``path:function_name`` format.
        owner (str): Owner accountable for retiring the exception.
        reason (str): Human-readable reason for the exception.
        expires_on (date): Review expiry date for the exception.
    """

    wrapper: str
    owner: str
    reason: str
    expires_on: date


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string(raw: object, *, label: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = raw.strip()
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _as_positive_int(raw: object, *, label: str) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise TypeError(f'Expected {label} int, got {type(raw).__name__}')
    if raw <= 0:
        raise ValueError(f'{label} must be positive')
    return raw


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        normalize_paths (bool): Normalize values as repo-relative paths.

    Returns:
        Tuple[str, ...]: Normalized non-empty string values.

    Raises:
        TypeError: If ``raw`` is not ``list[str]``.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _as_iso_date(raw: object, *, label: str) -> date:
    token = _as_string(raw, label=label)
    try:
        return date_fromisoformat(token)
    except ValueError as exc:
        raise ValueError(f'{label} must use YYYY-MM-DD: {token!r}') from exc


def _current_utc_date() -> date:
    return datetime.now(timezone.utc).date()


def _parse_wrapper_token(raw: object, *, label: str) -> str:
    """Parse one wrapper token in ``path:function_name`` format.

    Args:
        raw (object): Raw wrapper token.
        label (str): Error label.

    Returns:
        str: Normalized wrapper entry.

    Raises:
        TypeError: If ``raw`` is not ``str``.
        ValueError: If an entry is malformed or empty.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = _as_string(raw, label=label)
    if ':' not in token:
        raise ValueError(f'{label} entries must use path:function_name format')
    raw_path, raw_name = token.split(':', 1)
    path_token = normalize_rel_path(raw_path)
    name_token = raw_name.strip()
    if not path_token or not name_token:
        raise ValueError(f'{label} entries require non-empty path and function name')
    return '{0}:{1}'.format(path_token, name_token)


def _validate_exception_expiry(
    *,
    wrapper: str,
    expires_on: date,
    review_window_days: int,
) -> None:
    today = _current_utc_date()
    if expires_on < today:
        raise ValueError(
            f'allowed_wrappers.{wrapper}.expires_on expired on {expires_on.isoformat()}'
        )
    review_cutoff = today + timedelta(days=review_window_days)
    if expires_on <= review_cutoff:
        days_remaining = (expires_on - today).days
        message = (
            'allowed_wrappers.{0}.expires_on enters the {1}-day review window on {2} '
            '({3} day(s) remaining)'.format(
                wrapper,
                review_window_days,
                expires_on.isoformat(),
                days_remaining,
            )
        )
        raise ValueError(message)


def _parse_allowed_wrappers(
    raw: object,
    *,
    review_window_days: int,
) -> Tuple[PathResolutionWrapperException, ...]:
    """Parse structured wrapper exception entries.

    Args:
        raw (object): Raw wrapper exception payload.
        review_window_days (int): Review window used for stale-entry validation.

    Returns:
        Tuple[PathResolutionWrapperException, ...]: Parsed structured wrapper exceptions.

    Raises:
        TypeError: If the payload shape is not ``list[table]``.
        ValueError: If an entry is malformed, duplicated, or enters the review window.
    """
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
            cast(Any, PathResolutionWrapperException)(
                wrapper=wrapper,
                owner=_as_string(row.get('owner'), label=f'allowed_wrappers.{wrapper}.owner'),
                reason=_as_string(row.get('reason'), label=f'allowed_wrappers.{wrapper}.reason'),
                expires_on=expires_on,
            )
        )
    return tuple(wrappers)


def _flatten_wrappers(
    entries: Tuple[PathResolutionWrapperException, ...],
) -> Tuple[str, ...]:
    return tuple(entry.wrapper for entry in entries)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global PATH_RESOLUTION_WRAPPER_SCAN_ROOTS  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_EXCEPTION_REVIEW_WINDOW_DAYS  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPER_EXCEPTIONS  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST  # noqa: PLW0603

    scan = payload['scan']
    PATH_RESOLUTION_WRAPPER_SCAN_ROOTS = _as_string_tuple(
        scan['roots'],
        normalize_paths=True,
    )
    PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES = _as_string_tuple(scan['suffixes'])
    PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS = _as_string_tuple(
        scan['exclude_paths'],
        normalize_paths=True,
    )

    governance = payload.get('governance') or {}
    PATH_RESOLUTION_WRAPPER_EXCEPTION_REVIEW_WINDOW_DAYS = _as_positive_int(
        governance.get('review_window_days', 30),
        label='governance.review_window_days',
    )

    rules = payload['rules']
    PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES = _as_string_tuple(rules['resolver_function_names'])
    PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPER_EXCEPTIONS = _parse_allowed_wrappers(
        rules['allowed_wrappers'],
        review_window_days=PATH_RESOLUTION_WRAPPER_EXCEPTION_REVIEW_WINDOW_DAYS,
    )
    PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS = _flatten_wrappers(
        PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPER_EXCEPTIONS
    )
    PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST = bool(rules['fail_on_stale_allowlist'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=PATH_RESOLUTION_WRAPPER_POLICY_ENV,
    default_rel=PATH_RESOLUTION_WRAPPER_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)

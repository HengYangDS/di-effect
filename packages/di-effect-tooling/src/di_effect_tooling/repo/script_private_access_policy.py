"""Script private-access policy helpers.

Responsibility: Load script private-access guardrails from policy TOML.
Usage: Import constants in script private-access checks.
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
    'SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS',
    'SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS',
    'SCRIPT_PRIVATE_ACCESS_EXCEPTION_REVIEW_WINDOW_DAYS',
    'SCRIPT_PRIVATE_ACCESS_EXCLUDE_PATHS',
    'SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST',
    'SCRIPT_PRIVATE_ACCESS_POLICY_DEFAULT_PATH',
    'SCRIPT_PRIVATE_ACCESS_POLICY_ENV',
    'SCRIPT_PRIVATE_ACCESS_POLICY_PATH',
    'SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS',
    'SCRIPT_PRIVATE_ACCESS_SCAN_SUFFIXES',
    'ScriptPrivateAccessException',
]

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_PRIVATE_ACCESS_POLICY_ENV = 'DI_EFFECT_SCRIPT_PRIVATE_ACCESS_POLICY_PATH'
SCRIPT_PRIVATE_ACCESS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/script_private_access.toml')
SCRIPT_PRIVATE_ACCESS_POLICY_PATH = SCRIPT_PRIVATE_ACCESS_POLICY_DEFAULT_PATH.as_posix()
SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS: Tuple[str, ...] = ()
SCRIPT_PRIVATE_ACCESS_SCAN_SUFFIXES: Tuple[str, ...] = ()
SCRIPT_PRIVATE_ACCESS_EXCLUDE_PATHS: Tuple[str, ...] = ()
SCRIPT_PRIVATE_ACCESS_EXCEPTION_REVIEW_WINDOW_DAYS = 30
SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS: Tuple['ScriptPrivateAccessException', ...] = ()
SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS: Tuple[str, ...] = ()
SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST = True


@frozen
class ScriptPrivateAccessException:
    """One structured script private-access exception entry.

    Attributes:
        pair (str): Allowed private-access pair in ``path|module`` format.
        owner (str): Owner accountable for retiring the exception.
        reason (str): Human-readable reason for the exception.
        expires_on (date): Review expiry date for the exception.
    """

    pair: str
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


def _parse_pair_token(raw: object, *, label: str) -> str:
    """Parse one allowlist token in ``path|import_target`` format.

    Args:
        raw (object): Raw allowlist token.
        label (str): Error label.

    Returns:
        str: Normalized allowlist entry.

    Raises:
        TypeError: If ``raw`` is not ``str``.
        ValueError: If an entry is malformed or empty.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = _as_string(raw, label=label)
    if '|' not in token:
        raise ValueError(f'{label} entries must use path|module format')
    raw_path, raw_target = token.split('|', 1)
    path_token = normalize_rel_path(raw_path)
    target_token = raw_target.strip()
    if not path_token or not target_token:
        raise ValueError(f'{label} entries require non-empty path and module')
    return '{0}|{1}'.format(path_token, target_token)


def _validate_exception_expiry(
    *,
    pair: str,
    expires_on: date,
    review_window_days: int,
) -> None:
    today = _current_utc_date()
    if expires_on < today:
        raise ValueError(f'allowed_pairs.{pair}.expires_on expired on {expires_on.isoformat()}')
    review_cutoff = today + timedelta(days=review_window_days)
    if expires_on <= review_cutoff:
        days_remaining = (expires_on - today).days
        message = (
            'allowed_pairs.{0}.expires_on enters the {1}-day review window on {2} '
            '({3} day(s) remaining)'.format(
                pair,
                review_window_days,
                expires_on.isoformat(),
                days_remaining,
            )
        )
        raise ValueError(message)


def _parse_allowed_pairs(
    raw: object,
    *,
    review_window_days: int,
) -> Tuple[ScriptPrivateAccessException, ...]:
    """Parse structured allowlist entries.

    Args:
        raw (object): Raw allowlist payload.
        review_window_days (int): Review window used for stale-entry validation.

    Returns:
        Tuple[ScriptPrivateAccessException, ...]: Parsed structured allowlist entries.

    Raises:
        TypeError: If the payload shape is not ``list[table]``.
        ValueError: If an entry is malformed, duplicated, or enters the review window.
    """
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
            cast(Any, ScriptPrivateAccessException)(
                pair=pair,
                owner=_as_string(row.get('owner'), label=f'allowed_pairs.{pair}.owner'),
                reason=_as_string(row.get('reason'), label=f'allowed_pairs.{pair}.reason'),
                expires_on=expires_on,
            )
        )
    return tuple(pairs)


def _flatten_pairs(entries: Tuple[ScriptPrivateAccessException, ...]) -> Tuple[str, ...]:
    return tuple(entry.pair for entry in entries)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS  # noqa: PLW0603
    global SCRIPT_PRIVATE_ACCESS_SCAN_SUFFIXES  # noqa: PLW0603
    global SCRIPT_PRIVATE_ACCESS_EXCLUDE_PATHS  # noqa: PLW0603
    global SCRIPT_PRIVATE_ACCESS_EXCEPTION_REVIEW_WINDOW_DAYS  # noqa: PLW0603
    global SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS  # noqa: PLW0603
    global SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS  # noqa: PLW0603
    global SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST  # noqa: PLW0603

    scan = payload['scan']
    SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS = _as_string_tuple(
        scan['roots'],
        normalize_paths=True,
    )
    SCRIPT_PRIVATE_ACCESS_SCAN_SUFFIXES = _as_string_tuple(scan['suffixes'])
    SCRIPT_PRIVATE_ACCESS_EXCLUDE_PATHS = _as_string_tuple(
        scan['exclude_paths'],
        normalize_paths=True,
    )

    governance = payload.get('governance') or {}
    SCRIPT_PRIVATE_ACCESS_EXCEPTION_REVIEW_WINDOW_DAYS = _as_positive_int(
        governance.get('review_window_days', 30),
        label='governance.review_window_days',
    )

    rules = payload['rules']
    SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS = _parse_allowed_pairs(
        rules['allowed_pairs'],
        review_window_days=SCRIPT_PRIVATE_ACCESS_EXCEPTION_REVIEW_WINDOW_DAYS,
    )
    SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS = _flatten_pairs(
        SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS
    )
    SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST = bool(rules['fail_on_stale_allowlist'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=SCRIPT_PRIVATE_ACCESS_POLICY_ENV,
    default_rel=SCRIPT_PRIVATE_ACCESS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)

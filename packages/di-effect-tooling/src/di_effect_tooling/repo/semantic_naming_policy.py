"""Semantic naming policy helpers.

Responsibility: Load repo-wide semantic naming policy inputs from TOML.
Usage: Import constants from checks that enforce naming semantics.
Boundary: Parse policy only; enforcement belongs to calling checks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from datetime import date
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Mapping
from typing import NamedTuple
from typing import Tuple
from typing import cast

from di_effect_compat.datetime import date_fromisoformat
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SEMANTIC_NAMING_POLICY_DEFAULT_PATH',
    'SEMANTIC_NAMING_POLICY_ENV',
    'SEMANTIC_NAMING_POLICY_PATH',
    'SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS',
    'SEMANTIC_NAMING_SCAN_CODE_ROOTS',
    'SEMANTIC_NAMING_SCAN_CHANGE_ROOTS',
    'SEMANTIC_NAMING_SKIP_PREFIXES',
    'SEMANTIC_NAMING_SKIP_SEGMENTS',
    'SEMANTIC_NAMING_EXCEPTION_REVIEW_WINDOW_DAYS',
    'SEMANTIC_NAMING_FORBIDDEN_TOKENS',
    'SEMANTIC_NAMING_FORBIDDEN_PATTERNS',
    'SEMANTIC_NAMING_SERIES_PREFIX_PATTERN',
    'SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES',
    'SEMANTIC_NAMING_EXCEPTIONS',
    'SemanticNamingException',
    'SemanticNamingPattern',
    'SemanticNamingSeriesPrefix',
]

# ============================================================================
# Types and Constants
# ============================================================================

SEMANTIC_NAMING_POLICY_ENV = 'DI_EFFECT_SEMANTIC_NAMING_POLICY_PATH'
SEMANTIC_NAMING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/semantic_naming.toml')
SEMANTIC_NAMING_POLICY_PATH = SEMANTIC_NAMING_POLICY_DEFAULT_PATH.as_posix()


class SemanticNamingPattern(NamedTuple):
    """One forbidden naming pattern.

    Attributes:
        name (str): Stable pattern name.
        regex (str): Regular expression text for the forbidden pattern.
        reason (str): Human-readable rationale for the pattern.
    """

    name: str
    regex: str
    reason: str


class SemanticNamingSeriesPrefix(NamedTuple):
    """One registered series-prefix family.

    Attributes:
        prefix (str): Registered lowercase prefix token.
        roots (Tuple[str, ...]): Repo-relative roots where the series prefix is meaningful.
        meaning (str): Human-readable meaning of the prefix family.
        status (str): Lifecycle status for the registered family.
    """

    prefix: str
    roots: Tuple[str, ...]
    meaning: str
    status: str


class SemanticNamingException(NamedTuple):
    """One registered historical naming exception.

    Attributes:
        path (str): Repo-relative path covered by the exception.
        owner (str): Owner accountable for retiring the naming debt.
        reason (str): Human-readable reason for the exception.
        expires_on (date): Review expiry date for the exception.
        change_slug (str): Active OpenSpec change slug that owns retiring the debt.
        tokens (Tuple[str, ...]): Allowed semantic tokens for this path.
        patterns (Tuple[str, ...]): Allowed pattern names for this path.
    """

    path: str
    owner: str
    reason: str
    expires_on: date
    change_slug: str
    tokens: Tuple[str, ...]
    patterns: Tuple[str, ...]


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {label} list[str], got {type(item).__name__}')
        token = item.strip()
        if token:
            values.append(token.replace('\\', '/').strip('/'))
    return tuple(values)


def _as_token_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {label} list[str], got {type(item).__name__}')
        token = item.strip().lower()
        if token:
            values.append(token)
    return tuple(values)


def _as_pattern(raw: object, *, label: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = raw.strip()
    if not token:
        raise ValueError(f'{label} must be non-empty')
    re.compile(token)
    return token


def _as_optional_change_slug(raw: object, *, label: str) -> str:
    if raw is None:
        return ''
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = raw.strip()
    if not token:
        return ''
    if '/' in token or '\\' in token:
        raise ValueError(f'{label} must be an OpenSpec change slug, not a path')
    return token


def _as_iso_date(raw: object, *, label: str) -> date:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = raw.strip()
    if not token:
        raise ValueError(f'{label} must be non-empty')
    try:
        return date_fromisoformat(token)
    except ValueError as exc:
        raise ValueError(f'{label} must use YYYY-MM-DD: {token!r}') from exc


def _as_positive_int(raw: object, *, label: str) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise TypeError(f'Expected {label} int, got {type(raw).__name__}')
    if raw <= 0:
        raise ValueError(f'{label} must be positive')
    return raw


def _string_value(item: Mapping[str, object], key: str) -> str:
    value = item.get(key)
    return value.strip() if isinstance(value, str) else ''


def _current_utc_date() -> date:
    return datetime.now(timezone.utc).date()


def _validate_exception_expiry(
    *,
    path: str,
    expires_on: date,
    review_window_days: int,
) -> None:
    today = _current_utc_date()
    if expires_on < today:
        raise ValueError(f'exceptions.{path}.expires_on expired on {expires_on.isoformat()}')
    review_cutoff = today + timedelta(days=review_window_days)
    if expires_on <= review_cutoff:
        days_remaining = (expires_on - today).days
        message = (
            'exceptions.{0}.expires_on enters the {1}-day review window on {2} '
            '({3} day(s) remaining)'.format(
                path,
                review_window_days,
                expires_on.isoformat(),
                days_remaining,
            )
        )
        raise ValueError(message)


def _as_pattern_tuple(raw: object) -> Tuple[SemanticNamingPattern, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected forbidden_patterns list, got {type(raw).__name__}')
    entries = []
    names = set()
    for raw_item in raw:
        if not isinstance(raw_item, dict):
            raise TypeError('Expected forbidden_patterns list[table]')
        item = cast(Mapping[str, object], raw_item)
        name = item.get('name')
        regex = item.get('regex')
        if not isinstance(name, str) or not name.strip():
            raise ValueError('forbidden_patterns.name must be non-empty')
        normalized_name = name.strip()
        if normalized_name in names:
            raise ValueError(f'Duplicate forbidden_patterns.name: {normalized_name}')
        names.add(normalized_name)
        entries.append(
            SemanticNamingPattern(
                name=normalized_name,
                regex=_as_pattern(regex, label=f'forbidden_patterns.{normalized_name}.regex'),
                reason=_string_value(item, 'reason'),
            )
        )
    return tuple(entries)


def _as_series_prefix_tuple(raw: object) -> Tuple[SemanticNamingSeriesPrefix, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected series_prefixes list, got {type(raw).__name__}')
    entries = []
    seen = set()
    for raw_item in raw:
        if not isinstance(raw_item, dict):
            raise TypeError('Expected series_prefixes list[table]')
        item = cast(Mapping[str, object], raw_item)
        prefix = item.get('prefix')
        if not isinstance(prefix, str) or not prefix.strip():
            raise ValueError('series_prefixes.prefix must be non-empty')
        normalized_prefix = prefix.strip().lower()
        if not re.fullmatch(r'[a-z]{2,5}', normalized_prefix):
            raise ValueError(f'Invalid series prefix: {normalized_prefix}')
        if normalized_prefix in seen:
            raise ValueError(f'Duplicate series prefix: {normalized_prefix}')
        seen.add(normalized_prefix)
        entries.append(
            SemanticNamingSeriesPrefix(
                prefix=normalized_prefix,
                roots=_as_string_tuple(item.get('roots', []), label=f'{normalized_prefix}.roots'),
                meaning=_string_value(item, 'meaning'),
                status=_string_value(item, 'status'),
            )
        )
    return tuple(entries)


def _as_exception_tuple(
    raw: object,
    *,
    review_window_days: int,
) -> Tuple[SemanticNamingException, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected exceptions list, got {type(raw).__name__}')
    entries = []
    seen = set()
    for raw_item in raw:
        if not isinstance(raw_item, dict):
            raise TypeError('Expected exceptions list[table]')
        item = cast(Mapping[str, object], raw_item)
        path = item.get('path')
        if not isinstance(path, str) or not path.strip():
            raise ValueError('exceptions.path must be non-empty')
        normalized_path = path.strip().replace('\\', '/').strip('/')
        if normalized_path in seen:
            raise ValueError(f'Duplicate semantic naming exception: {normalized_path}')
        seen.add(normalized_path)
        owner = _string_value(item, 'owner')
        if not owner:
            raise ValueError(f'exceptions.{normalized_path}.owner must be non-empty')
        reason = _string_value(item, 'reason')
        if not reason:
            raise ValueError(f'exceptions.{normalized_path}.reason must be non-empty')
        change_slug = _as_optional_change_slug(
            item.get('change_slug'),
            label=f'exceptions.{normalized_path}.change_slug',
        )
        if not change_slug:
            raise ValueError(f'exceptions.{normalized_path}.change_slug must be non-empty')
        expires_on = _as_iso_date(
            item.get('expires_on'),
            label=f'exceptions.{normalized_path}.expires_on',
        )
        _validate_exception_expiry(
            path=normalized_path,
            expires_on=expires_on,
            review_window_days=review_window_days,
        )
        entries.append(
            SemanticNamingException(
                path=normalized_path,
                owner=owner,
                reason=reason,
                expires_on=expires_on,
                change_slug=change_slug,
                tokens=_as_token_tuple(item.get('tokens', []), label=f'{normalized_path}.tokens'),
                patterns=_as_token_tuple(
                    item.get('patterns', []),
                    label=f'{normalized_path}.patterns',
                ),
            )
        )
    return tuple(entries)


def _apply_payload(payload: dict) -> None:
    global SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS  # noqa: PLW0603
    global SEMANTIC_NAMING_SCAN_CODE_ROOTS  # noqa: PLW0603
    global SEMANTIC_NAMING_SCAN_CHANGE_ROOTS  # noqa: PLW0603
    global SEMANTIC_NAMING_SKIP_PREFIXES  # noqa: PLW0603
    global SEMANTIC_NAMING_SKIP_SEGMENTS  # noqa: PLW0603
    global SEMANTIC_NAMING_EXCEPTION_REVIEW_WINDOW_DAYS  # noqa: PLW0603
    global SEMANTIC_NAMING_FORBIDDEN_TOKENS  # noqa: PLW0603
    global SEMANTIC_NAMING_FORBIDDEN_PATTERNS  # noqa: PLW0603
    global SEMANTIC_NAMING_SERIES_PREFIX_PATTERN  # noqa: PLW0603
    global SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES  # noqa: PLW0603
    global SEMANTIC_NAMING_EXCEPTIONS  # noqa: PLW0603

    scan = payload['scan']
    SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS = _as_string_tuple(
        scan['markdown_roots'],
        label='scan.markdown_roots',
    )
    SEMANTIC_NAMING_SCAN_CODE_ROOTS = _as_string_tuple(
        scan['code_roots'],
        label='scan.code_roots',
    )
    SEMANTIC_NAMING_SCAN_CHANGE_ROOTS = _as_string_tuple(
        scan['change_roots'],
        label='scan.change_roots',
    )
    SEMANTIC_NAMING_SKIP_PREFIXES = _as_string_tuple(
        scan.get('skip_prefixes', []),
        label='scan.skip_prefixes',
    )
    SEMANTIC_NAMING_SKIP_SEGMENTS = _as_string_tuple(
        scan.get('skip_segments', []),
        label='scan.skip_segments',
    )
    exception_review = payload.get('exception_review', {})
    if not isinstance(exception_review, dict):
        raise TypeError('Semantic naming policy exception_review must load as a table payload.')
    SEMANTIC_NAMING_EXCEPTION_REVIEW_WINDOW_DAYS = _as_positive_int(
        exception_review.get('window_days', 30),
        label='exception_review.window_days',
    )

    forbidden = payload['forbidden']
    SEMANTIC_NAMING_FORBIDDEN_TOKENS = _as_token_tuple(
        forbidden.get('tokens', []),
        label='forbidden.tokens',
    )
    SEMANTIC_NAMING_SERIES_PREFIX_PATTERN = _as_pattern(
        forbidden['series_prefix'],
        label='forbidden.series_prefix',
    )
    SEMANTIC_NAMING_FORBIDDEN_PATTERNS = _as_pattern_tuple(payload.get('forbidden_patterns', []))
    SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES = _as_series_prefix_tuple(
        payload.get('series_prefixes', []),
    )
    SEMANTIC_NAMING_EXCEPTIONS = _as_exception_tuple(
        payload.get('exceptions', []),
        review_window_days=SEMANTIC_NAMING_EXCEPTION_REVIEW_WINDOW_DAYS,
    )


# ============================================================================
# Module State
# ============================================================================

SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS = ()  # type: Tuple[str, ...]
SEMANTIC_NAMING_SCAN_CODE_ROOTS = ()  # type: Tuple[str, ...]
SEMANTIC_NAMING_SCAN_CHANGE_ROOTS = ()  # type: Tuple[str, ...]
SEMANTIC_NAMING_SKIP_PREFIXES = ()  # type: Tuple[str, ...]
SEMANTIC_NAMING_SKIP_SEGMENTS = ()  # type: Tuple[str, ...]
SEMANTIC_NAMING_EXCEPTION_REVIEW_WINDOW_DAYS = 30
SEMANTIC_NAMING_FORBIDDEN_TOKENS = ()  # type: Tuple[str, ...]
SEMANTIC_NAMING_FORBIDDEN_PATTERNS = ()  # type: Tuple[SemanticNamingPattern, ...]
SEMANTIC_NAMING_SERIES_PREFIX_PATTERN = ''
SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES = ()  # type: Tuple[SemanticNamingSeriesPrefix, ...]
SEMANTIC_NAMING_EXCEPTIONS = ()  # type: Tuple[SemanticNamingException, ...]

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=SEMANTIC_NAMING_POLICY_ENV,
    default_rel=SEMANTIC_NAMING_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)

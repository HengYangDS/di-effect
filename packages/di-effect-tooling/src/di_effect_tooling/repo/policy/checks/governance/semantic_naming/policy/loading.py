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
from datetime import timedelta
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Dict
from typing import Mapping
from typing import Pattern
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.stdlib.datetime import date_fromisoformat
from di_effect_stdlib.runtime.time import utc_today
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_int
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

_SEMANTIC_NAMING_POLICY_ENV = 'DI_EFFECT_SEMANTIC_NAMING_POLICY_PATH'
_SEMANTIC_NAMING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/semantic_naming.toml')
_SCAN_REQUIRED_PATH_BINDINGS = (
    ('SCAN_MARKDOWN_ROOTS', 'markdown_roots'),
    ('SCAN_CODE_ROOTS', 'code_roots'),
    ('SCAN_CHANGE_ROOTS', 'change_roots'),
)
_SCAN_OPTIONAL_PATH_BINDINGS = (
    ('SKIP_PREFIXES', 'skip_prefixes'),
    ('SKIP_SEGMENTS', 'skip_segments'),
)
_FORBIDDEN_TOKEN_BINDINGS = (('FORBIDDEN_TOKENS', 'tokens'),)

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'SCAN_MARKDOWN_ROOTS',
    'SCAN_CODE_ROOTS',
    'SCAN_CHANGE_ROOTS',
    'SKIP_PREFIXES',
    'SKIP_SEGMENTS',
    'EXCEPTION_REVIEW_WINDOW_DAYS',
    'FORBIDDEN_TOKENS',
    'SERIES_PREFIX_PATTERN',
    'FORBIDDEN_PATTERNS',
    'REGISTERED_SERIES_PREFIXES',
    'EXCEPTIONS',
)

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _SemanticNamingPattern:
    name: str
    regex: str
    reason: str


@frozen
class _SemanticNamingSeriesPrefix:
    prefix: str
    roots: Tuple[str, ...] = field(converter=tuple)
    meaning: str
    status: str


@frozen
class _SemanticNamingException:
    path: str
    owner: str
    reason: str
    expires_on: date
    change_slug: str
    tokens: Tuple[str, ...] = field(converter=tuple)
    patterns: Tuple[str, ...] = field(converter=tuple)


if TYPE_CHECKING:
    SCAN_MARKDOWN_ROOTS: Tuple[str, ...]
    SCAN_CODE_ROOTS: Tuple[str, ...]
    SCAN_CHANGE_ROOTS: Tuple[str, ...]
    SKIP_PREFIXES: Tuple[str, ...]
    SKIP_SEGMENTS: Tuple[str, ...]
    EXCEPTION_REVIEW_WINDOW_DAYS: int
    FORBIDDEN_TOKENS: Tuple[str, ...]
    SERIES_PREFIX_PATTERN: Pattern[str]
    FORBIDDEN_PATTERNS: Tuple[_SemanticNamingPattern, ...]
    REGISTERED_SERIES_PREFIXES: Tuple[_SemanticNamingSeriesPrefix, ...]
    EXCEPTIONS: Tuple[_SemanticNamingException, ...]


def _require_table_items(raw: object, *, label: str) -> Tuple[Mapping[str, object], ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    items = []
    for raw_item in raw:
        if not isinstance(raw_item, dict):
            raise TypeError(f'Expected {label} list[table]')
        items.append(cast(Mapping[str, object], raw_item))
    return tuple(items)


def _require_path_tuple(raw: object, *, field: str) -> Tuple[str, ...]:
    return require_string_tuple(raw, field=field, normalize_paths=True)


def _with_defaults(table: Dict[str, object], **defaults: object) -> Dict[str, object]:
    resolved = defaults.copy()
    resolved.update(table)
    return resolved


def _as_pattern(raw: object, *, label: str) -> str:
    token = require_string(raw, field=label)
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
    token = require_string(raw, field=label)
    try:
        return date_fromisoformat(token)
    except ValueError as exc:
        raise ValueError(f'{label} must use YYYY-MM-DD: {token!r}') from exc


def _string_value(item: Mapping[str, object], key: str) -> str:
    value = item.get(key)
    return value.strip() if isinstance(value, str) else ''


def _validate_exception_expiry(
    *,
    path: str,
    expires_on: date,
    review_window_days: int,
) -> None:
    today = utc_today()
    if expires_on < today:
        raise ValueError(f'exceptions.{path}.expires_on expired on {expires_on.isoformat()}')
    review_cutoff = today + timedelta(days=review_window_days)
    if expires_on <= review_cutoff:
        days_remaining = (expires_on - today).days
        message = (
            f'exceptions.{path}.expires_on enters the {review_window_days}-day review window on {expires_on.isoformat()} '
            f'({days_remaining} day(s) remaining)'
        )
        raise ValueError(message)


def _as_pattern_tuple(raw: object) -> Tuple[_SemanticNamingPattern, ...]:
    entries = []
    names = set()
    for item in _require_table_items(raw, label='forbidden_patterns'):
        name = item.get('name')
        regex = item.get('regex')
        if not isinstance(name, str) or not name.strip():
            raise ValueError('forbidden_patterns.name must be non-empty')
        normalized_name = name.strip()
        if normalized_name in names:
            raise ValueError(f'Duplicate forbidden_patterns.name: {normalized_name}')
        names.add(normalized_name)
        entries.append(
            _SemanticNamingPattern(
                name=normalized_name,
                regex=_as_pattern(regex, label=f'forbidden_patterns.{normalized_name}.regex'),
                reason=_string_value(item, 'reason'),
            )
        )
    return tuple(entries)


def _as_series_prefix_tuple(raw: object) -> Tuple[_SemanticNamingSeriesPrefix, ...]:
    entries = []
    seen = set()
    for item in _require_table_items(raw, label='series_prefixes'):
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
            _SemanticNamingSeriesPrefix(
                prefix=normalized_prefix,
                roots=_require_path_tuple(
                    item.get('roots', []),
                    field=f'{normalized_prefix}.roots',
                ),
                meaning=_string_value(item, 'meaning'),
                status=_string_value(item, 'status'),
            )
        )
    return tuple(entries)


def _as_exception_tuple(
    raw: object,
    *,
    review_window_days: int,
) -> Tuple[_SemanticNamingException, ...]:
    entries = []
    seen = set()
    for item in _require_table_items(raw, label='exceptions'):
        normalized_path = require_string(
            item.get('path'),
            field='exceptions.path',
            normalize_path=True,
        )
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
            _SemanticNamingException(
                path=normalized_path,
                owner=owner,
                reason=reason,
                expires_on=expires_on,
                change_slug=change_slug,
                tokens=require_string_tuple(
                    item.get('tokens', []),
                    field=f'{normalized_path}.tokens',
                    lower=True,
                ),
                patterns=require_string_tuple(
                    item.get('patterns', []),
                    field=f'{normalized_path}.patterns',
                    lower=True,
                ),
            )
        )
    return tuple(entries)


def _apply_payload(namespace: Dict[str, object], payload: dict) -> None:
    module_globals = namespace

    scan = cast(Dict[str, object], payload['scan'])
    bind_path_tuple_fields(
        module_globals,
        scan,
        section='scan',
        bindings=_SCAN_REQUIRED_PATH_BINDINGS,
    )
    bind_path_tuple_fields(
        module_globals,
        _with_defaults(scan, skip_prefixes=[], skip_segments=[]),
        section='scan',
        bindings=_SCAN_OPTIONAL_PATH_BINDINGS,
    )

    exception_review = payload.get('exception_review', {})
    if not isinstance(exception_review, dict):
        raise TypeError('Semantic naming policy exception_review must load as a table payload.')
    review_window_days = require_int(
        exception_review.get('window_days', 30),
        field='exception_review.window_days',
        minimum=1,
    )
    module_globals['EXCEPTION_REVIEW_WINDOW_DAYS'] = review_window_days

    forbidden = cast(Dict[str, object], payload['forbidden'])
    bind_string_tuple_fields(
        module_globals,
        _with_defaults(forbidden, tokens=[]),
        section='forbidden',
        bindings=_FORBIDDEN_TOKEN_BINDINGS,
        lower=True,
    )
    module_globals['SERIES_PREFIX_PATTERN'] = _as_pattern(
        forbidden['series_prefix'],
        label='forbidden.series_prefix',
    )
    module_globals['FORBIDDEN_PATTERNS'] = _as_pattern_tuple(payload.get('forbidden_patterns', []))
    module_globals['REGISTERED_SERIES_PREFIXES'] = _as_series_prefix_tuple(
        payload.get('series_prefixes', []),
    )
    module_globals['EXCEPTIONS'] = _as_exception_tuple(
        payload.get('exceptions', []),
        review_window_days=review_window_days,
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=_SEMANTIC_NAMING_POLICY_ENV,
    default_rel=_SEMANTIC_NAMING_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)

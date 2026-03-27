"""Semantic naming policy helpers.

Responsibility: Load repo-wide semantic naming policy inputs from TOML.
Usage: Import constants from checks that enforce naming semantics.
Boundary: Parse policy only; enforcement belongs to calling checks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Mapping
from typing import NamedTuple
from typing import Tuple
from typing import cast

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
        reason (str): Human-readable reason for the exception.
        tokens (Tuple[str, ...]): Allowed semantic tokens for this path.
        patterns (Tuple[str, ...]): Allowed pattern names for this path.
    """

    path: str
    reason: str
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


def _string_value(item: Mapping[str, object], key: str) -> str:
    value = item.get(key)
    return value.strip() if isinstance(value, str) else ''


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


def _as_exception_tuple(raw: object) -> Tuple[SemanticNamingException, ...]:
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
        entries.append(
            SemanticNamingException(
                path=normalized_path,
                reason=_string_value(item, 'reason'),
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
    SEMANTIC_NAMING_EXCEPTIONS = _as_exception_tuple(payload.get('exceptions', []))


# ============================================================================
# Module State
# ============================================================================

SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS: Tuple[str, ...] = ()
SEMANTIC_NAMING_SCAN_CODE_ROOTS: Tuple[str, ...] = ()
SEMANTIC_NAMING_SCAN_CHANGE_ROOTS: Tuple[str, ...] = ()
SEMANTIC_NAMING_SKIP_PREFIXES: Tuple[str, ...] = ()
SEMANTIC_NAMING_SKIP_SEGMENTS: Tuple[str, ...] = ()
SEMANTIC_NAMING_FORBIDDEN_TOKENS: Tuple[str, ...] = ()
SEMANTIC_NAMING_FORBIDDEN_PATTERNS: Tuple[SemanticNamingPattern, ...] = ()
SEMANTIC_NAMING_SERIES_PREFIX_PATTERN = ''
SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES: Tuple[SemanticNamingSeriesPrefix, ...] = ()
SEMANTIC_NAMING_EXCEPTIONS: Tuple[SemanticNamingException, ...] = ()

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=SEMANTIC_NAMING_POLICY_ENV,
    default_rel=SEMANTIC_NAMING_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)

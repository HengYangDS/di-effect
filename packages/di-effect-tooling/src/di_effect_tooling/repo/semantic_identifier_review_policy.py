"""Semantic identifier review policy helpers.

Responsibility: Load repo-wide semantic review inventory for Python module and symbol names.
Usage: Import constants from checks that enforce reviewed identifier semantics.
Boundary: Parse policy only; enforcement belongs to calling checks.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path
from typing import Mapping
from typing import NamedTuple
from typing import Tuple
from typing import cast

from di_effect_compat.datetime import date_fromisoformat
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SEMANTIC_IDENTIFIER_REVIEW_ALLOWED_DECISIONS',
    'SEMANTIC_IDENTIFIER_REVIEW_COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS',
    'SEMANTIC_IDENTIFIER_REVIEW_MODULE_ENTRIES',
    'SEMANTIC_IDENTIFIER_REVIEW_MODULE_SCAN_PYTHON_ROOTS',
    'SEMANTIC_IDENTIFIER_REVIEW_MODULE_TOKENS',
    'SEMANTIC_IDENTIFIER_REVIEW_POLICY_DEFAULT_PATH',
    'SEMANTIC_IDENTIFIER_REVIEW_POLICY_ENV',
    'SEMANTIC_IDENTIFIER_REVIEW_POLICY_PATH',
    'SEMANTIC_IDENTIFIER_REVIEW_SCAN_PYTHON_ROOTS',
    'SEMANTIC_IDENTIFIER_REVIEW_SKIP_PREFIXES',
    'SEMANTIC_IDENTIFIER_REVIEW_SKIP_SEGMENTS',
    'SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_ENTRIES',
    'SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_EXACT_KEYS',
    'SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_EXACT_SCAN_PYTHON_ROOTS',
    'SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_SCAN_PYTHON_ROOTS',
    'SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_SUFFIXES',
    'SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_SCAN_PYTHON_ROOTS',
    'SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_ENTRIES',
    'SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_TOKENS',
    'SemanticIdentifierReviewPolicy',
    'SemanticIdentifierModuleReview',
    'SemanticIdentifierStructuredKeyReview',
    'SemanticIdentifierSymbolReview',
    'load_semantic_identifier_review_policy',
]

# ============================================================================
# Types and Constants
# ============================================================================

SEMANTIC_IDENTIFIER_REVIEW_POLICY_ENV = 'DI_EFFECT_SEMANTIC_IDENTIFIER_REVIEW_POLICY_PATH'
SEMANTIC_IDENTIFIER_REVIEW_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/semantic_identifier_review.toml'
)
SEMANTIC_IDENTIFIER_REVIEW_POLICY_PATH = SEMANTIC_IDENTIFIER_REVIEW_POLICY_DEFAULT_PATH.as_posix()
SEMANTIC_IDENTIFIER_REVIEW_ALLOWED_DECISIONS = (
    'retain',
    'rename_planned',
    'compatibility_surface',
)
_DYNAMIC_POLICY_EXPORTS = {
    'SEMANTIC_IDENTIFIER_REVIEW_COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS': (
        'compatibility_surface_max_sunset_days'
    ),
    'SEMANTIC_IDENTIFIER_REVIEW_SCAN_PYTHON_ROOTS': 'scan_python_roots',
    'SEMANTIC_IDENTIFIER_REVIEW_MODULE_SCAN_PYTHON_ROOTS': 'module_scan_python_roots',
    'SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_EXACT_SCAN_PYTHON_ROOTS': (
        'structured_key_exact_scan_python_roots'
    ),
    'SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_SCAN_PYTHON_ROOTS': (
        'structured_key_scan_python_roots'
    ),
    'SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_SCAN_PYTHON_ROOTS': 'symbol_scan_python_roots',
    'SEMANTIC_IDENTIFIER_REVIEW_SKIP_PREFIXES': 'skip_prefixes',
    'SEMANTIC_IDENTIFIER_REVIEW_SKIP_SEGMENTS': 'skip_segments',
    'SEMANTIC_IDENTIFIER_REVIEW_MODULE_TOKENS': 'module_tokens',
    'SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_EXACT_KEYS': 'structured_key_exact_keys',
    'SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_SUFFIXES': 'structured_key_suffixes',
    'SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_TOKENS': 'symbol_tokens',
    'SEMANTIC_IDENTIFIER_REVIEW_MODULE_ENTRIES': 'module_entries',
    'SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_ENTRIES': 'structured_key_entries',
    'SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_ENTRIES': 'symbol_entries',
}


class SemanticIdentifierModuleReview(NamedTuple):
    """One reviewed Python module naming bucket.

    Attributes:
        path (str): Repo-relative module path under review.
        decision (str): Review decision recorded for the module path.
        reason (str): Reason the current name is retained or tolerated.
        candidate (str): Planned replacement path when a rename is pending.
        canonical_import (str): Canonical import path for compatibility surfaces.
        owner (str): Owning team or maintainer for compatibility surfaces.
        sunset (str): ISO date for retiring the compatibility surface.
        notice_path (str): Repo-relative notice document for the compatibility surface.
        change_slug (str): Active OpenSpec change slug that owns shim retirement.
        allowed_legacy_import_paths (Tuple[str, ...]): Repo-relative paths allowed to keep legacy imports temporarily.
    """

    path: str
    decision: str
    reason: str
    candidate: str
    canonical_import: str = ''
    owner: str = ''
    sunset: str = ''
    notice_path: str = ''
    change_slug: str = ''
    allowed_legacy_import_paths: Tuple[str, ...] = ()


class SemanticIdentifierSymbolReview(NamedTuple):
    """One reviewed public Python symbol naming bucket.

    Attributes:
        path (str): Repo-relative module path containing the symbol.
        symbol (str): Public symbol name under review.
        decision (str): Review decision recorded for the symbol.
        reason (str): Reason the current symbol name is retained or tolerated.
    """

    path: str
    symbol: str
    decision: str
    reason: str


class SemanticIdentifierStructuredKeyReview(NamedTuple):
    """One reviewed structured key suffix candidate.

    Attributes:
        path (str): Repo-relative module path containing the key literal.
        key (str): Structured key literal under review.
        decision (str): Review decision recorded for the key.
        reason (str): Reason the current key is retained or tolerated.
        candidate (str): Planned replacement key when a rename is pending.
    """

    path: str
    key: str
    decision: str
    reason: str
    candidate: str = ''


class SemanticIdentifierReviewPolicy(NamedTuple):
    """One loaded semantic identifier review policy.

    Attributes:
        compatibility_surface_max_sunset_days (int): Max allowed sunset window in days.
        scan_python_roots (Tuple[str, ...]): Shared fallback repo roots scanned for identifier review.
        module_scan_python_roots (Tuple[str, ...]): Repo roots scanned for module naming review.
        structured_key_exact_scan_python_roots (Tuple[str, ...]): Repo roots scanned for exact structured-key review.
        structured_key_scan_python_roots (Tuple[str, ...]): Repo roots scanned for structured-key suffix review.
        symbol_scan_python_roots (Tuple[str, ...]): Repo roots scanned for public symbol naming review.
        skip_prefixes (Tuple[str, ...]): Repo-relative path prefixes excluded from review.
        skip_segments (Tuple[str, ...]): Path segments excluded from review.
        module_tokens (Tuple[str, ...]): Reviewed module naming bucket tokens.
        structured_key_exact_keys (Tuple[str, ...]): Reviewed exact structured-key buckets.
        structured_key_suffixes (Tuple[str, ...]): Reviewed structured-key suffix buckets.
        symbol_tokens (Tuple[str, ...]): Reviewed public symbol naming bucket tokens.
        module_entries (Tuple[SemanticIdentifierModuleReview, ...]): Reviewed module entries.
        structured_key_entries (Tuple[SemanticIdentifierStructuredKeyReview, ...]): Reviewed structured-key entries.
        symbol_entries (Tuple[SemanticIdentifierSymbolReview, ...]): Reviewed symbol entries.
    """

    compatibility_surface_max_sunset_days: int = 180
    scan_python_roots: Tuple[str, ...] = ()
    module_scan_python_roots: Tuple[str, ...] = ()
    structured_key_exact_scan_python_roots: Tuple[str, ...] = ()
    structured_key_scan_python_roots: Tuple[str, ...] = ()
    symbol_scan_python_roots: Tuple[str, ...] = ()
    skip_prefixes: Tuple[str, ...] = ()
    skip_segments: Tuple[str, ...] = ()
    module_tokens: Tuple[str, ...] = ()
    structured_key_exact_keys: Tuple[str, ...] = ()
    structured_key_suffixes: Tuple[str, ...] = ()
    symbol_tokens: Tuple[str, ...] = ()
    module_entries: Tuple[SemanticIdentifierModuleReview, ...] = ()
    structured_key_entries: Tuple[SemanticIdentifierStructuredKeyReview, ...] = ()
    symbol_entries: Tuple[SemanticIdentifierSymbolReview, ...] = ()


# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=1)
def load_semantic_identifier_review_policy() -> SemanticIdentifierReviewPolicy:
    """Return the cached semantic identifier review policy.

    Returns:
        SemanticIdentifierReviewPolicy: Parsed semantic identifier review policy.

    Raises:
        TypeError: If the loaded policy payload is not a TOML object.
    """
    payload = load_toml_policy_strict(
        env_key=SEMANTIC_IDENTIFIER_REVIEW_POLICY_ENV,
        default_rel=SEMANTIC_IDENTIFIER_REVIEW_POLICY_DEFAULT_PATH,
    )
    if not isinstance(payload, dict):
        raise TypeError('Semantic identifier review policy must load as a dict payload.')
    return _apply_payload(payload)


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


def _as_rel_path(raw: object, *, label: str) -> str:
    token = normalize_rel_path(_as_string(raw, label=label)).strip('/')
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _as_string_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        values.append(_as_string(item, label=label))
    return tuple(values)


def _as_token_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = []
    seen = set()
    for item in raw:
        token = _as_string(item, label=label).lower()
        if token in seen:
            raise ValueError(f'Duplicate {label} token: {token}')
        seen.add(token)
        values.append(token)
    return tuple(values)


def _as_suffix_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    values = _as_token_tuple(raw, label=label)
    for suffix in values:
        if not suffix.startswith('_'):
            raise ValueError(f'{label} suffix must start with _: {suffix}')
    return values


def _as_optional_string(raw: object, *, label: str) -> str:
    if raw is None:
        return ''
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    return raw.strip()


def _as_optional_rel_path(raw: object, *, label: str) -> str:
    token = _as_optional_string(raw, label=label)
    if not token:
        return ''
    return normalize_rel_path(token).strip('/')


def _as_optional_change_slug(raw: object, *, label: str) -> str:
    token = _as_optional_string(raw, label=label)
    if not token:
        return ''
    if '/' in token or '\\' in token:
        raise ValueError(f'{label} must be an OpenSpec change slug, not a path')
    return token


def _as_optional_rel_path_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = []
    seen = set()
    for item in raw:
        token = _as_rel_path(item, label=label)
        if token in seen:
            raise ValueError(f'Duplicate {label} path: {token}')
        seen.add(token)
        values.append(token)
    return tuple(values)


def _as_decision(raw: object, *, label: str) -> str:
    token = _as_string(raw, label=label)
    if token not in SEMANTIC_IDENTIFIER_REVIEW_ALLOWED_DECISIONS:
        raise ValueError(f'Unsupported {label}: {token}')
    return token


def _as_iso_date(raw: object, *, label: str) -> str:
    token = _as_string(raw, label=label)
    date_fromisoformat(token)
    return token


def _as_optional_iso_date(raw: object, *, label: str) -> str:
    token = _as_optional_string(raw, label=label)
    if not token:
        return ''
    date_fromisoformat(token)
    return token


def _validate_module_review_entry(
    *,
    path: str,
    item: Mapping[str, object],
    decision: str,
    candidate: str,
    canonical_import: str,
    owner: str,
    sunset: str,
    notice_path: str,
    change_slug: str,
) -> None:
    if decision in {'rename_planned', 'compatibility_surface'} and not candidate:
        raise ValueError(f'{path}.candidate must be set for decision={decision}')
    if decision != 'compatibility_surface':
        return
    if not canonical_import:
        raise ValueError(f'{path}.canonical_import must be set for compatibility_surface')
    if not owner:
        raise ValueError(f'{path}.owner must be set for compatibility_surface')
    if not sunset:
        raise ValueError(f'{path}.sunset must be set for compatibility_surface')
    if not notice_path:
        raise ValueError(f'{path}.notice_path must be set for compatibility_surface')
    if not change_slug:
        raise ValueError(f'{path}.change_slug must be set for compatibility_surface')
    if 'allowed_legacy_import_paths' not in item:
        raise ValueError(
            f'{path}.allowed_legacy_import_paths must be set for compatibility_surface'
        )


def _module_review_from_item(
    raw_item: object,
    *,
    seen: set,
) -> SemanticIdentifierModuleReview:
    if not isinstance(raw_item, dict):
        raise TypeError('Expected module_entries list[table]')
    item = cast(Mapping[str, object], raw_item)
    path = _as_rel_path(item.get('path'), label='module_entries.path')
    if path in seen:
        raise ValueError(f'Duplicate module review path: {path}')
    seen.add(path)
    decision = _as_decision(item.get('decision'), label=f'{path}.decision')
    candidate = _as_optional_string(item.get('candidate'), label=f'{path}.candidate')
    canonical_import = _as_optional_string(
        item.get('canonical_import'),
        label=f'{path}.canonical_import',
    )
    owner = _as_optional_string(item.get('owner'), label=f'{path}.owner')
    sunset = _as_optional_iso_date(item.get('sunset'), label=f'{path}.sunset')
    notice_path = _as_optional_rel_path(item.get('notice_path'), label=f'{path}.notice_path')
    change_slug = _as_optional_change_slug(item.get('change_slug'), label=f'{path}.change_slug')
    allowed_legacy_import_paths = _as_optional_rel_path_tuple(
        item.get('allowed_legacy_import_paths'),
        label=f'{path}.allowed_legacy_import_paths',
    )
    _validate_module_review_entry(
        path=path,
        item=item,
        decision=decision,
        candidate=candidate,
        canonical_import=canonical_import,
        owner=owner,
        sunset=sunset,
        notice_path=notice_path,
        change_slug=change_slug,
    )
    return SemanticIdentifierModuleReview(
        path=path,
        decision=decision,
        reason=_as_string(item.get('reason'), label=f'{path}.reason'),
        candidate=normalize_rel_path(candidate).strip('/') if candidate else '',
        canonical_import=canonical_import,
        owner=owner,
        sunset=sunset,
        notice_path=notice_path,
        change_slug=change_slug,
        allowed_legacy_import_paths=allowed_legacy_import_paths,
    )


def _as_module_entry_tuple(raw: object) -> Tuple[SemanticIdentifierModuleReview, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected module_entries list, got {type(raw).__name__}')
    entries = []
    seen = set()
    for raw_item in raw:
        entries.append(_module_review_from_item(raw_item, seen=seen))
    return tuple(entries)


def _as_symbol_entry_tuple(raw: object) -> Tuple[SemanticIdentifierSymbolReview, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected symbol_entries list, got {type(raw).__name__}')
    entries = []
    seen = set()
    for raw_item in raw:
        if not isinstance(raw_item, dict):
            raise TypeError('Expected symbol_entries list[table]')
        item = cast(Mapping[str, object], raw_item)
        path = _as_rel_path(item.get('path'), label='symbol_entries.path')
        symbol = _as_string(item.get('symbol'), label=f'{path}.symbol')
        key = (path, symbol)
        if key in seen:
            raise ValueError(f'Duplicate symbol review entry: {path}:{symbol}')
        seen.add(key)
        entries.append(
            SemanticIdentifierSymbolReview(
                path=path,
                symbol=symbol,
                decision=_as_decision(item.get('decision'), label=f'{path}:{symbol}.decision'),
                reason=_as_string(item.get('reason'), label=f'{path}:{symbol}.reason'),
            )
        )
    return tuple(entries)


def _as_structured_key_entry_tuple(
    raw: object,
) -> Tuple[SemanticIdentifierStructuredKeyReview, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected structured_key_entries list, got {type(raw).__name__}')
    entries = []
    seen = set()
    for raw_item in raw:
        if not isinstance(raw_item, dict):
            raise TypeError('Expected structured_key_entries list[table]')
        item = cast(Mapping[str, object], raw_item)
        path = _as_rel_path(item.get('path'), label='structured_key_entries.path')
        key = _as_string(item.get('key'), label=f'{path}.key')
        pair = (path, key)
        if pair in seen:
            raise ValueError(f'Duplicate structured key review entry: {path}:{key}')
        seen.add(pair)
        decision = _as_decision(item.get('decision'), label=f'{path}:{key}.decision')
        if decision == 'compatibility_surface':
            raise ValueError(
                f'{path}:{key}.decision does not support compatibility_surface for structured keys'
            )
        candidate = _as_optional_string(item.get('candidate'), label=f'{path}:{key}.candidate')
        if decision == 'rename_planned' and not candidate:
            raise ValueError(f'{path}:{key}.candidate must be set for decision=rename_planned')
        entries.append(
            SemanticIdentifierStructuredKeyReview(
                path=path,
                key=key,
                decision=decision,
                reason=_as_string(item.get('reason'), label=f'{path}:{key}.reason'),
                candidate=candidate,
            )
        )
    return tuple(entries)


def _apply_payload(payload: dict) -> SemanticIdentifierReviewPolicy:
    compatibility_surface = payload.get('compatibility_surface', {}) or {}
    max_sunset_days = compatibility_surface.get('max_sunset_days', 180)
    if not isinstance(max_sunset_days, int):
        raise TypeError(
            'Expected compatibility_surface.max_sunset_days int, '
            f'got {type(max_sunset_days).__name__}'
        )
    if max_sunset_days <= 0:
        raise ValueError('compatibility_surface.max_sunset_days must be positive')

    scan = payload['scan']
    scan_python_roots = _as_string_tuple(
        scan['python_roots'],
        label='scan.python_roots',
    )
    raw_module_scan_python_roots = scan.get('module_python_roots')
    if raw_module_scan_python_roots is None:
        module_scan_python_roots = scan_python_roots
    else:
        module_scan_python_roots = _as_string_tuple(
            raw_module_scan_python_roots,
            label='scan.module_python_roots',
        )
    raw_structured_key_scan_python_roots = scan.get('structured_key_python_roots')
    if raw_structured_key_scan_python_roots is None:
        structured_key_scan_python_roots = scan_python_roots
    else:
        structured_key_scan_python_roots = _as_string_tuple(
            raw_structured_key_scan_python_roots,
            label='scan.structured_key_python_roots',
        )
    raw_structured_key_exact_scan_python_roots = scan.get('structured_key_exact_python_roots')
    structured_key_exact_scan_python_roots: Tuple[str, ...]
    if raw_structured_key_exact_scan_python_roots is None:
        structured_key_exact_scan_python_roots = ()
    else:
        structured_key_exact_scan_python_roots = _as_string_tuple(
            raw_structured_key_exact_scan_python_roots,
            label='scan.structured_key_exact_python_roots',
        )
    raw_symbol_scan_python_roots = scan.get('symbol_python_roots')
    if raw_symbol_scan_python_roots is None:
        symbol_scan_python_roots = scan_python_roots
    else:
        symbol_scan_python_roots = _as_string_tuple(
            raw_symbol_scan_python_roots,
            label='scan.symbol_python_roots',
        )
    skip_prefixes = _as_string_tuple(
        scan.get('skip_prefixes', []),
        label='scan.skip_prefixes',
    )
    skip_segments = _as_string_tuple(
        scan.get('skip_segments', []),
        label='scan.skip_segments',
    )
    module_tokens = _as_token_tuple(
        payload['module_review']['tokens'],
        label='module_review.tokens',
    )
    structured_key_suffixes = _as_suffix_tuple(
        payload.get('structured_key_review', {}).get('suffixes', []),
        label='structured_key_review.suffixes',
    )
    structured_key_exact_keys = _as_token_tuple(
        payload.get('structured_key_review', {}).get('exact_keys', []),
        label='structured_key_review.exact_keys',
    )
    symbol_tokens = _as_token_tuple(
        payload['symbol_review']['tokens'],
        label='symbol_review.tokens',
    )
    module_entries = _as_module_entry_tuple(payload.get('module_entries', []))
    structured_key_entries = _as_structured_key_entry_tuple(
        payload.get('structured_key_entries', [])
    )
    symbol_entries = _as_symbol_entry_tuple(payload.get('symbol_entries', []))
    return SemanticIdentifierReviewPolicy(
        compatibility_surface_max_sunset_days=max_sunset_days,
        scan_python_roots=scan_python_roots,
        module_scan_python_roots=module_scan_python_roots,
        structured_key_exact_scan_python_roots=structured_key_exact_scan_python_roots,
        structured_key_scan_python_roots=structured_key_scan_python_roots,
        symbol_scan_python_roots=symbol_scan_python_roots,
        skip_prefixes=skip_prefixes,
        skip_segments=skip_segments,
        module_tokens=module_tokens,
        structured_key_exact_keys=structured_key_exact_keys,
        structured_key_suffixes=structured_key_suffixes,
        symbol_tokens=symbol_tokens,
        module_entries=module_entries,
        structured_key_entries=structured_key_entries,
        symbol_entries=symbol_entries,
    )


def __getattr__(name: str) -> object:
    """Resolve dynamic policy exports lazily.

    Args:
        name (str): Module attribute name to resolve.

    Returns:
        object: The requested lazily-loaded policy export value.

    Raises:
        AttributeError: If the requested attribute is not a supported dynamic export.
    """
    field = _DYNAMIC_POLICY_EXPORTS.get(name)
    if field is None:
        raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
    return getattr(load_semantic_identifier_review_policy(), field)


# ============================================================================
# Module State
# ============================================================================

_POLICY = load_semantic_identifier_review_policy()
SEMANTIC_IDENTIFIER_REVIEW_COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS = (
    _POLICY.compatibility_surface_max_sunset_days
)
SEMANTIC_IDENTIFIER_REVIEW_SCAN_PYTHON_ROOTS = _POLICY.scan_python_roots
SEMANTIC_IDENTIFIER_REVIEW_MODULE_SCAN_PYTHON_ROOTS = _POLICY.module_scan_python_roots
SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_EXACT_SCAN_PYTHON_ROOTS = (
    _POLICY.structured_key_exact_scan_python_roots
)
SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_SCAN_PYTHON_ROOTS = (
    _POLICY.structured_key_scan_python_roots
)
SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_SCAN_PYTHON_ROOTS = _POLICY.symbol_scan_python_roots
SEMANTIC_IDENTIFIER_REVIEW_SKIP_PREFIXES = _POLICY.skip_prefixes
SEMANTIC_IDENTIFIER_REVIEW_SKIP_SEGMENTS = _POLICY.skip_segments
SEMANTIC_IDENTIFIER_REVIEW_MODULE_TOKENS = _POLICY.module_tokens
SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_EXACT_KEYS = _POLICY.structured_key_exact_keys
SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_SUFFIXES = _POLICY.structured_key_suffixes
SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_TOKENS = _POLICY.symbol_tokens
SEMANTIC_IDENTIFIER_REVIEW_MODULE_ENTRIES = _POLICY.module_entries
SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_ENTRIES = _POLICY.structured_key_entries
SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_ENTRIES = _POLICY.symbol_entries

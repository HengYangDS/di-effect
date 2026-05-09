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
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.module import (
    SemanticIdentifierModuleReview,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.policy import (
    SemanticIdentifierReviewPolicy,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.structured_key import (
    SemanticIdentifierStructuredKeyReview,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.symbol import (
    SemanticIdentifierSymbolReview,
)
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_scalar import require_int
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

_SEMANTIC_IDENTIFIER_REVIEW_POLICY_ENV = 'DI_EFFECT_SEMANTIC_IDENTIFIER_REVIEW_POLICY_PATH'
_SEMANTIC_IDENTIFIER_REVIEW_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/semantic_identifier_review.toml'
)
POLICY_PATH = _SEMANTIC_IDENTIFIER_REVIEW_POLICY_DEFAULT_PATH.as_posix()
_SEMANTIC_IDENTIFIER_REVIEW_ALLOWED_DECISIONS = (
    'retain',
    'rename_planned',
)
_RETIRED_COMPATIBILITY_MODULE_FIELDS = (
    'allowed_deprecated_import_paths',
    'canonical_import',
    'change_slug',
    'notice_path',
    'owner',
    'sunset',
)

# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=1)
def load_semantic_identifier_review_policy() -> SemanticIdentifierReviewPolicy:
    """Return the cached semantic identifier review policy."""
    payload = load_toml_policy_strict(
        env_key=_SEMANTIC_IDENTIFIER_REVIEW_POLICY_ENV,
        default_rel=_SEMANTIC_IDENTIFIER_REVIEW_POLICY_DEFAULT_PATH,
    )
    if not isinstance(payload, dict):
        raise TypeError('Semantic identifier review policy must load as a dict payload.')
    return _apply_payload(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _as_rel_path(raw: object, *, label: str) -> str:
    return require_string(raw, field=label, normalize_path=True)


def _unique_string_tuple(
    values: Tuple[str, ...],
    *,
    label: str,
    item_label: str,
) -> Tuple[str, ...]:
    seen = set()
    for token in values:
        if token in seen:
            raise ValueError(f'Duplicate {label} {item_label}: {token}')
        seen.add(token)
    return values


def _as_token_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    return _unique_string_tuple(
        require_string_tuple(raw, field=label, lower=True),
        label=label,
        item_label='token',
    )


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


def _as_decision(raw: object, *, label: str) -> str:
    token = require_string(raw, field=label)
    if token not in _SEMANTIC_IDENTIFIER_REVIEW_ALLOWED_DECISIONS:
        raise ValueError(f'Unsupported {label}: {token}')
    return token


def _as_optional_positive_int(raw: object, *, label: str) -> int:
    if raw is None:
        return 0
    return require_int(raw, field=label, minimum=1)


def _require_table_items(raw: object, *, label: str) -> Tuple[Mapping[str, object], ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    items = []
    for raw_item in raw:
        if not isinstance(raw_item, dict):
            raise TypeError(f'Expected {label} list[table]')
        items.append(cast(Mapping[str, object], raw_item))
    return tuple(items)


def _resolve_scan_roots(
    scan: Mapping[str, object],
    *,
    key: str,
    fallback: Tuple[str, ...],
) -> Tuple[str, ...]:
    raw = scan.get(key)
    if raw is None:
        return fallback
    return require_string_tuple(raw, field=f'scan.{key}')


def _validate_module_review_entry(
    *,
    path: str,
    item: Mapping[str, object],
    decision: str,
    candidate: str,
) -> None:
    if decision == 'rename_planned' and not candidate:
        raise ValueError(f'{path}.candidate must be set for decision={decision}')
    retired_fields = tuple(field for field in _RETIRED_COMPATIBILITY_MODULE_FIELDS if field in item)
    if retired_fields:
        raise ValueError(
            f'{path}: retired compatibility metadata is not allowed: {", ".join(retired_fields)}'
        )


def _module_review_from_item(
    item: Mapping[str, object],
    *,
    seen: set,
) -> SemanticIdentifierModuleReview:
    path = _as_rel_path(item.get('path'), label='module_entries.path')
    if path in seen:
        raise ValueError(f'Duplicate module review path: {path}')
    seen.add(path)
    decision = _as_decision(item.get('decision'), label=f'{path}.decision')
    candidate = _as_optional_string(item.get('candidate'), label=f'{path}.candidate')
    _validate_module_review_entry(
        path=path,
        item=item,
        decision=decision,
        candidate=candidate,
    )
    return SemanticIdentifierModuleReview(
        path=path,
        decision=decision,
        reason=require_string(item.get('reason'), field=f'{path}.reason'),
        candidate=normalize_rel_path(candidate).strip('/') if candidate else '',
    )


def _as_module_entry_tuple(raw: object) -> Tuple[SemanticIdentifierModuleReview, ...]:
    entries = []
    seen = set()
    for item in _require_table_items(raw, label='module_entries'):
        entries.append(_module_review_from_item(item, seen=seen))
    return tuple(entries)


def _as_symbol_entry_tuple(raw: object) -> Tuple[SemanticIdentifierSymbolReview, ...]:
    entries = []
    seen = set()
    for item in _require_table_items(raw, label='symbol_entries'):
        path = _as_rel_path(item.get('path'), label='symbol_entries.path')
        symbol = require_string(item.get('symbol'), field=f'{path}.symbol')
        key = (path, symbol)
        if key in seen:
            raise ValueError(f'Duplicate symbol review entry: {path}:{symbol}')
        seen.add(key)
        entries.append(
            SemanticIdentifierSymbolReview(
                path=path,
                symbol=symbol,
                decision=_as_decision(item.get('decision'), label=f'{path}:{symbol}.decision'),
                reason=require_string(item.get('reason'), field=f'{path}:{symbol}.reason'),
            )
        )
    return tuple(entries)


def _as_structured_key_entry_tuple(
    raw: object,
) -> Tuple[SemanticIdentifierStructuredKeyReview, ...]:
    entries = []
    seen = set()
    for item in _require_table_items(raw, label='structured_key_entries'):
        path = _as_rel_path(item.get('path'), label='structured_key_entries.path')
        key = require_string(item.get('key'), field=f'{path}.key')
        pair = (path, key)
        if pair in seen:
            raise ValueError(f'Duplicate structured key review entry: {path}:{key}')
        seen.add(pair)
        decision = _as_decision(item.get('decision'), label=f'{path}:{key}.decision')
        candidate = _as_optional_string(item.get('candidate'), label=f'{path}:{key}.candidate')
        if decision == 'rename_planned' and not candidate:
            raise ValueError(f'{path}:{key}.candidate must be set for decision=rename_planned')
        entries.append(
            SemanticIdentifierStructuredKeyReview(
                path=path,
                key=key,
                decision=decision,
                reason=require_string(item.get('reason'), field=f'{path}:{key}.reason'),
                candidate=candidate,
            )
        )
    return tuple(entries)


def _apply_payload(payload: dict) -> SemanticIdentifierReviewPolicy:
    if 'compatibility_surface' in payload:
        raise ValueError(
            'compatibility_surface section is retired; only py36+ compatibility remains supported'
        )
    scan = payload['scan']
    scan_python_roots = require_string_tuple(
        scan['python_roots'],
        field='scan.python_roots',
    )
    module_scan_python_roots = _resolve_scan_roots(
        scan,
        key='module_python_roots',
        fallback=scan_python_roots,
    )
    structured_key_scan_python_roots = _resolve_scan_roots(
        scan,
        key='structured_key_python_roots',
        fallback=scan_python_roots,
    )
    structured_key_exact_scan_python_roots = _resolve_scan_roots(
        scan,
        key='structured_key_exact_python_roots',
        fallback=(),
    )
    symbol_scan_python_roots = _resolve_scan_roots(
        scan,
        key='symbol_python_roots',
        fallback=scan_python_roots,
    )
    skip_prefixes = require_string_tuple(
        scan.get('skip_prefixes', []),
        field='scan.skip_prefixes',
    )
    skip_segments = require_string_tuple(
        scan.get('skip_segments', []),
        field='scan.skip_segments',
    )
    module_review = payload['module_review']
    module_tokens = _as_token_tuple(
        module_review['tokens'],
        label='module_review.tokens',
    )
    module_max_name_length_python_roots = _resolve_scan_roots(
        module_review,
        key='max_name_length_python_roots',
        fallback=module_scan_python_roots,
    )
    module_max_name_length = _as_optional_positive_int(
        module_review.get('max_name_length'),
        label='module_review.max_name_length',
    )
    structured_key_suffixes = _as_suffix_tuple(
        payload.get('structured_key_review', {}).get('suffixes', []),
        label='structured_key_review.suffixes',
    )
    structured_key_exact_keys = _as_token_tuple(
        payload.get('structured_key_review', {}).get('exact_keys', []),
        label='structured_key_review.exact_keys',
    )
    symbol_review = payload['symbol_review']
    symbol_tokens = _as_token_tuple(
        symbol_review['tokens'],
        label='symbol_review.tokens',
    )
    symbol_max_name_length = _as_optional_positive_int(
        symbol_review.get('max_name_length'),
        label='symbol_review.max_name_length',
    )
    module_entries = _as_module_entry_tuple(payload.get('module_entries', []))
    structured_key_entries = _as_structured_key_entry_tuple(
        payload.get('structured_key_entries', [])
    )
    symbol_entries = _as_symbol_entry_tuple(payload.get('symbol_entries', []))
    return SemanticIdentifierReviewPolicy(
        scan_python_roots=scan_python_roots,
        module_scan_python_roots=module_scan_python_roots,
        structured_key_exact_scan_python_roots=structured_key_exact_scan_python_roots,
        structured_key_scan_python_roots=structured_key_scan_python_roots,
        symbol_scan_python_roots=symbol_scan_python_roots,
        skip_prefixes=skip_prefixes,
        skip_segments=skip_segments,
        module_tokens=module_tokens,
        module_max_name_length_python_roots=module_max_name_length_python_roots,
        module_max_name_length=module_max_name_length,
        structured_key_exact_keys=structured_key_exact_keys,
        structured_key_suffixes=structured_key_suffixes,
        symbol_tokens=symbol_tokens,
        symbol_max_name_length=symbol_max_name_length,
        module_entries=module_entries,
        structured_key_entries=structured_key_entries,
        symbol_entries=symbol_entries,
    )

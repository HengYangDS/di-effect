"""Canonical control-plane checkout metadata semantics.

Responsibility: own the stable checkout metadata payload and normalization rules shared across
control-plane runtime, storage, and rendering surfaces.
Usage: import from CLI or tooling surfaces that need canonical checkout metadata fields.
Boundary: pure metadata projection only; git/process/path discovery lives in caller-specific owners.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import MutableMapping

from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.model import MISSING
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.tokens.booleans import bool_token
from di_effect_core.normalize.tokens.paths import path_token
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Types and Constants
# ============================================================================

_CHECKOUT_METADATA_FALLBACK_KEYS = {
    'checkout_root': ('worktree_root',),
    'checkout_branch': ('branch',),
    'checkout_head_sha': ('head_sha', 'commit_sha'),
    'checkout_kind': ('checkout_role',),
    'primary_expected_branch': ('expected_primary_branch',),
}
_CHECKOUT_METADATA_PRESENCE_KEYS = (
    'checkout_root',
    'checkout_branch',
    'checkout_head_sha',
    'checkout_kind',
    'primary_root',
    'primary_expected_branch',
    'expected_checkout_root',
)
_CHECKOUT_BASE_METADATA_FIELDS = (
    projection_field(
        'checkout_root',
        ('checkout_root', 'worktree_root'),
        normalizer=path_token,
        default='',
    ),
    projection_field(
        'checkout_branch',
        ('checkout_branch', 'branch'),
        normalizer=text_token,
        default='',
    ),
    projection_field(
        'checkout_kind',
        ('checkout_kind', 'checkout_role'),
        normalizer=text_token,
        default='',
    ),
    projection_field('primary_root', normalizer=path_token, default=''),
    projection_field(
        'primary_expected_branch',
        ('primary_expected_branch', 'expected_primary_branch'),
        normalizer=text_token,
        default='',
    ),
)
_CHECKOUT_HEAD_METADATA_FIELD = projection_field(
    'checkout_head_sha',
    ('checkout_head_sha', 'head_sha', 'commit_sha'),
    normalizer=text_token,
    default='',
)
_CHECKOUT_OPTIONAL_HEAD_METADATA_FIELD = projection_field(
    'checkout_head_sha',
    ('checkout_head_sha', 'head_sha', 'commit_sha'),
    normalizer=text_token,
)
_CHECKOUT_OPTIONAL_METADATA_FIELDS = (
    projection_field('primary_matches_expected', normalizer=bool_token),
    projection_field('expected_checkout_root', normalizer=path_token),
)
_CHECKOUT_METADATA_FIELDS = (
    *_CHECKOUT_BASE_METADATA_FIELDS,
    _CHECKOUT_HEAD_METADATA_FIELD,
    *_CHECKOUT_OPTIONAL_METADATA_FIELDS,
)
_CHECKOUT_METADATA_PAYLOAD_FIELDS = (
    *_CHECKOUT_BASE_METADATA_FIELDS,
    _CHECKOUT_OPTIONAL_HEAD_METADATA_FIELD,
    *_CHECKOUT_OPTIONAL_METADATA_FIELDS,
)

# ============================================================================
# Public API
# ============================================================================


def checkout_metadata_payload(
    *,
    checkout_root: object,
    checkout_branch: object,
    checkout_kind: object,
    primary_root: object,
    primary_expected_branch: object,
    checkout_head_sha: object = MISSING,
    primary_matches_expected: object = MISSING,
    expected_checkout_root: object = MISSING,
) -> Dict[str, object]:
    """Return one canonical checkout-metadata payload."""
    raw: Dict[str, object] = {
        'checkout_root': checkout_root,
        'checkout_branch': checkout_branch,
        'checkout_kind': checkout_kind,
        'primary_root': primary_root,
        'primary_expected_branch': primary_expected_branch,
    }
    if checkout_head_sha is not MISSING:
        raw['checkout_head_sha'] = checkout_head_sha
    if primary_matches_expected is not MISSING:
        raw['primary_matches_expected'] = primary_matches_expected
    if expected_checkout_root is not MISSING:
        raw['expected_checkout_root'] = expected_checkout_root
    return project_mapping(raw, _CHECKOUT_METADATA_PAYLOAD_FIELDS)


def canonical_checkout_metadata(data: Mapping[str, object]) -> Dict[str, object]:
    """Normalize one checkout metadata mapping with canonical keys."""
    return project_mapping(data, _CHECKOUT_METADATA_FIELDS)


def apply_checkout_metadata(
    target: MutableMapping[str, object], metadata: Mapping[str, object]
) -> None:
    """Rewrite one mutable payload with canonical checkout metadata only."""
    normalized = canonical_checkout_metadata(metadata)
    for aliases in _CHECKOUT_METADATA_FALLBACK_KEYS.values():
        for alias in aliases:
            target.pop(alias, None)
    target.update(normalized)


def checkout_metadata_present(data: Mapping[str, object]) -> bool:
    """Return whether one payload carries any checkout metadata worth normalizing."""
    metadata = canonical_checkout_metadata(data)
    return any(str(metadata.get(key) or '').strip() for key in _CHECKOUT_METADATA_PRESENCE_KEYS)


def normalize_worktree_root(value: object) -> str:
    """Normalize one checkout path for stable equality comparisons."""
    token = text_token(value)
    if not token:
        return ''
    return os.path.normcase(str(Path(token).resolve()))


def same_worktree_root(left: object, right: object) -> bool:
    """Return whether two checkout-root candidates resolve to the same location."""
    left_token = normalize_worktree_root(left)
    right_token = normalize_worktree_root(right)
    return bool(left_token and right_token and left_token == right_token)

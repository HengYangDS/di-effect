"""Shared branch naming helpers.

Responsibility: Centralize low-level branch token, prefix, suffix, and slug normalization.
Usage: Import from branch-policy loaders and branch-role orchestration helpers.
Boundary: Pure string transforms only; no git, filesystem, or policy I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

_BranchNameNormalizer = Callable[[object], str]

# ============================================================================
# Public API
# ============================================================================


def normalize_branch_name(value: object) -> str:
    """Return one normalized branch token."""
    if not isinstance(value, str):
        return ''
    token = value.strip()
    if token.startswith('refs/heads/'):
        token = token[len('refs/heads/') :]
    if token.startswith('origin/'):
        token = token[len('origin/') :]
    return token.strip()


def normalize_branch_tuple(
    raw: object,
    *,
    label: str,
    name_normalizer: _BranchNameNormalizer = normalize_branch_name,
) -> Tuple[str, ...]:
    """Return normalized tuple of non-empty branch names."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {label} list[str], got {type(item).__name__}')
        token = name_normalizer(item)
        if token:
            values.append(token)
    if not values:
        raise ValueError(f'{label} must contain at least one non-empty branch')
    return tuple(values)


def normalize_branch_prefix(
    raw: object,
    *,
    label: str,
    name_normalizer: _BranchNameNormalizer = normalize_branch_name,
) -> str:
    """Return one canonical branch-role prefix ending in ``/``."""
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = name_normalizer(raw).strip().strip('/')
    if not token:
        raise ValueError(f'{label} must contain a non-empty branch prefix')
    return f'{token}/'


def has_branch_prefix(
    branch: object,
    prefix: str,
    *,
    name_normalizer: _BranchNameNormalizer = normalize_branch_name,
) -> bool:
    """Return True when one normalized branch uses the supplied non-empty prefix."""
    token = name_normalizer(branch)
    return bool(prefix) and token.startswith(prefix) and len(token) > len(prefix)


def resolve_branch_role_suffix(
    value: object,
    *,
    prefix: str,
    empty_message: str,
    missing_suffix_message: str,
    invalid_pattern_message: str,
    default_value: object = None,
    allow_nested_suffix: bool = True,
    name_normalizer: _BranchNameNormalizer = normalize_branch_name,
) -> str:
    """Return the canonical suffix for one prefixed branch role."""
    token = name_normalizer(value).strip()
    if not token and default_value is not None:
        token = name_normalizer(default_value).strip()
    if not token:
        raise ValueError(empty_message)
    token = token.strip('/')
    if token.startswith(prefix):
        suffix = token[len(prefix) :].strip('/')
        if not suffix:
            raise ValueError(missing_suffix_message)
        if not allow_nested_suffix and '/' in suffix:
            raise ValueError(invalid_pattern_message)
        return suffix
    if '/' in token:
        raise ValueError(invalid_pattern_message)
    return token


def branch_name_slug(branch_name: object) -> str:
    """Return one filesystem-safe slug projection for a branch token."""
    return str(branch_name or '').replace('/', '-')

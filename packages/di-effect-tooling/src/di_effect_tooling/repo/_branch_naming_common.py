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
# Exports
# ============================================================================

__all__ = [
    'branch_name_slug',
    'has_branch_prefix',
    'normalize_branch_name',
    'normalize_branch_prefix',
    'normalize_branch_tuple',
    'resolve_branch_role_suffix',
]

# ============================================================================
# Types and Constants
# ============================================================================

BranchNameNormalizer = Callable[[object], str]

# ============================================================================
# Public API
# ============================================================================


def normalize_branch_name(value: object) -> str:
    """Return one normalized branch token.

    Args:
        value (object): Candidate branch token.

    Returns:
        str: Normalized branch name with tracked prefixes removed.
    """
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
    name_normalizer: BranchNameNormalizer = normalize_branch_name,
) -> Tuple[str, ...]:
    """Return normalized tuple of non-empty branch names.

    Args:
        raw (object): Candidate branch-name list.
        label (str): Field label used in diagnostics.
        name_normalizer (BranchNameNormalizer): Branch token normalizer.

    Returns:
        Tuple[str, ...]: Normalized non-empty branch names.

    Raises:
        TypeError: If ``raw`` is not a list of strings.
        ValueError: If no non-empty branch names remain after normalization.
    """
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
    name_normalizer: BranchNameNormalizer = normalize_branch_name,
) -> str:
    """Return one canonical branch-role prefix ending in ``/``.

    Args:
        raw (object): Candidate branch-role prefix.
        label (str): Field label used in diagnostics.
        name_normalizer (BranchNameNormalizer): Branch token normalizer.

    Returns:
        str: Normalized branch-role prefix with one trailing slash.

    Raises:
        TypeError: If ``raw`` is not a string value.
        ValueError: If the normalized prefix is empty.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = name_normalizer(raw).strip().strip('/')
    if not token:
        raise ValueError(f'{label} must contain a non-empty branch prefix')
    return '{0}/'.format(token)


def has_branch_prefix(
    branch: object,
    prefix: str,
    *,
    name_normalizer: BranchNameNormalizer = normalize_branch_name,
) -> bool:
    """Return True when one normalized branch uses the supplied non-empty prefix.

    Args:
        branch (object): Candidate branch token.
        prefix (str): Non-empty branch-role prefix ending in ``/``.
        name_normalizer (BranchNameNormalizer): Branch token normalizer.

    Returns:
        bool: True when the branch uses the prefix and includes a non-empty suffix.
    """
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
    name_normalizer: BranchNameNormalizer = normalize_branch_name,
) -> str:
    """Return the canonical suffix for one prefixed branch role.

    Args:
        value (object): Candidate branch token.
        prefix (str): Canonical branch-role prefix ending in ``/``.
        empty_message (str): Error raised when no branch token is available.
        missing_suffix_message (str): Error raised when the prefix has no suffix.
        invalid_pattern_message (str): Error raised when the token violates the role pattern.
        default_value (object): Optional fallback token when ``value`` is blank.
        allow_nested_suffix (bool): Whether one prefixed suffix may still contain ``/``.
        name_normalizer (BranchNameNormalizer): Branch token normalizer.

    Returns:
        str: Canonical suffix for the branch role.

    Raises:
        ValueError: If the token is empty or violates the role pattern.
    """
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
    """Return one filesystem-safe slug projection for a branch token.

    Args:
        branch_name (object): Candidate branch token.

    Returns:
        str: Branch token with path separators projected to ``-``.
    """
    return str(branch_name or '').replace('/', '-')

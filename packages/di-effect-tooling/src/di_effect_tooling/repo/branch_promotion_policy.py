"""Branch promotion policy helpers.

Responsibility: Load canonical release/integration branch promotion defaults from policy TOML.
Usage: Import constants and helpers from CI-facing promotion guards.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BRANCH_PROMOTION_INTEGRATION_BRANCHES',
    'BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES',
    'BRANCH_PROMOTION_RELEASE_BRANCHES',
    'BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX',
    'BRANCH_PROMOTION_TASK_BRANCH_PREFIX',
    'BRANCH_PROMOTION_PROOF_BRANCH_PREFIX',
    'is_local_only_branch',
    'is_integration_branch',
    'is_release_branch',
    'is_review_branch',
    'normalize_branch_name',
]

# ============================================================================
# Types and Constants
# ============================================================================

BRANCH_PROMOTION_POLICY_ENV = 'DI_EFFECT_BRANCH_PROMOTION_POLICY_PATH'
BRANCH_PROMOTION_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/branch_promotion.toml')
BRANCH_PROMOTION_POLICY_PATH = BRANCH_PROMOTION_POLICY_DEFAULT_PATH.as_posix()

BRANCH_PROMOTION_RELEASE_BRANCHES: Tuple[str, ...] = ()
BRANCH_PROMOTION_INTEGRATION_BRANCHES: Tuple[str, ...] = ()
BRANCH_PROMOTION_TASK_BRANCH_PREFIX = ''
BRANCH_PROMOTION_PROOF_BRANCH_PREFIX = ''
BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX = ''
BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES: Tuple[str, ...] = ()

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


def is_release_branch(branch: object) -> bool:
    """Return True when the branch is a protected release target.

    Args:
        branch (object): Candidate branch token.

    Returns:
        bool: True when the normalized branch is a release target.
    """
    return normalize_branch_name(branch) in BRANCH_PROMOTION_RELEASE_BRANCHES


def is_integration_branch(branch: object) -> bool:
    """Return True when the branch is an allowed integration source.

    Args:
        branch (object): Candidate branch token.

    Returns:
        bool: True when the normalized branch is an integration source.
    """
    return normalize_branch_name(branch) in BRANCH_PROMOTION_INTEGRATION_BRANCHES


def is_review_branch(branch: object) -> bool:
    """Return True when the branch is a tracked review-candidate branch.

    Args:
        branch (object): Candidate branch token.

    Returns:
        bool: True when the normalized branch uses the configured review prefix.
    """
    token = normalize_branch_name(branch)
    prefix = BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX
    return bool(prefix) and token.startswith(prefix) and len(token) > len(prefix)


def is_local_only_branch(branch: object) -> bool:
    """Return True when the branch uses one local-only execution/proof prefix.

    Args:
        branch (object): Candidate branch token.

    Returns:
        bool: True when the normalized branch uses a local-only prefix with a suffix.
    """
    token = normalize_branch_name(branch)
    for prefix in BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES:
        if token.startswith(prefix) and len(token) > len(prefix):
            return True
    return False


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    """Return normalized tuple of non-empty string values.

    Args:
        raw (object): Candidate policy value.
        label (str): Field label used in diagnostics.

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
        token = normalize_branch_name(item)
        if token:
            values.append(token)
    if not values:
        raise ValueError(f'{label} must contain at least one non-empty branch')
    return tuple(values)


def _normalize_branch_prefix(raw: object, *, label: str) -> str:
    """Return one canonical branch-role prefix ending in ``/``.

    Args:
        raw (object): Candidate branch-role prefix.
        label (str): Field label used in diagnostics.

    Returns:
        str: Normalized branch-role prefix with one trailing slash.

    Raises:
        TypeError: If ``raw`` is not a string value.
        ValueError: If the normalized prefix is empty.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = normalize_branch_name(raw).strip()
    token = token.strip('/')
    if not token:
        raise ValueError(f'{label} must contain a non-empty branch prefix')
    return '{0}/'.format(token)


def _apply_payload(payload: dict) -> None:
    """Apply policy payload values into module constants.

    Args:
        payload (dict): Parsed policy payload.

    Raises:
        ValueError: If tracked branch-role prefixes are not distinct.
    """
    global BRANCH_PROMOTION_RELEASE_BRANCHES  # noqa: PLW0603
    global BRANCH_PROMOTION_INTEGRATION_BRANCHES  # noqa: PLW0603
    global BRANCH_PROMOTION_TASK_BRANCH_PREFIX  # noqa: PLW0603
    global BRANCH_PROMOTION_PROOF_BRANCH_PREFIX  # noqa: PLW0603
    global BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX  # noqa: PLW0603
    global BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES  # noqa: PLW0603

    branches = payload['branches']
    BRANCH_PROMOTION_RELEASE_BRANCHES = _as_string_tuple(
        branches['release'],
        label='branches.release',
    )
    BRANCH_PROMOTION_INTEGRATION_BRANCHES = _as_string_tuple(
        branches['integration'],
        label='branches.integration',
    )
    naming = payload['naming']
    BRANCH_PROMOTION_TASK_BRANCH_PREFIX = _normalize_branch_prefix(
        naming['task_prefix'],
        label='naming.task_prefix',
    )
    BRANCH_PROMOTION_PROOF_BRANCH_PREFIX = _normalize_branch_prefix(
        naming['proof_prefix'],
        label='naming.proof_prefix',
    )
    BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX = _normalize_branch_prefix(
        naming['review_prefix'],
        label='naming.review_prefix',
    )
    prefixes = (
        BRANCH_PROMOTION_TASK_BRANCH_PREFIX,
        BRANCH_PROMOTION_PROOF_BRANCH_PREFIX,
        BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX,
    )
    if len(set(prefixes)) != len(prefixes):
        raise ValueError('Branch promotion naming prefixes must be distinct.')
    BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES = (
        BRANCH_PROMOTION_TASK_BRANCH_PREFIX,
        BRANCH_PROMOTION_PROOF_BRANCH_PREFIX,
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=BRANCH_PROMOTION_POLICY_ENV,
    default_rel=BRANCH_PROMOTION_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)

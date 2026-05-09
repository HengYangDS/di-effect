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

from di_effect_tooling.repo.branch_naming import has_branch_prefix
from di_effect_tooling.repo.branch_naming import normalize_branch_name
from di_effect_tooling.repo.branch_naming import normalize_branch_prefix
from di_effect_tooling.repo.branch_naming import normalize_branch_tuple
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict

# ============================================================================
# Types and Constants
# ============================================================================

_BRANCH_PROMOTION_POLICY_ENV = 'DI_EFFECT_BRANCH_PROMOTION_POLICY_PATH'
_BRANCH_PROMOTION_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/branch_promotion.toml')
_BRANCH_PROMOTION_POLICY_PATH = _BRANCH_PROMOTION_POLICY_DEFAULT_PATH.as_posix()
BRANCH_PROMOTION_RELEASE_BRANCHES: Tuple[str, ...] = ()
BRANCH_PROMOTION_INTEGRATION_BRANCHES: Tuple[str, ...] = ()
BRANCH_PROMOTION_TASK_BRANCH_PREFIX = ''
BRANCH_PROMOTION_PROOF_BRANCH_PREFIX = ''
BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX = ''
BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES: Tuple[str, ...] = ()
_BRANCH_TUPLE_BINDINGS = (
    ('BRANCH_PROMOTION_RELEASE_BRANCHES', 'release'),
    ('BRANCH_PROMOTION_INTEGRATION_BRANCHES', 'integration'),
)
_PREFIX_BINDINGS = (
    ('BRANCH_PROMOTION_TASK_BRANCH_PREFIX', 'task_prefix'),
    ('BRANCH_PROMOTION_PROOF_BRANCH_PREFIX', 'proof_prefix'),
    ('BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX', 'review_prefix'),
)

# ============================================================================
# Public API
# ============================================================================


def is_release_branch(branch: object) -> bool:
    """Return True when the branch is a protected release target."""
    return normalize_branch_name(branch) in BRANCH_PROMOTION_RELEASE_BRANCHES


def is_integration_branch(branch: object) -> bool:
    """Return True when the branch is an allowed integration source."""
    return normalize_branch_name(branch) in BRANCH_PROMOTION_INTEGRATION_BRANCHES


def is_review_branch(branch: object) -> bool:
    """Return True when the branch is a tracked review-candidate branch."""
    return has_branch_prefix(branch, BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX)


def is_local_only_branch(branch: object) -> bool:
    """Return True when the branch uses one local-only execution/proof prefix."""
    for prefix in BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES:
        if has_branch_prefix(branch, prefix):
            return True
    return False


def primary_integration_branch() -> str:
    """Return the canonical primary integration branch token."""
    if not BRANCH_PROMOTION_INTEGRATION_BRANCHES:
        raise RuntimeError('Branch promotion policy must declare at least one integration branch.')
    token = normalize_branch_name(BRANCH_PROMOTION_INTEGRATION_BRANCHES[0])
    if not token:
        raise RuntimeError('First integration branch token resolved to empty.')
    return token


# ============================================================================
# Private Helpers
# ============================================================================


def _bind_branch_tuple_fields(
    namespace: dict,
    table: dict,
    *,
    section: str,
    bindings: Tuple[Tuple[str, str], ...],
) -> None:
    for target_name, key in bindings:
        namespace[target_name] = normalize_branch_tuple(table[key], label=f'{section}.{key}')


def _bind_branch_prefix_fields(
    namespace: dict,
    table: dict,
    *,
    section: str,
    bindings: Tuple[Tuple[str, str], ...],
) -> None:
    for target_name, key in bindings:
        namespace[target_name] = normalize_branch_prefix(table[key], label=f'{section}.{key}')


def _apply_payload(payload: dict) -> None:
    """Apply policy payload values into module constants."""
    module_globals = globals()
    branches = payload['branches']
    _bind_branch_tuple_fields(
        module_globals,
        branches,
        section='branches',
        bindings=_BRANCH_TUPLE_BINDINGS,
    )

    naming = payload['naming']
    _bind_branch_prefix_fields(
        module_globals,
        naming,
        section='naming',
        bindings=_PREFIX_BINDINGS,
    )

    task_prefix = module_globals['BRANCH_PROMOTION_TASK_BRANCH_PREFIX']
    proof_prefix = module_globals['BRANCH_PROMOTION_PROOF_BRANCH_PREFIX']
    review_prefix = module_globals['BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX']
    prefixes = (
        task_prefix,
        proof_prefix,
        review_prefix,
    )
    if len(set(prefixes)) != len(prefixes):
        raise ValueError('Branch promotion naming prefixes must be distinct.')
    module_globals['BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES'] = (
        task_prefix,
        proof_prefix,
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=_BRANCH_PROMOTION_POLICY_ENV,
    default_rel=_BRANCH_PROMOTION_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)  # type: ignore[func-returns-value]

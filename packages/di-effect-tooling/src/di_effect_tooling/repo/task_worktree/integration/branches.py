"""Integration-worktree branch and path policy.

Responsibility: normalize integration-worktree branch names and derive canonical sibling paths.
Usage: import from integration control flows and focused path-policy tests.
Boundary: branch/path policy only; git worktree creation lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.branch_naming import resolve_branch_role_suffix
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_PROOF_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_RELEASE_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import is_integration_branch
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name
from di_effect_tooling.repo.branch_promotion.policy import primary_integration_branch
from di_effect_tooling.repo.task_worktree.linked_checkout.paths import build_default_worktree_path

# ============================================================================
# Public API
# ============================================================================


def normalize_integration_worktree_branch_name(branch_name: object) -> str:
    """Normalize one integration-worktree branch token to ``integration/<branch>``."""
    proof_prefix = BRANCH_PROMOTION_PROOF_BRANCH_PREFIX
    token = normalize_branch_name(branch_name).strip().strip('/')
    if token in BRANCH_PROMOTION_RELEASE_BRANCHES:
        raise ValueError('Integration worktree must not target a protected release branch.')
    suffix = resolve_branch_role_suffix(
        branch_name,
        prefix=proof_prefix,
        default_value=primary_integration_branch(),
        empty_message='Integration worktree branch must be non-empty.',
        missing_suffix_message=(
            f'Integration worktree branch must include a suffix after {proof_prefix}.'
        ),
        invalid_pattern_message=f'Integration worktree branches must use {proof_prefix}* naming.',
        allow_nested_suffix=False,
    )
    if not is_integration_branch(suffix):
        raise ValueError('Integration worktree must target a configured integration branch.')
    return f'{proof_prefix}{suffix}'


def build_default_integration_worktree_path(primary_root: Path, branch_name: object = None) -> Path:
    """Return the canonical sibling path for one integration worktree."""
    normalized_branch = normalize_integration_worktree_branch_name(branch_name)
    return build_default_worktree_path(primary_root, normalized_branch)

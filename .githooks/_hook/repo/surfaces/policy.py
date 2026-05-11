"""Hook-safe repo policy surface loaders."""

# ============================================================================
# Imports
# ============================================================================

from types import ModuleType
from typing import FrozenSet

import _hook.repo.loading as repo_loading

# ============================================================================
# Types and Constants
# ============================================================================

_BRANCH_PROMOTION_EVALUATOR_MODULE_NAME = 'di_effect_tooling.repo.branch_promotion.evaluator'
_BRANCH_PROMOTION_POLICY_MODULE_NAME = 'di_effect_tooling.repo.branch_promotion.policy'
_EXECUTION_BOUNDARY_POLICY_MODULE_NAME = (
    'di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.policy.loading'
)

# ============================================================================
# Public API
# ============================================================================


def load_branch_promotion_evaluator() -> ModuleType:
    """Return the current-worktree branch-promotion evaluator module."""
    return repo_loading._load_repo_file_module(
        module_name='_hook_repo_branch_promotion_evaluator',
        import_name=_BRANCH_PROMOTION_EVALUATOR_MODULE_NAME,
    )


def load_branch_promotion_policy() -> ModuleType:
    """Return the current-worktree branch-promotion policy module."""
    return repo_loading._load_repo_file_module(
        module_name='_hook_repo_branch_promotion_policy',
        import_name=_BRANCH_PROMOTION_POLICY_MODULE_NAME,
    )


def load_execution_boundary_step_ids(attribute_name: str) -> FrozenSet[str]:
    """Return one normalized execution-boundary step-id set."""
    module = _load_execution_boundary_policy()
    raw = getattr(module, attribute_name, ())
    return frozenset(str(step).strip() for step in raw if str(step).strip())


# ============================================================================
# Private Helpers
# ============================================================================


def _load_execution_boundary_policy() -> ModuleType:
    """Return the current-worktree execution-boundary policy module."""
    return repo_loading._load_repo_file_module(
        module_name='_hook_repo_execution_boundary_policy',
        import_name=_EXECUTION_BOUNDARY_POLICY_MODULE_NAME,
    )

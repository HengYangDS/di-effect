"""Tests for di-effect-orchestration module dependency contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.contracts.dependencies.modules as module_dependency_policy
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_di_effect_orchestration_module_scopes_have_no_policy_violations() -> None:
    root = repository_root()
    requested_paths = [
        Path('packages/di-effect-orchestration/src/di_effect_orchestration/contracts'),
        Path('packages/di-effect-orchestration/src/di_effect_orchestration/runtime'),
        Path('packages/di-effect-orchestration/src/di_effect_orchestration/platforms'),
    ]

    violations = module_dependency_policy.collect_module_scope_violations(
        root,
        requested_paths,
    )

    assert violations == []

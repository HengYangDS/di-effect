"""Contract test for changed-scope guidance policy closure."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance import (
    collect_changed_scope_guidance_check_result,
)
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_repo_surfaces_keep_changed_scope_guidance_contract() -> None:
    result = collect_changed_scope_guidance_check_result(
        repository_root(),
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )
    assert result.issues == ()

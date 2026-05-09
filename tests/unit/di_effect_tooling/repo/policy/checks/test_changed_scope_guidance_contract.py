"""Contract test for changed-scope guidance policy closure."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance import (
    collect_changed_scope_guidance_check_result,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return repository root by walking to the bootstrap marker."""
    path = Path(__file__).resolve()
    for parent in path.parents:
        if (parent / 'repo_path_bootstrap.py').is_file():
            return parent
    message = f'Unable to locate repo root from {path}'
    raise RuntimeError(message)


# ============================================================================
# Tests
# ============================================================================


def test_repo_surfaces_keep_changed_scope_guidance_contract() -> None:
    result = collect_changed_scope_guidance_check_result(
        _repo_root(),
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )
    assert result.issues == ()

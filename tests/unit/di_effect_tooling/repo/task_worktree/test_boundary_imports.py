"""Tests for task-worktree boundary-root import discipline."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

import di_effect_tooling.repo.policy.checks.surfaces.imports.public as public_imports
import di_effect_tooling.repo.policy.checks.surfaces.imports.style as import_style
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

REPO_ROOT = repository_root()
BOUNDARY_ROOTS = (
    'di_effect_tooling.repo.task_worktree.bootstrap',
    'di_effect_tooling.repo.task_worktree.integration',
    'di_effect_tooling.repo.task_worktree.post_create',
)
SCAN_PATHS = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide',
    'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/runtime',
    'tests/unit/di_effect_tooling/repo/task_worktree',
    'tests/unit/di_effect_tooling/repo/workspace/cli',
    'tests/unit/di_effect_tooling/repo/task_branch/integration',
    'tests/unit/di_effect_tooling/test_ide_shelf_recovery.py',
    'tests/unit/di_effect_tooling/test_landed_task_retirement.py',
    'tests/unit/di_effect_tooling/test_preserved_local_state.py',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_boundary_root_import_issues() -> List[str]:
    """Return task-worktree boundary-root issues from the governed global scanners."""
    issues = list(public_imports.collect_public_import_contract_issues(REPO_ROOT, SCAN_PATHS))
    issues.extend(import_style.collect_import_style_issues(REPO_ROOT, SCAN_PATHS))
    return [
        issue for issue in issues if any(boundary_root in issue for boundary_root in BOUNDARY_ROOTS)
    ]


# ============================================================================
# Tests
# ============================================================================


def test_task_worktree_boundary_packages_are_not_imported_from_root() -> None:
    assert _collect_boundary_root_import_issues() == []

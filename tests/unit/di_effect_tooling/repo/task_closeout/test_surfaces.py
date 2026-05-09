"""Surface governance tests for `di_effect_tooling.repo.task_closeout`."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Tuple

# ============================================================================
# Test Data
# ============================================================================

_PACKAGE_BOUNDARIES: Tuple[Path, ...] = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/__init__.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/cli/__init__.py'),
)
_IMPLEMENTATION_MODULES: Tuple[Path, ...] = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/audit.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/classification.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/closeout.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/command_contract.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/landed_retirement.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/preserved_state.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/cli/audit_task_closeout.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/cli/closeout_task_branch.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/cli/'
        'promote_preserved_task_worktree.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/cli/'
        'retire_landed_task_worktrees.py'
    ),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the repository root."""
    return Path(__file__).resolve().parents[5]


# ============================================================================
# Tests
# ============================================================================


def test_task_closeout_package_boundaries_remain_docstring_only() -> None:
    root = _repo_root()

    for rel_path in _PACKAGE_BOUNDARIES:
        tree = ast.parse(
            (root / rel_path).read_text(encoding='utf-8'), filename=rel_path.as_posix()
        )
        body = list(getattr(tree, 'body', ()))

        assert len(body) == 1
        assert isinstance(body[0], ast.Expr)
        assert isinstance(body[0].value, ast.Constant)
        assert isinstance(body[0].value.value, str)


def test_task_closeout_implementation_module_registry_tracks_live_files() -> None:
    root = _repo_root()
    missing_paths: List[str] = []

    for rel_path in _IMPLEMENTATION_MODULES:
        if (root / rel_path).exists():
            continue
        missing_paths.append(rel_path.as_posix())

    assert missing_paths == []

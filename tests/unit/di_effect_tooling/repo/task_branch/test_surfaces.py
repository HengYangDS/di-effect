"""Surface governance tests for `di_effect_tooling.repo.task_branch`."""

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
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/__init__.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/__init__.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/integration/__init__.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/support/__init__.py'),
)
_IMPLEMENTATION_MODULES: Tuple[Path, ...] = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/archive.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/handoff.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/identity.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/materialization.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/replay_probe.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/archive_task_branch_refs.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/export_submit_branch.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/integrate_task_branch.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/materialize_slice_branch.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/probe_replay.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/integration/refs.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/integration/workflow.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/support/promotion.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/support/replay.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/support/runtime.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/support/validation.py'),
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


def test_task_branch_package_boundaries_remain_docstring_only() -> None:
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


def test_task_branch_modules_do_not_declare_export_noise() -> None:
    root = _repo_root()
    violations: List[str] = []

    for rel_path in _IMPLEMENTATION_MODULES:
        for line_no, line in enumerate(
            (root / rel_path).read_text(encoding='utf-8').splitlines(), start=1
        ):
            stripped = line.strip()
            if stripped == '# Exports' or '__all__ =' in line:
                violations.append(f'{rel_path.as_posix()}:{line_no}: {stripped}')

    assert violations == []

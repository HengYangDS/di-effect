"""Surface governance tests for `di_effect_tooling.repo.task_worktree`."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

_PACKAGE_BOUNDARIES: tuple[Path, ...] = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/__init__.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/bootstrap/__init__.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/branches/__init__.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/cli/__init__.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/handoff/__init__.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/integration/__init__.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/__init__.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/primary/__init__.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/linked_checkout/__init__.py'
    ),
)
_IMPLEMENTATION_MODULES: tuple[Path, ...] = (
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/bootstrap/control.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/bootstrap/creation.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/bootstrap/upstream.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/branches/identity.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/cli/worktree/create.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/cli/worktree/handoff_primary.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/cli/worktree/handoff_task.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/cli/worktree/retire.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/handoff/branches.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/handoff/primary.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/handoff/scope.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/handoff/task.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/handoff/transfer.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/integration/branches.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/integration/control.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/integration/creation.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/integration/upstream.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/control.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/control_plane.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/environment.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/ide.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/launcher.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/mcp.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/primary/repair.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/primary/status.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/retirement.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/linked_checkout/bootstrap.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/linked_checkout/models.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/linked_checkout/paths.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/linked_checkout/runtime.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/linked_checkout/upstream.py'
    ),
)
_TASK_WORKTREE_ROOT = Path('packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree')

# ============================================================================
# Tests
# ============================================================================


def test_task_worktree_package_boundaries_remain_docstring_only() -> None:
    root = repository_root()

    for rel_path in _PACKAGE_BOUNDARIES:
        tree = ast.parse(
            (root / rel_path).read_text(encoding='utf-8'), filename=rel_path.as_posix()
        )
        body = list(getattr(tree, 'body', ()))

        if not body:
            continue
        assert len(body) == 1
        assert isinstance(body[0], ast.Expr)
        assert isinstance(body[0].value, ast.Constant)
        assert isinstance(body[0].value.value, str)


def test_task_worktree_modules_do_not_declare_export_noise() -> None:
    root = repository_root()
    violations: list[str] = []

    for rel_path in _IMPLEMENTATION_MODULES:
        for line_no, line in enumerate(
            (root / rel_path).read_text(encoding='utf-8').splitlines(), start=1
        ):
            stripped = line.strip()
            if stripped == '# Exports' or '__all__ =' in line:
                violations.append(f'{rel_path.as_posix()}:{line_no}: {stripped}')

    assert violations == []


def test_task_worktree_implementation_modules_are_explicitly_registered() -> None:
    root = repository_root()

    discovered = tuple(
        sorted(
            path.relative_to(root)
            for path in (root / _TASK_WORKTREE_ROOT).rglob('*.py')
            if path.name != '__init__.py'
        )
    )

    assert discovered == tuple(sorted(_IMPLEMENTATION_MODULES))


def test_task_worktree_post_create_actions_stay_role_scoped() -> None:
    root = repository_root()
    post_create_root = root / _TASK_WORKTREE_ROOT / 'post_create'

    discovered = tuple(sorted(path.name for path in post_create_root.glob('*.py')))

    assert discovered == (
        '__init__.py',
        'control.py',
        'control_plane.py',
        'environment.py',
        'ide.py',
        'launcher.py',
        'mcp.py',
    )

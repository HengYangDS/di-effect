"""Tests for scripts.git.create_task_worktree."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

import pytest

from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.git import create_task_worktree as module

# ============================================================================
# Helpers
# ============================================================================


def _status(*, primary_root: Path, current_root: Path) -> PrimaryWorktreeStatus:
    return PrimaryWorktreeStatus(
        current_root=current_root,
        expected_branch='dev',
        primary_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=WorktreeInfo(
            path=current_root,
            head='def456',
            branch='task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=(primary_root == current_root),
        ),
        primary_is_current=(primary_root == current_root),
        primary_is_dirty=False,
        primary_matches_expected=True,
    )


# ============================================================================
# Tests
# ============================================================================


def test_resolve_start_ref_prefers_local_integration_branch(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(module, 'git_ref_exists', lambda _root, ref: ref == 'refs/heads/dev')

    assert (
        module._resolve_start_ref(  # noqa: SLF001
            tmp_path,
            expected_branch='dev',
            requested=None,
        )
        == 'dev'
    )


def test_resolve_start_ref_falls_back_to_origin_integration_branch(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(module, 'git_ref_exists', lambda _root, ref: ref == 'origin/dev')

    assert (
        module._resolve_start_ref(  # noqa: SLF001
            tmp_path,
            expected_branch='dev',
            requested=None,
        )
        == 'origin/dev'
    )


def test_build_worktree_add_command_reuses_existing_local_task_branch(
    monkeypatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / 'di-effect-task-demo'
    monkeypatch.setattr(
        module,
        'git_ref_exists',
        lambda _root, ref: ref == 'refs/heads/task/demo',
    )

    command = module._build_worktree_add_command(  # noqa: SLF001
        tmp_path,
        worktrees=(),
        branch_name='task/demo',
        target_path=target,
        base_ref=None,
        expected_branch='dev',
    )

    assert command == ['git', 'worktree', 'add', str(target.resolve()), 'task/demo']


def test_build_worktree_add_command_bootstraps_new_branch_from_start_ref(
    monkeypatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / 'di-effect-task-demo'

    def _fake_ref_exists(_root: Path, ref: str) -> bool:
        return ref == 'origin/dev'

    monkeypatch.setattr(module, 'git_ref_exists', _fake_ref_exists)

    command = module._build_worktree_add_command(  # noqa: SLF001
        tmp_path,
        worktrees=(),
        branch_name='demo',
        target_path=target,
        base_ref=None,
        expected_branch='dev',
    )

    assert command == [
        'git',
        'worktree',
        'add',
        '-b',
        'task/demo',
        str(target.resolve()),
        'origin/dev',
    ]


def test_build_worktree_add_command_rejects_branch_already_checked_out(tmp_path: Path) -> None:
    existing = tmp_path / 'di-effect-task-demo'
    worktrees = (
        WorktreeInfo(
            path=existing,
            head='abc123',
            branch='task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with pytest.raises(RuntimeError, match='already checked out'):
        module._build_worktree_add_command(  # noqa: SLF001
            tmp_path,
            worktrees=worktrees,
            branch_name='task/demo',
            target_path=tmp_path / 'other-path',
            base_ref=None,
            expected_branch='dev',
        )


def test_run_repairs_primary_before_and_after_worktree_creation(
    monkeypatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-task-existing'
    primary.mkdir(parents=True, exist_ok=True)
    linked.mkdir(parents=True, exist_ok=True)
    created = tmp_path / 'di-effect-task-demo'
    calls = {'repair': [], 'command': None, 'cwd': None, 'built': None}
    status = _status(primary_root=primary, current_root=linked)

    def _fake_repair(
        root: Path,
        *,
        current_root: Optional[Path] = None,
        expected_branch: Optional[str] = None,
    ):
        calls['repair'].append((root, current_root, expected_branch))
        return status

    def _fake_build_command(
        root: Path,
        *,
        worktrees,
        branch_name: str,
        target_path: Path,
        base_ref: str,
        expected_branch: str,
    ) -> List[str]:
        calls['built'] = {
            'root': root,
            'worktrees': tuple(worktrees),
            'branch_name': branch_name,
            'target_path': target_path,
            'base_ref': base_ref,
            'expected_branch': expected_branch,
        }
        return ['git', 'worktree', 'add', str(target_path), branch_name]

    def _fake_run_command(command, *, cwd, capture_output, encoding, errors):  # noqa: ANN001
        _ = (capture_output, encoding, errors)
        calls['command'] = list(command)
        calls['cwd'] = cwd
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(module, 'repair_primary_worktree_branch', _fake_repair)
    monkeypatch.setattr(module, 'list_git_worktrees', lambda _root: ())
    monkeypatch.setattr(module, '_build_worktree_add_command', _fake_build_command)
    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(branch='demo', path=str(created), base_ref=None),
        current_root=linked,
    )

    assert code == 0
    assert calls['command'] == ['git', 'worktree', 'add', str(created.resolve()), 'task/demo']
    assert calls['cwd'] == primary
    assert calls['built'] == {
        'root': primary,
        'worktrees': (),
        'branch_name': 'task/demo',
        'target_path': created.resolve(),
        'base_ref': None,
        'expected_branch': 'dev',
    }
    assert calls['repair'] == [
        (linked, linked, None),
        (primary, linked, 'dev'),
    ]

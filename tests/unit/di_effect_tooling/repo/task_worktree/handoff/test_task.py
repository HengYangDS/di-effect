"""Tests for di_effect_tooling.repo.task_worktree.handoff.task."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.handoff.task as module
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.handoff.scope import DirtyWorktreeScope
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import WorktreeInfo

# ============================================================================
# Private Helpers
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
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=primary_root == current_root,
        ),
        primary_is_current=primary_root == current_root,
        primary_is_dirty=True,
        primary_matches_expected=True,
    )


def _bootstrap(
    *,
    task_branch: str,
    worktree_path: Path,
    primary_status: PrimaryWorktreeStatus,
) -> TaskWorktreeBootstrapResult:
    return TaskWorktreeBootstrapResult(
        task_branch=task_branch,
        worktree_path=worktree_path.resolve(),
        created=True,
        reused_existing=False,
        primary_status=primary_status,
    )


def _worktree(path: Path, *, branch: str) -> WorktreeInfo:
    return WorktreeInfo(
        path=path.resolve(),
        head='source123',
        branch=branch,
        is_detached=False,
        is_bare=False,
        is_primary=False,
    )


# ============================================================================
# Tests
# ============================================================================


def test_handoff_dirty_task_worktree_transfers_scope_and_can_retire_source(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-source'
    target = tmp_path / 'repo-task-target'
    status = _status(primary_root=primary, current_root=primary)
    scope = DirtyWorktreeScope(
        staged_patch='stage',
        unstaged_patch='work',
        tracked_paths=('packages/demo.py',),
        untracked_paths=('notes.txt',),
    )
    retirement = object()
    calls = {}
    monkeypatch.setattr(
        module, 'evaluate_primary_worktree_branch', lambda *_args, **_kwargs: status
    )
    monkeypatch.setattr(module, 'list_git_worktrees', lambda *_args, **_kwargs: ())
    monkeypatch.setattr(
        module,
        'find_active_branch_worktree',
        lambda *_args, **_kwargs: _worktree(source, branch='task/source'),
    )
    monkeypatch.setattr(module, 'collect_dirty_worktree_scope', lambda _root: scope)
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: _bootstrap(
            task_branch='task/repair',
            worktree_path=target,
            primary_status=status,
        ),
    )
    monkeypatch.setattr(module, 'require_clean_handoff_target', lambda _root: None)
    monkeypatch.setattr(
        module,
        'apply_scope_to_worktree',
        lambda **kwargs: calls.setdefault('apply', kwargs),
    )
    monkeypatch.setattr(
        module,
        'drop_scope_from_checkout',
        lambda root, scope: calls.setdefault('drop', (root, scope)),
    )
    monkeypatch.setattr(module, 'git_ref_is_landed', lambda *_args, **_kwargs: True)
    monkeypatch.setattr(module, 'retire_task_worktree', lambda *args, **kwargs: retirement)

    result = module.handoff_dirty_task_worktree(
        primary,
        source_branch='source',
        current_root=primary,
        branch_name='repair',
        drop_source=True,
        retire_source=True,
    )

    assert result.source_branch == 'task/source'
    assert result.source_worktree_path == source.resolve()
    assert result.task_branch == 'task/repair'
    assert result.worktree_path == target.resolve()
    assert result.dropped_from_source is True
    assert result.retirement_result is retirement
    assert calls['apply']['source_root'] == source.resolve()
    assert calls['apply']['target_root'] == target.resolve()
    assert calls['apply']['scope'] == scope
    assert calls['drop'] == (source.resolve(), scope)


def test_handoff_dirty_task_worktree_requires_drop_source_for_retirement(
    tmp_path: Path,
) -> None:
    try:
        module.handoff_dirty_task_worktree(
            tmp_path,
            source_branch='source',
            current_root=tmp_path,
            retire_source=True,
        )
    except RuntimeError as exc:
        assert 'retire_source requires drop_source=True' in str(exc)
    else:
        raise AssertionError('Expected retire_source to require drop_source.')


def test_handoff_dirty_task_worktree_rejects_unlanded_retirement(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-source'
    target = tmp_path / 'repo-task-target'
    status = _status(primary_root=primary, current_root=primary)
    scope = DirtyWorktreeScope(
        staged_patch='stage',
        unstaged_patch='',
        tracked_paths=('packages/demo.py',),
        untracked_paths=(),
    )
    calls = {}
    monkeypatch.setattr(
        module, 'evaluate_primary_worktree_branch', lambda *_args, **_kwargs: status
    )
    monkeypatch.setattr(module, 'list_git_worktrees', lambda *_args, **_kwargs: ())
    monkeypatch.setattr(
        module,
        'find_active_branch_worktree',
        lambda *_args, **_kwargs: _worktree(source, branch='task/source'),
    )
    monkeypatch.setattr(module, 'collect_dirty_worktree_scope', lambda _root: scope)
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: _bootstrap(
            task_branch='task/repair',
            worktree_path=target,
            primary_status=status,
        ),
    )
    monkeypatch.setattr(module, 'require_clean_handoff_target', lambda _root: None)
    monkeypatch.setattr(
        module,
        'apply_scope_to_worktree',
        lambda **kwargs: calls.setdefault('apply', kwargs),
    )
    monkeypatch.setattr(
        module,
        'drop_scope_from_checkout',
        lambda root, scope: calls.setdefault('drop', (root, scope)),
    )
    monkeypatch.setattr(module, 'git_ref_is_landed', lambda *_args, **_kwargs: False)

    try:
        module.handoff_dirty_task_worktree(
            primary,
            source_branch='source',
            current_root=primary,
            branch_name='repair',
            drop_source=True,
            retire_source=True,
        )
    except RuntimeError as exc:
        assert 'retirement requires a landed source branch' in str(exc)
    else:
        raise AssertionError('Expected unlanded source retirement to fail.')

    assert 'drop' not in calls

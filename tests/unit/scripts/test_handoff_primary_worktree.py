"""Tests for scripts.git.handoff_primary_worktree."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.dirty_worktree_handoff import DirtyWorktreeHandoffResult
from di_effect_tooling.repo.dirty_worktree_handoff import DirtyWorktreeScope
from di_effect_tooling.repo.task_worktree import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.git import handoff_primary_worktree as module

# ============================================================================
# Helpers
# ============================================================================


def _status(primary_root: Path) -> PrimaryWorktreeStatus:
    return PrimaryWorktreeStatus(
        current_root=primary_root,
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
            path=primary_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        primary_is_current=True,
        primary_is_dirty=True,
        primary_matches_expected=True,
    )


def _result(primary_root: Path, target_root: Path) -> DirtyWorktreeHandoffResult:
    status = _status(primary_root)
    return DirtyWorktreeHandoffResult(
        source_status=status,
        task_branch='task/recover',
        worktree_path=target_root.resolve(),
        bootstrap=TaskWorktreeBootstrapResult(
            task_branch='task/recover',
            worktree_path=target_root.resolve(),
            created=True,
            reused_existing=False,
            primary_status=status,
        ),
        scope=DirtyWorktreeScope(
            staged_patch='stage',
            unstaged_patch='work',
            tracked_paths=('packages/demo.py',),
            untracked_paths=('notes.txt',),
        ),
        dropped_from_source=True,
        primary_repaired=True,
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_handoff_summary(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    target = tmp_path / 'repo-task-recover'
    messages = []
    monkeypatch.setattr(
        module, 'handoff_primary_dirty_worktree', lambda *args, **kwargs: _result(primary, target)
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            branch='recover',
            path=None,
            base_ref=None,
            drop_source=True,
            repair_primary=True,
            expected_primary_branch=None,
        ),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Handoff task branch: task/recover'
    assert any('Target worktree:' in message for message in messages)
    assert any(
        'Primary dirty scope removed from source checkout.' in message for message in messages
    )
    assert any('Primary checkout repaired to dev.' in message for message in messages)


def test_run_reports_failure(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    messages = []
    monkeypatch.setattr(
        module,
        'handoff_primary_dirty_worktree',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('handoff failed')),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            branch=None,
            path=None,
            base_ref=None,
            drop_source=False,
            repair_primary=False,
            expected_primary_branch=None,
        ),
        current_root=primary,
    )

    assert code == 2
    assert messages == ['handoff failed']

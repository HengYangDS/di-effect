"""Tests for scripts.git.handoff_task_worktree."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.dirty_worktree_handoff import DirtyWorktreeScope
from di_effect_tooling.repo.task_worktree import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.git import handoff_task_worktree as module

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
        primary_is_dirty=False,
        primary_matches_expected=True,
    )


def _result(primary_root: Path, source_root: Path, target_root: Path):
    status = _status(primary_root)
    retirement = SimpleNamespace(
        archive_result=SimpleNamespace(archive_root=(primary_root / 'archive').resolve())
    )
    return SimpleNamespace(
        source_status=status,
        source_branch='task/source',
        source_worktree_path=source_root.resolve(),
        task_branch='task/repair',
        worktree_path=target_root.resolve(),
        bootstrap=TaskWorktreeBootstrapResult(
            task_branch='task/repair',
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
        retirement_result=retirement,
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_handoff_summary(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-source'
    target = tmp_path / 'repo-task-repair'
    messages = []
    monkeypatch.setattr(
        module,
        'handoff_dirty_task_worktree',
        lambda *args, **kwargs: _result(primary, source, target),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            source_branch='source',
            branch='repair',
            path=None,
            base_ref=None,
            drop_source=True,
            retire_source=True,
            delete=True,
            expected_primary_branch=None,
        ),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Source task branch: task/source'
    assert any('Handoff task branch: task/repair' in message for message in messages)
    assert any(
        'Source dirty scope removed from source task worktree.' in message for message in messages
    )
    assert any('Source task worktree retired after handoff.' in message for message in messages)


def test_run_reports_failure(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    messages = []
    monkeypatch.setattr(
        module,
        'handoff_dirty_task_worktree',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('handoff failed')),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            source_branch='source',
            branch=None,
            path=None,
            base_ref=None,
            drop_source=False,
            retire_source=False,
            delete=False,
            expected_primary_branch=None,
        ),
        current_root=primary,
    )

    assert code == 2
    assert messages == ['handoff failed']

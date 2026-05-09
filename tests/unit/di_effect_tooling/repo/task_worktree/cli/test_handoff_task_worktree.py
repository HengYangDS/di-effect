"""Tests for task-worktree handoff CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.cli.worktree.handoff_task as module
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.handoff.scope import DirtyWorktreeScope
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.task_worktree._support import primary_status
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _result(primary_root: Path, source_root: Path, target_root: Path) -> object:
    status = primary_status(primary_root, primary_root)
    retirement = TestNamespace(
        archive_result=TestNamespace(archive_root=(primary_root / 'archive').resolve())
    )
    return TestNamespace(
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


def test_run_emits_handoff_summary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-source'
    target = tmp_path / 'repo-task-repair'
    monkeypatch.setattr(
        module,
        'handoff_dirty_task_worktree',
        lambda *args, **kwargs: _result(primary, source, target),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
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


def test_run_reports_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    monkeypatch.setattr(
        module,
        'handoff_dirty_task_worktree',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('handoff failed')),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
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

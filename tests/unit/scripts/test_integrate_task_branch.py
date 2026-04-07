"""Tests for scripts.git.integrate_task_branch."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.task_branch_integration import TaskBranchIntegrationResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.git import integrate_task_branch as module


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


def _result(primary_root: Path, integration_root: Path) -> TaskBranchIntegrationResult:
    return TaskBranchIntegrationResult(
        source_branch='task/demo',
        integration_branch='dev',
        integration_worktree_branch='integration/dev',
        integration_worktree_path=integration_root.resolve(),
        replayed_commits=('c1', 'c2'),
        promoted_release_branch='master',
        pushed_refs=('dev', 'master'),
        primary_status=_status(primary_root),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_integration_summary(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    integration_root = tmp_path / 'repo-integration-dev'
    messages = []
    monkeypatch.setattr(
        module,
        'integrate_task_branch',
        lambda *args, **kwargs: _result(primary, integration_root),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            source_branch='demo',
            path=None,
            expected_primary_branch=None,
            promote_master=True,
            push=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Integrated task branch: task/demo'
    assert a*�ny('Integration worktree:' in message for message in messages)
    assert any('Replay commits: 2' in message for message in messages)
    assert any('Promoted release branch: master' in message for message in messages)
    assert any('Pushed refs: dev, master' in message for message in messages)
    assert any('Primary checkout remains on dev' in message for message in messages)


def test_run_reports_failure(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    messages = []
    monkeypatch.setattr(
        module,
        'integrate_task_branch',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('integration failed')),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            source_branch='demo',
            path=None,
            expected_primary_branch=None,
            promote_master=False,
            push=False,
        ),
        current_root=primary,
    )

    assert code == 2
    assert messages == ['integration failed']

"""Tests for scripts.git.recover_ide_shelf."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.collaboration_artifact_defaults import HANDOFFS_ARTIFACTS_ROOT
from di_effect_tooling.repo.ide_shelf_recovery import IdeShelfEntry
from di_effect_tooling.repo.ide_shelf_recovery import IdeShelfRecoveryResult
from di_effect_tooling.repo.task_worktree import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.git import recover_ide_shelf as module

# ============================================================================
# Helpers
# ============================================================================


def _status(primary_root: Path, current_root: Path) -> PrimaryWorktreeStatus:
    primary_is_current = primary_root == current_root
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
            branch='dev' if primary_is_current else 'task/recover',
            is_detached=False,
            is_bare=False,
            is_primary=primary_is_current,
        ),
        primary_is_current=primary_is_current,
        primary_is_dirty=primary_is_current,
        primary_matches_expected=True,
    )


def _result(primary_root: Path, target_root: Path) -> IdeShelfRecoveryResult:
    status = _status(primary_root, primary_root)
    bootstrap = TaskWorktreeBootstrapResult(
        task_branch='task/recover',
        worktree_path=target_root.resolve(),
        created=True,
        reused_existing=False,
        primary_status=status,
    )
    entry = IdeShelfEntry(
        patch_path=primary_root / '.idea' / 'shelf' / 'recover' / 'shelved.patch',
        patch_relative_path='recover/shelved.patch',
        metadata_path=primary_root / '.idea' / 'shelf' / 'recover.xml',
        metadata_relative_path='recover.xml',
        description='Recovered demo shelf',
        changed_paths=('packages/demo.py',),
    )
    return IdeShelfRecoveryResult(
        source_status=status,
        source_shelf_root=primary_root / '.idea' / 'shelf',
        target_root=target_root.resolve(),
        target_branch='task/recover',
        archive_root=target_root.resolve() / (HANDOFFS_ARTIFACTS_ROOT + '/ide_shelf') / 'r-demo',
        bootstrap=bootstrap,
        entries=(entry,),
        applied_paths=('packages/demo.py',),
        dropped_source=True,
        primary_repaired=True,
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_recovery_summary(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    target = tmp_path / 'repo-task-recover'
    messages = []
    monkeypatch.setattr(
        module, 'recover_ide_shelf', lambda *args, **kwargs: _result(primary, target)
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
    assert messages[0] == 'Created worktree: {0}'.format(target.resolve().as_posix())
    assert 'Recovery branch: task/recover' in messages
    assert 'Recovered shelf entries: 1' in messages
    assert 'Affected paths: 1' in messages
    assert any('Archived source shelf:' in message for message in messages)
    assert 'Source shelf removed from checkout.' in messages
    assert 'Primary checkout repaired to dev.' in messages


def test_run_reports_failure(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    messages = []
    monkeypatch.setattr(
        module,
        'recover_ide_shelf',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('shelf recovery failed')),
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
    assert messages == ['shelf recovery failed']

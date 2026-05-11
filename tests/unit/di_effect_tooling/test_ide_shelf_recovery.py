"""Tests for di_effect_tooling.repo.workspace.ide.shelf."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.workspace.ide.shelf as module
from di_effect_tooling.repo.artifact_defaults import HANDOFFS_ARTIFACTS_ROOT
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import WorktreeInfo

# ============================================================================
# Private Helpers
# ============================================================================


def _status(
    *,
    primary_root: Path,
    current_root: Path,
    primary_branch: str = 'dev',
    current_branch: str = 'dev',
    dirty: bool = True,
    matches: bool = True,
) -> PrimaryWorktreeStatus:
    primary_is_current = primary_root == current_root
    return PrimaryWorktreeStatus(
        current_root=current_root,
        expected_branch='dev',
        primary_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch=primary_branch,
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=WorktreeInfo(
            path=current_root,
            head='def456',
            branch=primary_branch if primary_is_current else current_branch,
            is_detached=False,
            is_bare=False,
            is_primary=primary_is_current,
        ),
        primary_is_current=primary_is_current,
        primary_is_dirty=dirty,
        primary_matches_expected=matches,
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


def _write_shelf_patch(root: Path, *, token: str = 'recover-demo') -> Path:
    shelf_dir = root / '.idea' / 'shelf' / token
    shelf_dir.mkdir(parents=True, exist_ok=True)
    patch_path = shelf_dir / 'shelved.patch'
    patch_path.write_text(
        '\n'.join(
            [
                'Index: packages/demo.py',
                'diff --git a/packages/demo.py b/packages/demo.py',
                '--- a/packages/demo.py',
                '+++ b/packages/demo.py',
                '@@ -0,0 +1 @@',
                '+print("demo")',
                '',
            ]
        ),
        encoding='utf-8',
    )
    (root / '.idea' / 'shelf' / f'{token}.xml').write_text(
        '\n'.join(
            [
                f'<changelist name="{token}">',
                f'  <option name="PATH" value="$PROJECT_DIR$/.idea/shelf/{token}/shelved.patch" />',
                '  <option name="DESCRIPTION" value="Recovered demo shelf" />',
                '</changelist>',
                '',
            ]
        ),
        encoding='utf-8',
    )
    return patch_path


# ============================================================================
# Tests
# ============================================================================


def test_collect_ide_shelf_entries_reads_metadata_and_patch_paths(tmp_path: Path) -> None:
    patch_path = _write_shelf_patch(tmp_path)

    entries = module.collect_ide_shelf_entries(tmp_path)

    assert len(entries) == 1
    entry = entries[0]
    assert entry.patch_path == patch_path.resolve()
    assert entry.patch_relative_path == 'recover-demo/shelved.patch'
    assert entry.metadata_relative_path == 'recover-demo.xml'
    assert entry.description == 'Recovered demo shelf'
    assert entry.changed_paths == ('packages/demo.py',)


def test_recover_ide_shelf_primary_bootstraps_task_worktree(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    target = tmp_path / 'repo-task-recover'
    primary.mkdir(parents=True, exist_ok=True)
    _write_shelf_patch(primary)
    status = _status(primary_root=primary, current_root=primary)
    calls = {}
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: status,
    )
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: (
            calls.setdefault('ensure', (args, kwargs)),
            _bootstrap(
                task_branch='task/recover',
                worktree_path=target,
                primary_status=status,
            ),
        )[1],
    )
    monkeypatch.setattr(module, '_worktree_has_non_shelf_changes', lambda _root: False)
    monkeypatch.setattr(
        module,
        '_git_apply_bytes',
        lambda root, payload: calls.setdefault('apply', []).append((root, payload)),
    )

    result = module.recover_ide_shelf(
        primary,
        current_root=primary,
        branch_name='recover',
    )

    assert calls['ensure'][1]['repair_primary'] is False
    assert result.target_root == target.resolve()
    assert result.target_branch == 'task/recover'
    assert result.bootstrap is not None
    assert len(calls['apply']) == 1
    assert calls['apply'][0][0] == target.resolve()
    archived_patch = (result.archive_root / 'source' / 'recover-demo' / 'shelved.patch').resolve()
    assert result.archive_root == (
        target.resolve() / (HANDOFFS_ARTIFACTS_ROOT + '/ide_shelf') / result.archive_root.name
    )
    assert module._normalize_long_path(archived_patch).is_file()  # noqa: SLF001
    assert result.applied_paths == ('packages/demo.py',)
    assert result.dropped_source is False


def test_recover_ide_shelf_can_reuse_current_task_worktree(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    current = tmp_path / 'repo-task-demo'
    primary.mkdir(parents=True, exist_ok=True)
    current.mkdir(parents=True, exist_ok=True)
    _write_shelf_patch(current)
    status = _status(
        primary_root=primary,
        current_root=current,
        current_branch='task/demo',
    )
    calls = []
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: status,
    )
    monkeypatch.setattr(module, '_worktree_has_non_shelf_changes', lambda _root: False)
    monkeypatch.setattr(
        module,
        '_git_apply_bytes',
        lambda root, payload: calls.append((root, payload)),
    )
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('ensure_task_worktree should not run')
        ),
    )

    result = module.recover_ide_shelf(
        primary,
        current_root=current,
    )

    assert result.target_root == current.resolve()
    assert result.target_branch == 'task/demo'
    assert result.bootstrap is None
    assert len(calls) == 1


def test_recover_ide_shelf_can_drop_source_and_repair_primary(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    target = tmp_path / 'repo-task-recover'
    primary.mkdir(parents=True, exist_ok=True)
    _write_shelf_patch(primary)
    status = _status(primary_root=primary, current_root=primary, matches=False)
    repaired = _status(primary_root=primary, current_root=primary, dirty=False, matches=True)
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: status,
    )
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: _bootstrap(
            task_branch='task/recover',
            worktree_path=target,
            primary_status=status,
        ),
    )
    monkeypatch.setattr(module, '_worktree_has_non_shelf_changes', lambda _root: False)
    monkeypatch.setattr(module, '_git_apply_bytes', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        module,
        'repair_primary_worktree_branch',
        lambda *_args, **_kwargs: repaired,
    )

    result = module.recover_ide_shelf(
        primary,
        current_root=primary,
        branch_name='recover',
        drop_source=True,
        repair_primary=True,
    )

    assert result.dropped_source is True
    assert result.primary_repaired is True
    assert not (primary / '.idea' / 'shelf').exists()


def test_recover_ide_shelf_rejects_dirty_target(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    current = tmp_path / 'repo-task-demo'
    primary.mkdir(parents=True, exist_ok=True)
    current.mkdir(parents=True, exist_ok=True)
    _write_shelf_patch(current)
    status = _status(
        primary_root=primary,
        current_root=current,
        current_branch='task/demo',
    )
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: status,
    )
    monkeypatch.setattr(module, '_worktree_has_non_shelf_changes', lambda _root: True)

    try:
        module.recover_ide_shelf(primary, current_root=current)
    except RuntimeError as exc:
        assert 'dirty worktree' in str(exc)
    else:
        raise AssertionError('Expected IDE shelf recovery to reject a dirty target worktree.')


def test_recover_ide_shelf_requires_drop_source_for_repair(tmp_path: Path) -> None:
    try:
        module.recover_ide_shelf(
            tmp_path,
            current_root=tmp_path,
            repair_primary=True,
        )
    except RuntimeError as exc:
        assert 'drop_source=True' in str(exc)
    else:
        raise AssertionError('Expected repair_primary to require drop_source.')

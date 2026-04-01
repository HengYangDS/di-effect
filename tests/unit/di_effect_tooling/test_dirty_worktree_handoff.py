"""Tests for di_effect_tooling.repo.dirty_worktree_handoff."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from datetime import datetime
from datetime import timezone
from pathlib import Path

import di_effect_tooling.repo.dirty_worktree_handoff as module
from di_effect_tooling.repo.task_worktree import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo

# ============================================================================
# Helpers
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


# ============================================================================
# Tests
# ============================================================================


def test_collect_dirty_worktree_scope_combines_tracked_and_untracked(
    monkeypatch, tmp_path: Path
) -> None:
    payloads = {
        ('diff', '--binary', '--cached', '--'): 'stage-patch',
        ('diff', '--binary', '--'): 'work-patch',
        ('diff', '--name-only', '--find-renames', '--cached', '--'): 'a.py\nb.py\n',
        ('diff', '--name-only', '--find-renames', '--'): 'b.py\nc.py\n',
        ('ls-files', '--others', '--exclude-standard', '--'): 'notes.txt\n',
    }
    monkeypatch.setattr(
        module,
        '_git_text',
        lambda _root, args: payloads[tuple(args)],
    )

    result = module.collect_dirty_worktree_scope(tmp_path)

    assert result.staged_patch == 'stage-patch'
    assert result.unstaged_patch == 'work-patch'
    assert result.tracked_paths == ('a.py', 'b.py', 'c.py')
    assert result.untracked_paths == ('notes.txt',)
    assert result.has_changes is True


def test_handoff_primary_dirty_worktree_transfers_scope(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    target = tmp_path / 'repo-task-demo'
    status = _status(primary_root=primary, current_root=primary)
    scope = module.DirtyWorktreeScope(
        staged_patch='stage',
        unstaged_patch='work',
        tracked_paths=('packages/demo.py',),
        untracked_paths=('notes.txt',),
    )
    calls = {}
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: status,
    )
    monkeypatch.setattr(module, 'collect_dirty_worktree_scope', lambda _root: scope)
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: (
            calls.setdefault('ensure', (args, kwargs)),
            _bootstrap(
                task_branch='task/demo',
                worktree_path=target,
                primary_status=status,
            ),
        )[1],
    )
    monkeypatch.setattr(module, 'git_is_dirty', lambda _root: False)
    monkeypatch.setattr(
        module,
        '_apply_scope_to_worktree',
        lambda **kwargs: calls.setdefault('apply', kwargs),
    )

    result = module.handoff_primary_dirty_worktree(
        primary,
        current_root=primary,
        branch_name='demo',
    )

    assert result.task_branch == 'task/demo'
    assert result.worktree_path == target.resolve()
    assert result.dropped_from_source is False
    assert result.primary_repaired is False
    assert calls['ensure'][1]['repair_primary'] is False
    assert calls['apply']['source_root'] == primary
    assert calls['apply']['target_root'] == target.resolve()
    assert calls['apply']['scope'] == scope


def test_handoff_primary_dirty_worktree_can_drop_source_and_repair(
    monkeypatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    target = tmp_path / 'repo-task-demo'
    status = _status(
        primary_root=primary,
        current_root=primary,
        primary_branch='task/bad',
        matches=False,
    )
    repaired = _status(primary_root=primary, current_root=primary, dirty=False, matches=True)
    scope = module.DirtyWorktreeScope(
        staged_patch='stage',
        unstaged_patch='',
        tracked_paths=('packages/demo.py',),
        untracked_paths=(),
    )
    calls = {}
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: status,
    )
    monkeypatch.setattr(module, 'collect_dirty_worktree_scope', lambda _root: scope)
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: _bootstrap(
            task_branch='task/recover',
            worktree_path=target,
            primary_status=status,
        ),
    )
    monkeypatch.setattr(module, 'git_is_dirty', lambda _root: False)
    monkeypatch.setattr(module, '_apply_scope_to_worktree', lambda **_kwargs: None)
    monkeypatch.setattr(
        module,
        '_drop_scope_from_checkout',
        lambda root, scope: calls.setdefault('drop', (root, scope)),
    )
    monkeypatch.setattr(
        module,
        'repair_primary_worktree_branch',
        lambda *_args, **_kwargs: repaired,
    )

    result = module.handoff_primary_dirty_worktree(
        primary,
        current_root=primary,
        branch_name='recover',
        drop_source=True,
        repair_primary=True,
    )

    assert calls['drop'] == (primary, scope)
    assert result.dropped_from_source is True
    assert result.primary_repaired is True


def test_handoff_primary_dirty_worktree_rejects_dirty_target(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    target = tmp_path / 'repo-task-demo'
    status = _status(primary_root=primary, current_root=primary)
    scope = module.DirtyWorktreeScope(
        staged_patch='stage',
        unstaged_patch='',
        tracked_paths=('packages/demo.py',),
        untracked_paths=(),
    )
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: status,
    )
    monkeypatch.setattr(module, 'collect_dirty_worktree_scope', lambda _root: scope)
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: _bootstrap(
            task_branch='task/recover',
            worktree_path=target,
            primary_status=status,
        ),
    )
    monkeypatch.setattr(module, 'git_is_dirty', lambda _root: True)

    try:
        module.handoff_primary_dirty_worktree(
            primary,
            current_root=primary,
            branch_name='recover',
        )
    except RuntimeError as exc:
        assert 'dirty task worktree' in str(exc)
    else:
        raise AssertionError('Expected handoff to reject a dirty target worktree.')


def test_handoff_primary_dirty_worktree_requires_drop_source_for_repair(tmp_path: Path) -> None:
    try:
        module.handoff_primary_dirty_worktree(
            tmp_path,
            current_root=tmp_path,
            repair_primary=True,
        )
    except RuntimeError as exc:
        assert 'drop_source=True' in str(exc)
    else:
        raise AssertionError('Expected repair_primary to require drop_source.')


def test_handoff_dirty_task_worktree_transfers_scope_and_can_retire_source(
    monkeypatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-source'
    target = tmp_path / 'repo-task-target'
    status = _status(primary_root=primary, current_root=primary)
    scope = module.DirtyWorktreeScope(
        staged_patch='stage',
        unstaged_patch='work',
        tracked_paths=('packages/demo.py',),
        untracked_paths=('notes.txt',),
    )
    retirement = object()
    calls = {}
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: status,
    )
    monkeypatch.setattr(module, '_find_task_worktree', lambda *_args, **_kwargs: source.resolve())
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
    monkeypatch.setattr(module, 'git_is_dirty', lambda _root: False)
    monkeypatch.setattr(
        module,
        '_apply_scope_to_worktree',
        lambda **kwargs: calls.setdefault('apply', kwargs),
    )
    monkeypatch.setattr(
        module,
        '_drop_scope_from_checkout',
        lambda root, scope: calls.setdefault('drop', (root, scope)),
    )
    monkeypatch.setattr(module, '_branch_is_landed_in_primary', lambda *_args, **_kwargs: True)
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
    monkeypatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-source'
    target = tmp_path / 'repo-task-target'
    status = _status(primary_root=primary, current_root=primary)
    scope = module.DirtyWorktreeScope(
        staged_patch='stage',
        unstaged_patch='',
        tracked_paths=('packages/demo.py',),
        untracked_paths=(),
    )
    calls = {}
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: status,
    )
    monkeypatch.setattr(module, '_find_task_worktree', lambda *_args, **_kwargs: source.resolve())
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
    monkeypatch.setattr(module, 'git_is_dirty', lambda _root: False)
    monkeypatch.setattr(
        module,
        '_apply_scope_to_worktree',
        lambda **kwargs: calls.setdefault('apply', kwargs),
    )
    monkeypatch.setattr(
        module,
        '_drop_scope_from_checkout',
        lambda root, scope: calls.setdefault('drop', (root, scope)),
    )
    monkeypatch.setattr(module, '_branch_is_landed_in_primary', lambda *_args, **_kwargs: False)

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


def test_resolve_task_worktree_handoff_branch_collapses_existing_handoff_suffixes(
    monkeypatch,
) -> None:
    class _FixedDateTime:
        @staticmethod
        def now(_tz):
            return datetime(2026, 4, 1, 15, 1, 2, tzinfo=timezone.utc)

    monkeypatch.setattr(module, 'datetime', _FixedDateTime)

    result = module._resolve_task_worktree_handoff_branch(  # noqa: SLF001
        source_branch='task/demo-handoff-20260401-140000-handoff-20260401-141500',
        requested=None,
    )

    assert result == 'task/demo-handoff-20260401-150102'


def test_git_apply_streams_patch_bytes(monkeypatch, tmp_path: Path) -> None:
    calls = {}

    def _fake_run(*args, **kwargs):
        calls['args'] = args
        calls['kwargs'] = kwargs
        return subprocess.CompletedProcess(args=args[0], returncode=0, stdout=b'', stderr=b'')

    monkeypatch.setattr(module.subprocess, 'run', _fake_run)

    module._git_apply(tmp_path, 'alpha\nbeta\n')

    assert Path(calls['args'][0][0]).name.lower().startswith('git')
    assert calls['args'][0][1:] == [
        'apply',
        '--3way',
        '--allow-empty',
        '--whitespace=nowarn',
        '-',
    ]
    assert calls['kwargs']['cwd'] == str(tmp_path)
    assert calls['kwargs']['input'] == b'alpha\nbeta\n'
    assert calls['kwargs']['stdout'] is subprocess.PIPE
    assert calls['kwargs']['stderr'] is subprocess.PIPE

"""Tests for scripts.git.retire_landed_task_worktrees."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.dirty_worktree_handoff import DirtyWorktreeScope
from di_effect_tooling.repo.task_branch_archive import ArchivedTaskBranchRef
from di_effect_tooling.repo.task_branch_archive import TaskBranchRefArchiveBatchResult
from di_effect_tooling.repo.task_closeout import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_worktree_retirement import TaskWorktreeRetirementResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.git import retire_landed_task_worktrees as module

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


def _entry(
    branch_name: str, *, worktree_path: Path, worktree_dirty: bool, classification: str
) -> TaskCloseoutAuditEntry:
    return TaskCloseoutAuditEntry(
        branch_name=branch_name,
        branch_head='deadbeef',
        has_active_worktree=True,
        worktree_path=worktree_path.resolve(),
        worktree_dirty=worktree_dirty,
        landed_in_primary=True,
        classification=classification,
        branch_to_primary_unique_count=0,
        primary_to_branch_unique_count=0,
        reason_codes=(),
        recommended_command='retire',
        task_id='demo',
        execution_id='exec-1',
        execution_task_branch=branch_name,
        execution_disposition='active',
    )


def _archive_batch(
    primary_root: Path, archive_root: Path, *, deleted: bool
) -> TaskBranchRefArchiveBatchResult:
    return TaskBranchRefArchiveBatchResult(
        primary_status=_status(primary_root),
        archive_root=archive_root.resolve(),
        archived_refs=(
            ArchivedTaskBranchRef(
                branch_name='task/demo',
                branch_head='deadbeef',
                archive_dir=(archive_root / 'task-demo').resolve(),
                bundle_path=(archive_root / 'task-demo' / 'task-demo.bundle').resolve(),
                remote_refs_at_head=(),
                branch_to_primary_unique_count=1,
                primary_to_branch_unique_count=0,
                deleted=deleted,
            ),
        ),
    )


def _result(primary_root: Path, task_root: Path, archive_root: Path, *, dirty: bool):
    return SimpleNamespace(
        source_entry=_entry(
            'task/demo',
            worktree_path=task_root,
            worktree_dirty=dirty,
            classification=('active_local_state' if dirty else 'ready_to_retire'),
        ),
        retirement_result=TaskWorktreeRetirementResult(
            branch_name='task/demo',
            worktree_path=task_root.resolve(),
            archive_result=_archive_batch(primary_root, archive_root, deleted=True),
        ),
        preserved_branch=('task/demo-handoff-20260407-120000' if dirty else ''),
        preserved_worktree_path=((archive_root / 'task-demo-handoff').resolve() if dirty else None),
        bootstrap=None,
        scope=(
            DirtyWorktreeScope(
                staged_patch='stage',
                unstaged_patch='work',
                tracked_paths=('packages/demo.py',),
                untracked_paths=('notes.txt',),
            )
            if dirty
            else None
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_clean_retirement_summary(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    task_root = tmp_path / 'repo-task-demo'
    archive_root = tmp_path / 'archive'
    messages = []
    monkeypatch.setattr(
        module,
        'retire_landed_task_worktree',
        lambda *args, **kwargs: _result(primary, task_root, archive_root, dirty=False),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(branch_names=['demo'], expected_primary_branch=None, delete=True),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Retired landed task branch: task/demo'
    assert any('Removed worktree:' in message for message in messages)
    assert not any('Preserved local state branch:' in message for message in messages)
    assert any('Archive root:' in message for message in messages)
    assert any('Deleted local refs: task/demo' in message for message in messages)
    assert any('Primary checkout remains on dev' in message for message in messages)


def test_run_emits_preserved_local_state_summary(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    task_root = tmp_path / 'repo-task-demo'
    archive_root = tmp_path / 'archive'
    messages = []
    monkeypatch.setattr(
        module,
        'retire_landed_task_worktree',
        lambda *args, **kwargs: _result(primary, task_root, archive_root, dirty=True),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(branch_names=['demo'], expected_primary_branch=None, delete=True),
        current_root=primary,
    )

    assert code == 0
    assert any(
        'Preserved local state branch: task/demo-handoff-20260407-120000' in message
        for message in messages
    )
    assert any(
        'Transferred scope: 1 tracked path(s), 1 untracked path(s).' in message
        for message in messages
    )


def test_run_reports_failure(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    messages = []
    monkeypatch.setattr(
        module,
        'retire_landed_task_worktree',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('retirement failed')),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(branch_names=['demo'], expected_primary_branch=None, delete=False),
        current_root=primary,
    )

    assert code == 2
    assert messages == ['retirement failed']


<<<<<<< HEAD

||||||| cdf0a5b61
def test_run_applies_cli_options_before_dispatch(monkeypatch, tmp_path: Path) -> None:
=======
>>>>>>> dev
def test_run_prepares_cli_args_before_dispatch(monkeypatch, tmp_path: Path) -> None:
    calls = {}
    ctx = object()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['cli_kwargs'] = kwargs
        return SimpleNamespace(
            branch_names=kwargs['branch_names'],
            expected_primary_branch=kwargs['expected_primary_branch'],
            delete=kwargs['delete'],
        )

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args, *, current_root):
        calls['run'] = (args, current_root)
        return 17

    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        branch_names=['demo'],
        expected_primary_branch='dev',
        delete=True,
        config_path='config.toml',
        config_section='tools.retire_landed',
        log_json=True,
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['run'][0].branch_names == ['demo']
    assert calls['run'][0].expected_primary_branch == 'dev'
    assert calls['run'][0].delete is True
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.retire_landed'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__)
    assert calls['run'][1] == tmp_path

def test_main_delegates_to_run_app(monkeypatch) -> None:
    monkeypatch.setattr(module, 'run_app', lambda app: 9)

    assert module.main() == 9

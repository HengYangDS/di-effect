"""Tests for scripts.git.closeout_task_branch."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.task_branch_archive import ArchivedTaskBranchRef
from di_effect_tooling.repo.task_branch_archive import TaskBranchRefArchiveBatchResult
from di_effect_tooling.repo.task_branch_integration import TaskBranchIntegrationResult
from di_effect_tooling.repo.task_closeout import TaskBranchCloseoutResult
from di_effect_tooling.repo.task_worktree_retirement import TaskWorktreeRetirementResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.git import closeout_task_branch as module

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


def _archive_batch(
    primary_root: Path,
    archive_root: Path,
    *,
    deleted: bool,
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


def _integration_result(primary_root: Path, integration_root: Path) -> TaskBranchIntegrationResult:
    return TaskBranchIntegrationResult(
        source_branch='task/demo',
        integration_branch='dev',
        integration_worktree_branch='integration/dev',
        integration_worktree_path=integration_root.resolve(),
        replayed_commits=('c1', 'c2'),
        promoted_release_branch='master',
        pushed_refs=(),
        primary_status=_status(primary_root),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_integration_and_retirement_summary(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    integration_root = tmp_path / 'repo-integration-dev'
    task_root = tmp_path / 'repo-task-demo'
    archive_root = tmp_path / 'archive'
    messages = []
    monkeypatch.setattr(
        module,
        'closeout_task_branch',
        lambda *args, **kwargs: TaskBranchCloseoutResult(
            branch_name='task/demo',
            integration_result=_integration_result(primary, integration_root),
            retirement_result=TaskWorktreeRetirementResult(
                branch_name='task/demo',
                worktree_path=task_root.resolve(),
                archive_result=_archive_batch(primary, archive_root, deleted=True),
            ),
            archive_result=None,
            primary_status=_status(primary),
        ),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            source_branch='demo',
            path=None,
            archive_root=None,
            expected_primary_branch=None,
            promote_master=True,
            delete=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Closed out task branch: task/demo'
    assert any('Integrated via ' in message for message in messages)
    assert any('replayed 2 commit(s).' in message for message in messages)
    assert any('Promoted release branch: master' in message for message in messages)
    assert any('Removed worktree:' in message for message in messages)
    assert any('Archive root:' in message for message in messages)
    assert any('Archived task refs: 1' in message for message in messages)
    assert any('Deleted local refs: task/demo' in message for message in messages)
    assert any('Primary checkout remains on dev' in message for message in messages)


def test_run_emits_ref_only_summary_when_no_task_worktree_exists(
    monkeypatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    archive_root = tmp_path / 'archive'
    messages = []
    monkeypatch.setattr(
        module,
        'closeout_task_branch',
        lambda *args, **kwargs: TaskBranchCloseoutResult(
            branch_name='task/demo',
            integration_result=None,
            retirement_result=None,
            archive_result=_archive_batch(primary, archive_root, deleted=False),
            primary_status=_status(primary),
        ),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            source_branch='demo',
            path=None,
            archive_root=None,
            expected_primary_branch=None,
            promote_master=False,
            delete=False,
        ),
        current_root=primary,
    )

    assert code == 0
    assert any(
        'Integration step: skipped; task branch already landed in dev.' in message
        for message in messages
    )
    assert any(
        'Ref-only closeout: no active task worktree was present.' in message for message in messages
    )
    assert any('Archive root:' in message for message in messages)
    assert any('Archived task refs: 1' in message for message in messages)
    assert not any('Deleted local refs:' in message for message in messages)


def test_run_reports_failure(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    messages = []
    monkeypatch.setattr(
        module,
        'closeout_task_branch',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('closeout failed')),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            source_branch='demo',
            path=None,
            archive_root=None,
            expected_primary_branch=None,
            promote_master=False,
            delete=False,
        ),
        current_root=primary,
    )

    assert code == 2
    assert messages == ['closeout failed']


def test_run_resolves_relative_paths_and_expected_branch(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    calls = {}

    def _fake_closeout_task_branch(*args, **kwargs):
        calls['args'] = args
        calls['kwargs'] = kwargs
        return TaskBranchCloseoutResult(
            branch_name='task/demo',
            integration_result=None,
            retirement_result=None,
            archive_result=_archive_batch(primary, tmp_path / 'archive', deleted=False),
            primary_status=_status(primary),
        )

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(module, 'closeout_task_branch', _fake_closeout_task_branch)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            source_branch='demo',
            path='repo-integration-dev',
            archive_root='archive-root',
            expected_primary_branch=' dev ',
            promote_master=True,
            delete=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert calls['args'] == (primary,)
    assert calls['kwargs']['target_path'] == (tmp_path / 'repo-integration-dev').resolve()
    assert calls['kwargs']['archive_root'] == (tmp_path / 'archive-root').resolve()
    assert calls['kwargs']['expected_primary_branch'] == 'dev'
    assert calls['kwargs']['promote_release'] is True
    assert calls['kwargs']['delete'] is True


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
            source_branch=kwargs['source_branch'],
            path=kwargs['path'],
            archive_root=kwargs['archive_root'],
            expected_primary_branch=kwargs['expected_primary_branch'],
            promote_master=kwargs['promote_master'],
            delete=kwargs['delete'],
        )

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args, *, current_root):
        calls['run'] = (args, current_root)
        return 19

    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        source_branch='demo',
        path='integration-root',
        archive_root='archive-root',
        expected_primary_branch='dev',
        promote_master=True,
        delete=True,
        config_path='config.toml',
        config_section='tools.closeout',
        log_json=True,
    )

    assert code == 19
    assert calls['ctx'] is ctx
    assert calls['run'][0].source_branch == 'demo'
    assert calls['run'][0].path == 'integration-root'
    assert calls['run'][0].archive_root == 'archive-root'
    assert calls['run'][0].expected_primary_branch == 'dev'
    assert calls['run'][0].promote_master is True
    assert calls['run'][0].delete is True
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.closeout'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__)
    assert calls['run'][1] == tmp_path

def test_main_delegates_to_run_app(monkeypatch) -> None:
    monkeypatch.setattr(module, 'run_app', lambda app: 9)

    assert module.main() == 9

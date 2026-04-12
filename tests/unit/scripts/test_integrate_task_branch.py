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


def _result(
    primary_root: Path,
    integration_root: Path,
    *,
    promoted_release_branch='master',
    pushed_refs=('dev', 'master'),
) -> TaskBranchIntegrationResult:
    return TaskBranchIntegrationResult(
        source_branch='task/demo',
        integration_branch='dev',
        integration_worktree_branch='integration/dev',
        integration_worktree_path=integration_root.resolve(),
        replayed_commits=('c1', 'c2'),
        promoted_release_branch=promoted_release_branch,
        pushed_refs=pushed_refs,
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
    assert any('Integration worktree:' in message for message in messages)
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


def test_run_omits_optional_summary_lines(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    integration_root = tmp_path / 'repo-integration-dev'
    messages = []
    monkeypatch.setattr(
        module,
        'integrate_task_branch',
        lambda *args, **kwargs: _result(
            primary,
            integration_root,
            promoted_release_branch=None,
            pushed_refs=(),
        ),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            source_branch='demo',
            path=None,
            expected_primary_branch='dev',
            promote_master=False,
            push=False,
        ),
        current_root=primary,
    )

    assert code == 0
    assert not any('Promoted release branch:' in message for message in messages)
    assert not any('Pushed refs:' in message for message in messages)


def test_run_resolves_relative_path_and_trims_branch(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    calls = {}

    def _fake_integrate_task_branch(*args, **kwargs):
        calls['args'] = args
        calls['kwargs'] = kwargs
        return _result(primary, tmp_path / 'repo-integration-dev')

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(module, 'integrate_task_branch', _fake_integrate_task_branch)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            source_branch='demo',
            path='repo-integration-dev',
            expected_primary_branch=' dev ',
            promote_master=False,
            push=False,
        ),
        current_root=primary,
    )

    assert code == 0
    assert calls['args'] == (primary,)
    assert calls['kwargs']['target_path'] == (tmp_path / 'repo-integration-dev').resolve()
    assert calls['kwargs']['expected_primary_branch'] == 'dev'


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
            expected_primary_branch=kwargs['expected_primary_branch'],
            promote_master=kwargs['promote_master'],
            push=kwargs['push'],
        )

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args, *, current_root):
        calls['run'] = (args, current_root)
        return 17

    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        source_branch='demo',
        path='target',
        expected_primary_branch='dev',
        promote_master=True,
        push=True,
        config_path='config.toml',
        config_section='tools.integration',
        log_json=True,
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['run'][0].source_branch == 'demo'
    assert calls['run'][0].path == 'target'
    assert calls['run'][0].expected_primary_branch == 'dev'
    assert calls['run'][0].promote_master is True
    assert calls['run'][0].push is True
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.integration'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__)
    assert calls['run'][1] == tmp_path

def test_main_delegates_to_run_app(monkeypatch) -> None:
    monkeypatch.setattr(module, 'run_app', lambda app: 9)

    assert module.main() == 9

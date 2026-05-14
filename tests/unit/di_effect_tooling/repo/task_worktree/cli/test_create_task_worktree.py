"""Tests for task-worktree creation CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.cli.worktree.create as module
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.post_create.control import TaskWorktreePostCreateResult
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import WorktreeInfo
from tests._namespace import TestNamespace
from tests._tooling_reporting_support import capture_emit_lines
from tests._tooling_reporting_support import silence_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _bootstrap_result(
    *,
    primary_root: Path,
    current_root: Path,
    worktree_path: Path,
    created: bool,
    reused_existing: bool,
) -> TaskWorktreeBootstrapResult:
    status = PrimaryWorktreeStatus(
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
            branch='dev' if primary_root == current_root else 'task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=(primary_root == current_root),
        ),
        primary_is_current=(primary_root == current_root),
        primary_is_dirty=False,
        primary_matches_expected=True,
    )
    return TaskWorktreeBootstrapResult(
        task_branch='task/demo',
        worktree_path=worktree_path.resolve(),
        created=created,
        reused_existing=reused_existing,
        primary_status=status,
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_uses_shared_task_worktree_bootstrap(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'di-effect'
    created = tmp_path / 'di-effect-task-demo'
    primary.mkdir(parents=True, exist_ok=True)
    calls = []
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: (
            calls.append((args, kwargs))
            or _bootstrap_result(
                primary_root=primary,
                current_root=primary,
                worktree_path=created,
                created=True,
                reused_existing=False,
            )
        ),
    )
    monkeypatch.setattr(
        module,
        'run_post_create_actions',
        lambda *args, **kwargs: (
            calls.append(('post_create', args, kwargs))
            or TaskWorktreePostCreateResult(
                control_plane_initialized=True,
                project_mcp_synced=False,
                ide_template_applied=False,
                pycharm_launched=False,
                launcher=None,
            )
        ),
    )
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(branch='demo', path=str(created), base_ref='origin/dev'),
        current_root=primary,
    )

    assert code == 0
    assert len(calls) == 2
    args, kwargs = calls[0]
    assert args == (primary,)
    assert kwargs == {
        'branch_name': 'task/demo',
        'target_path': created.resolve(),
        'base_ref': 'origin/dev',
    }
    assert calls[1] == (
        'post_create',
        (created.resolve(),),
        {
            'ide_apply': False,
            'mcp_sync_local_clients': False,
            'mcp_ensure_venv': False,
            'open_pycharm': False,
            'pycharm_launcher': None,
        },
    )


def test_run_reports_reused_worktree(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-task-demo'
    primary.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: _bootstrap_result(
            primary_root=primary,
            current_root=primary,
            worktree_path=linked,
            created=False,
            reused_existing=True,
        ),
    )
    monkeypatch.setattr(
        module,
        'run_post_create_actions',
        lambda *args, **kwargs: TaskWorktreePostCreateResult(
            control_plane_initialized=True,
            project_mcp_synced=False,
            ide_template_applied=False,
            pycharm_launched=False,
            launcher=None,
        ),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(branch='demo', path=None, base_ref=None),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == f'Reused worktree: {linked.resolve().as_posix()}'


def test_run_emits_post_create_messages(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    created = tmp_path / 'di-effect-task-demo'
    primary.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: _bootstrap_result(
            primary_root=primary,
            current_root=primary,
            worktree_path=created,
            created=True,
            reused_existing=False,
        ),
    )
    monkeypatch.setattr(
        module,
        'run_post_create_actions',
        lambda *args, **kwargs: TaskWorktreePostCreateResult(
            control_plane_initialized=True,
            project_mcp_synced=True,
            ide_template_applied=True,
            pycharm_launched=True,
            launcher='pycharm64.exe',
        ),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            branch='demo',
            path=str(created),
            base_ref=None,
            ide_apply=True,
            mcp_sync_local_clients=True,
            open_pycharm=True,
            pycharm_launcher='custom-pycharm',
        ),
        current_root=primary,
    )

    assert code == 0
    assert f'Initialized control-plane runtime for {created.resolve().as_posix()}' in messages
    assert f'Synced project-local MCP configs for {created.resolve().as_posix()}' in messages
    assert (
        'Applied PyCharm template in {}'.format((created.resolve() / '.idea').as_posix())
        in messages
    )
    assert f'Opened PyCharm for {created.resolve().as_posix()}' in messages


def test_run_returns_error_when_post_create_actions_fail(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'di-effect'
    created = tmp_path / 'di-effect-task-demo'
    primary.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: _bootstrap_result(
            primary_root=primary,
            current_root=primary,
            worktree_path=created,
            created=True,
            reused_existing=False,
        ),
    )
    monkeypatch.setattr(
        module,
        'run_post_create_actions',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            RuntimeError('Requested PyCharm launcher was not found')
        ),
    )
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            branch='demo',
            path=str(created),
            base_ref=None,
            ide_apply=False,
            open_pycharm=True,
            pycharm_launcher='missing',
        ),
        current_root=primary,
    )

    assert code == 1
    marker = load_json_mapping(
        created.resolve() / 'var' / 'tools' / 'control_plane' / 'MUTATION_DISABLED.json'
    )
    assert marker['mutation_disabled'] is True
    assert marker['reason'] == 'Requested PyCharm launcher was not found'
    assert marker['task_branch'] == 'task/demo'
    assert marker['recovery_command'] == module._CONTROL_PLANE_INIT_COMMAND  # noqa: SLF001


def test_run_prepares_cli_args_before_dispatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    ctx = object()

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['cli_kwargs'] = kwargs
        return TestNamespace(
            branch=kwargs['branch'],
            path=kwargs['path'],
            base_ref=kwargs['base_ref'],
            ide_apply=kwargs['ide_apply'],
            mcp_sync_local_clients=kwargs['mcp_sync_local_clients'],
            mcp_ensure_venv=kwargs['mcp_ensure_venv'],
            open_pycharm=kwargs['open_pycharm'],
            pycharm_launcher=kwargs['pycharm_launcher'],
        )

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args: object, *, current_root: object) -> int:
        calls['run'] = (args, current_root)
        return 17

    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        branch='demo',
        path='repo-task-demo',
        base_ref='origin/dev',
        ide_apply=True,
        mcp_sync_local_clients=True,
        mcp_ensure_venv=True,
        open_pycharm=True,
        pycharm_launcher='pycharm',
        config_path='config.toml',
        config_section='tools.worktree',
        log_json=True,
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.worktree'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__).resolve()
    assert calls['run'][0].branch == 'demo'
    assert calls['run'][0].mcp_sync_local_clients is True
    assert calls['run'][0].mcp_ensure_venv is True
    assert calls['run'][0].path == 'repo-task-demo'
    assert calls['run'][1] == tmp_path

"""Tests for agent CLI composition and context helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from typer.testing import CliRunner

import di_effect_cli.agents.cli as cli_mod
import di_effect_cli.agents.cli_commit_commands as commit_cli_mod
import di_effect_cli.agents.cli_context as cli_context_mod
import di_effect_cli.agents.cli_root_commands as root_cli_mod
import di_effect_cli.agents.cli_task_commands as task_cli_mod
from di_effect_stdlib.config.loaders.files import write_toml_mapping

# ============================================================================
# Fixtures
# ============================================================================

runner = CliRunner()

# ============================================================================
# Tests
# ============================================================================


def test_ctx_args_without_agent() -> None:
    """ctx_args returns a namespace even when the context has no shared agent."""
    ctx = SimpleNamespace(obj=None)

    args = cli_context_mod.ctx_args(ctx, task_id='task-1')

    assert not hasattr(args, 'agent')
    assert args.task_id == 'task-1'


def test_ctx_args_with_agent() -> None:
    """ctx_args injects the shared agent from the Typer context."""
    ctx = SimpleNamespace(obj=SimpleNamespace(agent='bot-1'))

    args = cli_context_mod.ctx_args(ctx, status='next')

    assert args.agent == 'bot-1'
    assert args.status == 'next'


def test_build_app_registers_task_group() -> None:
    """build_app wires the root and task command groups into one Typer app."""
    app = cli_mod.build_app()

    result = runner.invoke(app, ['--help'])

    assert result.exit_code == 0
    assert 'Agent coordination CLI' in result.output
    assert 'task' in result.output


def test_build_app_callback_prepares_cli_args_and_sets_agent(monkeypatch) -> None:
    """build_app callback uses the command kernel before delegating commands."""
    calls = {}

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace()

    monkeypatch.setattr(cli_mod, 'prepare_cli_args', _fake_prepare_cli_args)
    app = cli_mod.build_app()

    with patch.object(root_cli_mod, 'run_status', return_value=0) as mock:
        result = runner.invoke(app, ['--agent', 'bot-1', 'status'])

    assert result.exit_code == 0
    assert calls['prepare_kwargs'] == {
        'config_path': None,
        'config_section': None,
        'log_json': False,
        'script_path': Path(cli_mod.__file__),
    }
    assert getattr(calls['ctx'].obj, 'agent', None) == 'bot-1'


def test_looks_like_checkout_root_accepts_repo_shape(tmp_path: Path) -> None:
    (tmp_path / '.git').mkdir()
    (tmp_path / 'packages').mkdir()
    (tmp_path / '.config' / 'tooling').mkdir(parents=True)
    write_toml_mapping(tmp_path / 'pyproject.toml', {'project': {'name': 'di-effect'}})

    assert cli_mod._looks_like_checkout_root(tmp_path) is True  # noqa: SLF001


def test_route_current_checkout_returns_none_when_module_matches_repo(tmp_path: Path) -> None:
    assert cli_mod._route_current_checkout(tmp_path, tmp_path) is None  # noqa: SLF001


def test_route_current_checkout_reexecutes_other_checkout(monkeypatch, tmp_path: Path) -> None:
    repo_root = tmp_path / 'task'
    repo_root.mkdir()
    module_root = tmp_path / 'primary'
    module_root.mkdir()
    monkeypatch.delenv(cli_mod._ACTIVE_ROOT_ENV, raising=False)  # noqa: SLF001
    monkeypatch.setattr(cli_mod, '_run_current_checkout_module', lambda root: 17)

    assert cli_mod._route_current_checkout(repo_root, module_root) == 17  # noqa: SLF001


def test_route_current_checkout_raises_when_reexec_does_not_switch(
    monkeypatch,
    tmp_path: Path,
) -> None:
    repo_root = tmp_path / 'task'
    repo_root.mkdir()
    module_root = tmp_path / 'primary'
    module_root.mkdir()
    monkeypatch.setenv(cli_mod._ACTIVE_ROOT_ENV, str(repo_root))  # noqa: SLF001

    with patch.object(cli_mod, '_run_current_checkout_module') as mock, patch.object(
        cli_mod, 'run_app'
    ) as run_app_mock:
        try:
            cli_mod._route_current_checkout(repo_root, module_root)  # noqa: SLF001
        except SystemExit as exc:
            assert 'Unable to activate current checkout' in str(exc)
        else:
            raise AssertionError('Expected SystemExit')

    assert not mock.called
    assert not run_app_mock.called


def test_run_current_checkout_module_uses_repo_pythonpath(monkeypatch, tmp_path: Path) -> None:
    repo_root = tmp_path / 'task'
    repo_root.mkdir()
    captured = {}
    monkeypatch.setattr(cli_mod, 'build_pythonpath', lambda root: 'BASE')
    monkeypatch.setattr(cli_mod.sys, 'argv', ['di_effect_cli.agents.cli', 'project', '--apply'])

    def _capture_call(command, env, cwd):  # noqa: ANN001
        captured['command'] = list(command)
        captured['env'] = dict(env)
        captured['cwd'] = cwd
        return 0

    monkeypatch.setattr(cli_mod.subprocess, 'call', _capture_call)

    assert cli_mod._run_current_checkout_module(repo_root) == 0  # noqa: SLF001
    assert captured['command'] == [
        sys.executable,
        '-m',
        'di_effect_cli.agents.cli',
        'project',
        '--apply',
    ]
    assert captured['env']['PYTHONPATH'] == 'BASE'
    assert captured['env'][cli_mod._ACTIVE_ROOT_ENV] == str(repo_root)  # noqa: SLF001
    assert captured['cwd'] == str(Path.cwd())


def test_app_status_command_delegates_to_root_registration() -> None:
    """Status delegates through cli_root_commands wiring."""
    with patch.object(root_cli_mod, 'run_status', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['status'])

    assert mock.called
    assert result.exit_code == 0


def test_app_status_command_passes_json_flags() -> None:
    """Status forwards machine-readable output flags through root wiring."""
    captured = {}

    def _capture(args: SimpleNamespace) -> int:
        captured['args'] = args
        return 0

    with patch.object(root_cli_mod, 'run_status', side_effect=_capture) as mock:
        result = runner.invoke(cli_mod.app, ['status', '--json-lines'])

    assert mock.called
    assert result.exit_code == 0
    args = captured['args']
    assert args.json_lines is True
    assert args.json is False


def test_app_project_command_delegates_to_root_registration() -> None:
    """Project delegates through cli_root_commands wiring."""
    captured = {}

    def _capture(args: SimpleNamespace) -> int:
        captured['args'] = args
        return 0

    with patch.object(root_cli_mod, 'run_project', side_effect=_capture) as mock:
        result = runner.invoke(cli_mod.app, ['project', '--apply'])

    assert mock.called
    assert result.exit_code == 0
    assert captured['args'].apply is True


def test_app_init_command_delegates_to_root_registration() -> None:
    """Init delegates through cli_root_commands wiring."""
    with patch.object(root_cli_mod, 'run_init', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['init'])

    assert mock.called
    assert result.exit_code == 0


def test_app_commit_command_delegates_to_commit_registration() -> None:
    """Commit delegates through cli_commit_commands wiring."""
    with patch.object(commit_cli_mod, 'run_commit', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['commit', '--dry-run'])

    assert mock.called
    assert result.exit_code == 0


def test_app_watch_command_delegates_to_commit_registration() -> None:
    """Watch delegates through cli_commit_commands wiring."""
    with patch.object(commit_cli_mod, 'run_watch', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['watch', '--max-cycles', '0'])

    assert mock.called
    assert result.exit_code == 0


def test_app_autopilot_command_delegates_to_commit_registration() -> None:
    """Autopilot delegates through cli_commit_commands wiring."""
    with patch.object(commit_cli_mod, 'run_autopilot', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['autopilot', '--max-cycles', '0'])

    assert mock.called
    assert result.exit_code == 0


def test_app_task_add_command_delegates_to_task_registration() -> None:
    """Task add delegates through cli_task_commands wiring."""
    captured = {}

    def _capture(args: SimpleNamespace) -> int:
        captured['args'] = args
        return 0

    with patch.object(task_cli_mod, 'run_task_add', side_effect=_capture) as mock:
        result = runner.invoke(
            cli_mod.app,
            [
                'task',
                'add',
                'task-1',
                'My Title',
                '--scope',
                'core',
                '--goal',
                'Test goal',
                '--reason',
                'waiting on dependency',
            ],
        )

    assert mock.called
    assert result.exit_code == 0
    assert captured['args'].reason == 'waiting on dependency'


def test_app_task_handoff_command_delegates_to_task_registration() -> None:
    """Task handoff delegates through cli_task_commands wiring."""
    with patch.object(task_cli_mod, 'run_task_handoff', return_value=0) as mock:
        result = runner.invoke(
            cli_mod.app,
            [
                'task',
                'handoff',
                'task-1',
                '--last-step',
                'updated guards',
                '--next-action',
                'run policy',
            ],
        )

    assert mock.called
    assert result.exit_code == 0


def test_callback_sets_agent_for_registered_commands() -> None:
    """The shared --agent option is propagated into ctx_args consumers."""

    def _capture_status(args: SimpleNamespace) -> int:
        assert args.agent == 'bot-1'
        return 0

    with patch.object(root_cli_mod, 'run_status', side_effect=_capture_status) as mock:
        result = runner.invoke(cli_mod.app, ['--agent', 'bot-1', 'status'])

    assert mock.called
    assert result.exit_code == 0


def test_main_function() -> None:
    """Main() runs the prebuilt Typer application."""
    repo_root = Path.cwd()
    with patch.object(
        cli_mod, '_resolve_entrypoint_repo_root', return_value=repo_root
    ), patch.object(cli_mod, '_current_module_repo_root', return_value=repo_root), patch.object(
        cli_mod, 'run_app', return_value=0
    ) as mock:
        code = cli_mod.main()

    assert mock.called
    assert code == 0


def test_main_reroutes_to_current_checkout(monkeypatch, tmp_path: Path) -> None:
    repo_root = tmp_path / 'task'
    repo_root.mkdir()
    module_root = tmp_path / 'primary'
    module_root.mkdir()
    monkeypatch.setattr(cli_mod, '_resolve_entrypoint_repo_root', lambda: repo_root)
    monkeypatch.setattr(cli_mod, '_current_module_repo_root', lambda: module_root)
    monkeypatch.setattr(cli_mod, '_run_current_checkout_module', lambda root: 23)

    code = cli_mod.main()

    assert code == 23


def test_main_function_legacy_path_removed() -> None:
    """Main() does not bypass the current-checkout routing helpers."""
    with patch.object(cli_mod, 'run_app', return_value=0) as mock, patch.object(
        cli_mod, '_resolve_entrypoint_repo_root', side_effect=AssertionError
    ):
        try:
            cli_mod.main()
        except AssertionError:
            pass
        else:
            raise AssertionError('Expected routing helpers to execute before run_app')

    assert not mock.called

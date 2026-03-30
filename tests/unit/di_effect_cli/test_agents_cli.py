"""Tests for agent CLI composition and context helpers."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from unittest.mock import patch

from typer.testing import CliRunner

import di_effect_cli.agents.cli as cli_mod
import di_effect_cli.agents.cli_commit_commands as commit_cli_mod
import di_effect_cli.agents.cli_context as cli_context_mod
import di_effect_cli.agents.cli_root_commands as root_cli_mod
import di_effect_cli.agents.cli_task_commands as task_cli_mod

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


def test_app_status_command_delegates_to_root_registration() -> None:
    """status delegates through cli_root_commands wiring."""
    with patch.object(root_cli_mod, 'run_status', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['status'])

    assert mock.called
    assert result.exit_code == 0


def test_app_init_command_delegates_to_root_registration() -> None:
    """init delegates through cli_root_commands wiring."""
    with patch.object(root_cli_mod, 'run_init', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['init'])

    assert mock.called
    assert result.exit_code == 0


def test_app_commit_command_delegates_to_commit_registration() -> None:
    """commit delegates through cli_commit_commands wiring."""
    with patch.object(commit_cli_mod, 'run_commit', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['commit', '--dry-run'])

    assert mock.called
    assert result.exit_code == 0


def test_app_watch_command_delegates_to_commit_registration() -> None:
    """watch delegates through cli_commit_commands wiring."""
    with patch.object(commit_cli_mod, 'run_watch', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['watch', '--max-cycles', '0'])

    assert mock.called
    assert result.exit_code == 0


def test_app_autopilot_command_delegates_to_commit_registration() -> None:
    """autopilot delegates through cli_commit_commands wiring."""
    with patch.object(commit_cli_mod, 'run_autopilot', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['autopilot', '--max-cycles', '0'])

    assert mock.called
    assert result.exit_code == 0


def test_app_task_add_command_delegates_to_task_registration() -> None:
    """task add delegates through cli_task_commands wiring."""
    with patch.object(task_cli_mod, 'run_task_add', return_value=0) as mock:
        result = runner.invoke(
            cli_mod.app,
            ['task', 'add', 'task-1', 'My Title', '--scope', 'core', '--goal', 'Test goal'],
        )

    assert mock.called
    assert result.exit_code == 0


def test_app_task_handoff_command_delegates_to_task_registration() -> None:
    """task handoff delegates through cli_task_commands wiring."""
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
    """main() runs the prebuilt Typer application."""
    with patch.object(cli_mod, 'run_app', return_value=0) as mock:
        code = cli_mod.main()

    assert mock.called
    assert code == 0

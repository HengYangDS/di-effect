"""Tests for di_effect_cli.agents.cli — Typer CLI entry-point layer."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from unittest.mock import patch

from typer.testing import CliRunner

import di_effect_cli.agents.cli as cli_mod

# ============================================================================
# Fixtures
# ============================================================================

runner = CliRunner()

# ============================================================================
# Tests — helpers
# ============================================================================


def test_ctx_args_without_obj():
    """_ctx_args with no ctx.obj still returns a namespace."""
    ctx = SimpleNamespace(obj=None)
    ns = cli_mod._ctx_args(ctx, task_id='t1')  # noqa: SLF001
    assert ns.agent is None
    assert ns.task_id == 't1'


def test_ctx_args_with_agent():
    """_ctx_args extracts agent from ctx.obj."""
    ctx = SimpleNamespace(obj=SimpleNamespace(agent='bot-1'))
    ns = cli_mod._ctx_args(ctx, status='next')  # noqa: SLF001
    assert ns.agent == 'bot-1'
    assert ns.status == 'next'


def test_ensure_task_app_attached_idempotent():
    """_ensure_task_app_attached is idempotent."""
    cli_mod._TASK_APP_ATTACHED = False  # noqa: SLF001
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    assert cli_mod._TASK_APP_ATTACHED is True  # noqa: SLF001
    # second call should be a no-op
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    assert cli_mod._TASK_APP_ATTACHED is True  # noqa: SLF001


# ============================================================================
# Tests — CLI invocation via CliRunner
# ============================================================================


def test_app_no_args_shows_help():
    """Running app with no arguments shows help (exit code 0 from --help)."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    result = runner.invoke(cli_mod.app, ['--help'])
    assert result.exit_code == 0
    assert 'Agent coordination CLI' in result.output


def test_init_command():
    """init command delegates to run_init."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_init', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['init'])
        assert mock.called
        assert result.exit_code == 0


def test_doctor_command():
    """doctor command delegates to run_doctor."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_doctor', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['doctor'])
        assert mock.called
        assert result.exit_code == 0


def test_status_command():
    """status command delegates to run_status."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_status', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['status'])
        assert mock.called
        assert result.exit_code == 0


def test_sync_command():
    """sync command delegates to run_sync."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_sync', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['sync'])
        assert mock.called
        assert result.exit_code == 0


def test_pulse_command():
    """pulse command delegates to run_pulse."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_pulse', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['pulse'])
        assert mock.called
        assert result.exit_code == 0


def test_move_command():
    """move command delegates to run_move."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_move', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['move', 'task-1', 'done'])
        assert mock.called
        assert result.exit_code == 0


def test_claim_command():
    """claim command delegates to run_claim."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_claim', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['claim', 'task-1'])
        assert mock.called
        assert result.exit_code == 0


def test_release_command():
    """release command delegates to run_release."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_release', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['release', 'task-1'])
        assert mock.called
        assert result.exit_code == 0


def test_note_command():
    """note command delegates to run_note."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_note', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['note', 'hello'])
        assert mock.called
        assert result.exit_code == 0


def test_touch_command():
    """touch command delegates to run_touch."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_touch', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['touch', 'task-1'])
        assert mock.called
        assert result.exit_code == 0


def test_files_command():
    """files command delegates to run_files."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_files', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['files'])
        assert mock.called
        assert result.exit_code == 0


def test_focus_command():
    """focus command delegates to run_focus."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_focus', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['focus'])
        assert mock.called
        assert result.exit_code == 0


def test_commit_command():
    """commit command delegates to run_commit."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_commit', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['commit', '--dry-run'])
        assert mock.called
        assert result.exit_code == 0


def test_watch_command():
    """watch command delegates to run_watch."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_watch', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['watch', '--max-cycles', '0'])
        assert mock.called
        assert result.exit_code == 0


def test_autopilot_command():
    """autopilot command delegates to run_autopilot."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_autopilot', return_value=0) as mock:
        result = runner.invoke(cli_mod.app, ['autopilot', '--max-cycles', '0'])
        assert mock.called
        assert result.exit_code == 0


def test_task_add_command():
    """task add command delegates to run_task_add."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_task_add', return_value=0) as mock:
        result = runner.invoke(
            cli_mod.app,
            ['task', 'add', 'task-1', 'My Title', '--scope', 'core', '--goal', 'Test goal'],
        )
        assert mock.called
        assert result.exit_code == 0


def test_task_update_command():
    """task update --help shows usage."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    result = runner.invoke(cli_mod.app, ['task', 'update', '--help'])
    assert result.exit_code == 0
    assert 'update' in result.output.lower()


def test_main_function():
    """main() calls _ensure_task_app_attached and run_app."""
    with patch.object(cli_mod, 'run_app', return_value=0) as mock:
        code = cli_mod.main()
        assert mock.called
        assert code == 0


def test_callback_with_agent_option():
    """callback --agent sets ctx.obj.agent."""
    cli_mod._ensure_task_app_attached()  # noqa: SLF001
    with patch.object(cli_mod, 'run_status', return_value=0):
        result = runner.invoke(cli_mod.app, ['--agent', 'bot-1', 'status'])
        assert result.exit_code == 0

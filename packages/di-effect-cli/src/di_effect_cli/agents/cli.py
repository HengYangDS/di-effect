"""Agent control-plane CLI builder.

Responsibility: Build the control-plane agent CLI surface for task coordination.
Usage: Invoke via the di-effect agents entrypoints.
Boundary: CLI composition only; delegates command wiring and execution elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Optional

from di_effect_cli.agents.cli_commit_commands import register_commit_commands
from di_effect_cli.agents.cli_root_commands import register_root_commands
from di_effect_cli.agents.cli_task_commands import register_task_commands
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'build_app',
    'main',
]

# ============================================================================
# Public API
# ============================================================================


def build_app() -> Any:
    """Build the agent coordination Typer application.

    Returns:
        Any: Configured Typer application.
    """
    app = typer.Typer(
        help='Agent coordination CLI (control-plane).',
        add_completion=False,
        no_args_is_help=True,
    )
    task_app = typer.Typer(
        help='Create or update tasks.',
        add_completion=False,
        no_args_is_help=True,
    )
    agent_option = typer.Option(None, '--agent', '-a', help='Agent id (or set AGENT_ID).')

    @app.callback()
    def _callback(
        ctx: typer.Context,
        agent: Optional[str] = agent_option,
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> None:
        apply_cli_options(
            ctx,
            SimpleNamespace(),
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
            script_path=Path(__file__),
        )
        ctx.obj = SimpleNamespace(agent=agent)

    register_root_commands(app, typer)
    register_commit_commands(app, typer)
    register_task_commands(task_app, typer)
    app.add_typer(task_app, name='task')
    return app


# ============================================================================
# Module State
# ============================================================================

app = build_app()

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the control-plane CLI application.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

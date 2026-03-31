"""Agent control-plane CLI builder.

Responsibility: Build the control-plane agent CLI surface for task coordination.
Usage: Invoke via the di-effect agents entrypoints.
Boundary: CLI composition only; delegates command wiring and execution elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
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
from di_effect_tooling.repo.pythonpath import build_pythonpath
from di_effect_tooling.repo.root import resolve_repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'build_app',
    'main',
]

# ============================================================================
# Config
# ============================================================================

_ACTIVE_ROOT_ENV = 'DI_EFFECT_AGENTS_ACTIVE_ROOT'

# ============================================================================
# CLI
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


def _current_module_repo_root() -> Path:
    """Return the repo root that provided this module.

    Returns:
        Path: Repository root that contains the currently imported CLI module.
    """
    return resolve_repo_root(Path(__file__))


def _resolve_entrypoint_repo_root() -> Path:
    """Resolve the repo root that should own this invocation.

    Returns:
        Path: Active checkout root when the current working directory looks like a repo,
            otherwise the module's own repository root.
    """
    candidate = resolve_repo_root(Path.cwd())
    if _looks_like_checkout_root(candidate):
        return candidate
    return _current_module_repo_root()


def _looks_like_checkout_root(path: Path) -> bool:
    """Return whether one path looks like a repo checkout root.

    Args:
        path (Path): Candidate repository root path.

    Returns:
        bool: True when the path contains the minimal checkout markers expected by the CLI.
    """
    return (
        path.is_dir()
        and (path / '.git').exists()
        and (path / 'pyproject.toml').is_file()
        and (path / 'packages').is_dir()
        and (path / '.config' / 'tooling').is_dir()
    )


def _run_current_checkout_module(repo_root: Path) -> int:
    """Re-exec the agents CLI with repo-local PYTHONPATH for one checkout.

    Args:
        repo_root (Path): Repository root whose Python path should own the current invocation.

    Returns:
        int: Exit code returned by the re-executed CLI process.
    """
    env = dict(os.environ)
    env['PYTHONPATH'] = build_pythonpath(repo_root)
    env[_ACTIVE_ROOT_ENV] = str(repo_root)
    command = [sys.executable, '-m', 'di_effect_cli.agents.cli']
    command.extend(sys.argv[1:])
    return subprocess.call(command, env=env, cwd=str(Path.cwd()))  # noqa: S603


def _route_current_checkout(repo_root: Path, module_root: Path) -> Optional[int]:
    """Route execution to the current checkout when the module came from elsewhere.

    Args:
        repo_root (Path): Checkout root that should own this invocation.
        module_root (Path): Repository root that provided the imported CLI module.

    Returns:
        Optional[int]: Re-executed process exit code when rerouting occurs, otherwise None.

    Raises:
        SystemExit: Raised when rerouting would recurse back into the same active checkout.
    """
    if repo_root == module_root:
        return None
    active_root = os.environ.get(_ACTIVE_ROOT_ENV, '')
    if active_root == str(repo_root):
        message = (
            'Unable to activate current checkout for `python -m di_effect_cli.agents.cli`: '
            'expected {0}, but module loaded from {1}.'.format(repo_root, module_root)
        )
        raise SystemExit(message)
    return _run_current_checkout_module(repo_root)


# ============================================================================
# Helpers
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
    repo_root = _resolve_entrypoint_repo_root()
    module_root = _current_module_repo_root()
    reroute_exit = _route_current_checkout(repo_root, module_root)
    if reroute_exit is not None:
        return reroute_exit
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

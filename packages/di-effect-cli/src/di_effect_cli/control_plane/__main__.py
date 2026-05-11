"""Agent control-plane CLI builder.

Responsibility: Build the canonical control-plane CLI surface for task coordination.
Usage: Invoke via the public di-effect control-plane entrypoint.
Boundary: CLI composition only; delegates command wiring and execution elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.wiring.commit import register_commit_commands
from di_effect_cli.control_plane.wiring.root import register_root_commands
from di_effect_cli.control_plane.wiring.task import register_task_commands
from di_effect_core.normalize.tokens.sequences.text import text_values
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args
from di_effect_tooling.cli.runtime_support.entrypoint import run_app
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    authoritative_repo_local_profile,
)
from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    inspect_repo_local_configs,
)
from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    sync_repo_local_configs,
)
from di_effect_tooling.process.commands.argv import build_repo_local_di_effect_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.changed_scope.frontloading import (
    materialize_changed_scope_governance_facts_and_bind_env,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest import (
    CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_ACTIVE_ROOT_ENV = 'DI_EFFECT_CONTROL_PLANE_ACTIVE_ROOT'
_HELP_TOKENS = frozenset({'-h', '--help', 'help'})
_COMPLETION_SUFFIX = '_COMPLETE'
# Observation and state-repair commands must run before changed-scope governance can be trusted.
_NON_BOOTSTRAPPED_ROOT_COMMANDS = frozenset(
    {'check', 'compact', 'doctor', 'observe', 'pulse', 'status', 'sync', 'sync-state'}
)

# ============================================================================
# Public API
# ============================================================================


def build_app() -> object:
    """Build the agent coordination Typer application."""
    app = typer.Typer(
        help='Control-plane coordination CLI.',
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
        _route_callback_current_checkout()
        invocation_tokens = _callback_invocation_tokens(ctx)
        _bootstrap_current_checkout_governance(invocation_tokens)
        _bootstrap_current_checkout_repo_local_mcp(invocation_tokens)
        prepare_cli_args(
            ctx,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
        )
        if agent:
            os.environ['AGENT_ID'] = str(agent).strip()
        ctx.obj = RuntimeNamespace(agent=agent)

    register_root_commands(app, typer)
    register_commit_commands(app, typer)
    register_task_commands(task_app, typer)
    app.add_typer(task_app, name='task')
    return app


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_current_module_root() -> Path:
    """Return the repo root that owns the currently imported control-plane module."""
    return resolve_repo_root(Path(__file__))


def _resolve_entrypoint_repo_root(module_root: Path) -> Path:
    """Resolve the repo root that should own this invocation."""
    candidate = resolve_repo_root(Path.cwd())
    if _looks_like_checkout_root(candidate):
        return candidate
    return module_root


def _looks_like_checkout_root(path: Path) -> bool:
    """Return whether one path looks like a repo checkout root."""
    return (
        path.is_dir()
        and (path / '.git').exists()
        and (path / 'pyproject.toml').is_file()
        and (path / 'packages').is_dir()
        and (path / '.config' / 'tooling').is_dir()
    )


def _run_current_checkout_module(repo_root: Path) -> int:
    """Re-exec the canonical control-plane CLI with repo-local PYTHONPATH."""
    env = apply_pythonpath(root=repo_root)
    env[_ACTIVE_ROOT_ENV] = str(repo_root)
    args = list(sys.argv[1:])
    if args[:1] == ['control-plane']:
        args = args[1:]
    command = build_repo_local_di_effect_command(repo_root, 'control-plane', *args)
    return command_exit_code(run_command(command, env=env, cwd=Path.cwd()))


def _route_current_checkout(repo_root: Path, module_root: Path) -> Optional[int]:
    """Route execution to the current checkout when the module came from elsewhere."""
    if repo_root == module_root:
        return None
    active_root = os.environ.get(_ACTIVE_ROOT_ENV, '')
    if active_root == str(repo_root):
        message = (
            'Unable to activate current checkout for `di-effect control-plane`: '
            f'expected {repo_root}, but module loaded from {module_root}.'
        )
        raise SystemExit(message)
    return _run_current_checkout_module(repo_root)


def _route_callback_current_checkout() -> None:
    """Reroute imported app invocations onto the active checkout when needed."""
    module_root = _resolve_current_module_root()
    repo_root = _resolve_entrypoint_repo_root(module_root)
    reroute_exit = _route_current_checkout(repo_root, module_root)
    if reroute_exit is not None:
        raise SystemExit(reroute_exit)


def _callback_invocation_tokens(ctx: typer.Context) -> Sequence[str]:
    """Return one stable token list for the current callback invocation."""
    return tuple(
        text_values(
            [
                getattr(ctx, 'invoked_subcommand', ''),
                *list(getattr(ctx, 'args', ()) or ()),
            ]
        )
    )


def _bootstrap_current_checkout_governance(
    argv: Optional[Sequence[str]] = None,
) -> None:
    """Front-load working-tree governance facts for real control-plane commands."""
    if not _should_bootstrap_current_checkout_governance(argv):
        return
    paths = get_paths()
    try:
        materialize_changed_scope_governance_facts_and_bind_env(
            os.environ,
            root=paths.root,
            output_path=CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST,
            working_tree_scope=True,
            include_untracked=True,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        message = f'Current checkout governance bootstrap failed: {exc}'
        raise SystemExit(message) from exc


def _bootstrap_current_checkout_repo_local_mcp(
    argv: Optional[Sequence[str]] = None,
) -> None:
    """Converge repo-local MCP configs for real control-plane commands."""
    if not _should_bootstrap_current_checkout_governance(argv):
        return
    paths = get_paths()
    inspection = inspect_repo_local_configs(
        root=Path(paths.root),
        profile=authoritative_repo_local_profile(),
        python_cmd=sys.executable,
        ensure_venv_flag=False,
    )
    if not bool(inspection.get('repair_required')):
        return
    result = sync_repo_local_configs(
        root=Path(paths.root),
        check=False,
        profile=str(inspection.get('profile') or authoritative_repo_local_profile()),
        python_cmd=sys.executable,
        ensure_venv_flag=False,
    )
    error = str(result.get('error') or '').strip()
    if error:
        message = f'Current checkout repo-local MCP bootstrap failed: {error}'
        raise SystemExit(message)


def _should_bootstrap_current_checkout_governance(
    argv: Optional[Sequence[str]] = None,
    *,
    env: Optional[Mapping[str, str]] = None,
) -> bool:
    """Return whether this invocation should front-load checkout governance facts."""
    args = tuple(
        str(token or '').strip()
        for token in (sys.argv[1:] if argv is None else argv)
        if str(token or '').strip()
    )
    if not args:
        return False
    if args[:1] and args[0] in _NON_BOOTSTRAPPED_ROOT_COMMANDS:
        return False
    if any(token in _HELP_TOKENS for token in args):
        return False
    env_mapping = os.environ if env is None else env
    return not any(
        str(name or '').strip().endswith(_COMPLETION_SUFFIX) and str(value or '').strip()
        for name, value in env_mapping.items()
    )


# ============================================================================
# Module State
# ============================================================================

app = build_app()

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the control-plane CLI application."""
    module_root = _resolve_current_module_root()
    repo_root = _resolve_entrypoint_repo_root(module_root)
    reroute_exit = _route_current_checkout(repo_root, module_root)
    if reroute_exit is not None:
        return reroute_exit
    return run_app(app)


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

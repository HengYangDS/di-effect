"""Doctor bootstrap command registration.

Responsibility: Register the bootstrap and apply commands with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not implement bootstrap logic.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Sequence

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args
from di_effect_tooling.cli.runtime_support.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer as runtime_typer
from di_effect_tooling.cli.runtime_support.typing.typer import TyperApp
from di_effect_tooling.cli.runtime_support.typing.typer import TyperModule

# ============================================================================
# Public API
# ============================================================================


def register_bootstrap_commands(app: TyperApp, typer: TyperModule) -> TyperApp:
    """Register the bootstrap and apply commands with the doctor CLI."""
    env_app = build_env_command_group(typer)
    app.add_typer(env_app, name='env')
    return env_app


def build_env_command_group(typer: TyperModule) -> TyperApp:  # noqa: C901
    """Build the bootstrap-safe env command group."""
    env_app = typer.Typer(help='Host environment management commands.', add_completion=False)

    @env_app.command('apply')
    def apply_command(
        ctx: typer.Context,  # type: ignore[name-defined]
        repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
        host_env_manager: str = typer.Option(
            '',
            '--host-env-manager',
            help='Explicit host env manager override.',
        ),
        work_provider: str = typer.Option('', '--work-provider', help='Work provider override.'),
        mcp_profile: str = typer.Option('', '--mcp-profile', help='MCP profile override.'),
        ide: str = typer.Option(
            '',
            '--ide',
            help='Workspace interaction plane: auto, none, pycharm, or vscode.',
        ),
        dry_run: bool = dry_run_option(typer_module=typer, help_text='Print commands only.'),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Apply the canonical local workspace bootstrap sequence."""
        from di_effect_tooling.repo.workspace.bootstrap import apply_workspace

        return _dispatch_bootstrap_command(
            locals(),
            runner=_run_workspace_command,
            runner_args=(apply_workspace,),
        )

    @env_app.command('doctor')
    def doctor_command(
        ctx: typer.Context,  # type: ignore[name-defined]
        repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
        host_env_manager: str = typer.Option(
            '',
            '--host-env-manager',
            help='Explicit host env manager override.',
        ),
        work_provider: str = typer.Option('', '--work-provider', help='Work provider override.'),
        mcp_profile: str = typer.Option('', '--mcp-profile', help='MCP profile override.'),
        ide: str = typer.Option(
            '',
            '--ide',
            help='Workspace interaction plane: auto, none, pycharm, or vscode.',
        ),
        dry_run: bool = dry_run_option(typer_module=typer, help_text='Print commands only.'),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Run the canonical workspace doctor sequence."""
        from di_effect_tooling.repo.workspace.bootstrap import doctor_workspace

        return _dispatch_bootstrap_command(
            locals(),
            runner=_run_workspace_command,
            runner_args=(doctor_workspace,),
        )

    @env_app.command('python')
    def python_command(
        ctx: typer.Context,  # type: ignore[name-defined]
        repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
        host_env_manager: str = typer.Option(
            '',
            '--host-env-manager',
            help='Explicit host env manager override.',
        ),
        ensure: bool = typer.Option(
            False,
            '--ensure',
            help='Ensure the canonical env interpreter and locked requirements before printing the path.',
        ),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Print the canonical host-environment Python path."""
        return _dispatch_bootstrap_command(
            locals(),
            runner=_run_python_command,
        )

    @env_app.command('install')
    def install_command(
        ctx: typer.Context,  # type: ignore[name-defined]
        group: str = typer.Option('dev', '--group', help='Requirements group to resolve/install.'),
        repo_root: str = typer.Option(
            '',
            '--repo-root',
            help='Repository root override.',
        ),
        python_cmd: str = typer.Option(
            '',
            '--python',
            help='Python executable used for pip installs.',
        ),
        installer: str = typer.Option('pip', '--installer', help='Installer backend to use.'),
        require_lock: bool = typer.Option(
            False,
            '--require-lock',
            help='Fail unless the matching .lock file exists.',
        ),
        prefer_txt: bool = typer.Option(
            False,
            '--prefer-txt',
            help='Prefer the .txt manifest even when a lockfile exists.',
        ),
        upgrade_pip: bool = typer.Option(
            False,
            '--upgrade-pip',
            help='Upgrade pip before installing requirements.',
        ),
        dry_run: bool = dry_run_option(
            typer_module=typer,
            help_text='Print the commands that would run without executing them.',
        ),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Resolve and install one requirements group."""
        return _dispatch_bootstrap_command(
            locals(),
            runner=_run_install_command,
        )

    return env_app


# ============================================================================
# Private Helpers
# ============================================================================


def _dispatch_bootstrap_command(
    command_locals: Dict[str, object],
    *,
    runner: Callable[..., int],
    runner_args: Sequence[object] = (),
) -> int:
    """Dispatch one doctor bootstrap command through the shared command kernel."""
    return run_prepared_command(
        command_locals,
        prepare_args=prepare_cli_args,
        runner=runner,
        runner_args=runner_args,
    )


def _resolve_cli_root(repo_root: str) -> Path:
    """Resolve the effective repository root for doctor bootstrap commands."""
    from di_effect_tooling.repo.host_env.contract import resolve_repo_root

    if repo_root:
        return resolve_repo_root(Path(repo_root).expanduser())
    return resolve_repo_root()


def _run_workspace_command(args: DynamicValue, workspace_command: Callable[..., int]) -> int:
    """Dispatch one workspace apply/doctor command."""
    return workspace_command(
        root=_resolve_cli_root(str(args.repo_root or '')),
        host_env_manager=str(args.host_env_manager or ''),
        work_provider=str(args.work_provider or ''),
        mcp_profile=str(args.mcp_profile or ''),
        ide=str(args.ide or ''),
        dry_run=bool(args.dry_run),
    )


def _run_python_command(args: DynamicValue) -> int:
    """Dispatch the doctor env python command."""
    import sys

    from di_effect_tooling.repo.host_env.runtime.reconciliation import doctor_host_env
    from di_effect_tooling.repo.host_env.runtime.reconciliation import ensure_host_env_python
    from di_effect_tooling.repo.host_env.runtime.status import emit_host_env_status

    root = _resolve_cli_root(str(args.repo_root or ''))
    status = (
        ensure_host_env_python(root, manager_override=str(args.host_env_manager or ''))
        if bool(args.ensure)
        else doctor_host_env(root, manager_override=str(args.host_env_manager or ''))
    )
    if not status.ready:
        return emit_host_env_status(status)
    sys.stdout.write(f'{status.python_path}\n')
    return 0


def _run_install_command(args: DynamicValue) -> int:
    """Dispatch the doctor env install command."""
    import sys

    from di_effect_tooling.repo.requirements.runtime.installation import install_requirements_group

    return install_requirements_group(
        root=_resolve_cli_root(str(args.repo_root or '')),
        group=str(args.group or 'dev'),
        python_cmd=str(args.python_cmd or sys.executable),
        installer=str(args.installer or 'pip'),
        require_lock=bool(args.require_lock),
        prefer_txt=bool(args.prefer_txt),
        upgrade_pip=bool(args.upgrade_pip),
        dry_run=bool(args.dry_run),
    )


# ============================================================================
# Module State
# ============================================================================

app = build_env_command_group(runtime_typer)

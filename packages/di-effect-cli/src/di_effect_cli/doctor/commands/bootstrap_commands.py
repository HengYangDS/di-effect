"""Doctor bootstrap command registration.

Responsibility: Register the bootstrap and apply commands with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not implement bootstrap logic.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'register_bootstrap_commands',
]

# ============================================================================
# Public API
# ============================================================================


def register_bootstrap_commands(app: Any, typer: Any) -> None:
    """Register the bootstrap and apply commands with the doctor CLI.

    Args:
        app (Any): Typer app for doctor commands.
        typer (Any): Typer module for CLI options.
    """
    env_app = typer.Typer(help='Host environment management commands.', add_completion=False)

    @env_app.command('apply')
    def apply_command(
        ctx: typer.Context,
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
        dry_run: bool = typer.Option(False, '--dry-run', help='Print commands only.'),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Apply the canonical local workspace bootstrap sequence.

        Args:
            ctx (typer.Context): Typer context.
            repo_root (str): Repository root override.
            host_env_manager (str): Host environment manager override.
            work_provider (str): Work tracking provider override.
            mcp_profile (str): MCP profile override.
            ide (str): IDE interaction plane.
            dry_run (bool): Whether to only print commands.
            config_path (Optional[str]): Configuration file path.
            config_section (Optional[str]): Configuration section name.
            log_json (bool): Whether to log in JSON format.

        Returns:
            int: Process exit code.
        """
        from di_effect_tooling.repo.bootstrap_runtime import apply_workspace
        from di_effect_tooling.repo.env_contract import resolve_repo_root

        prepare_cli_args(
            ctx,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
            script_path=Path(__file__),
            repo_root=repo_root,
            host_env_manager=host_env_manager,
            work_provider=work_provider,
            mcp_profile=mcp_profile,
            ide=ide,
            dry_run=dry_run,
        )
        root = resolve_repo_root(Path(repo_root).expanduser()) if repo_root else resolve_repo_root()
        return apply_workspace(
            root=root,
            host_env_manager=host_env_manager,
            work_provider=work_provider,
            mcp_profile=mcp_profile,
            ide=ide,
            dry_run=dry_run,
        )

    @env_app.command('doctor')
    def doctor_command(
        ctx: typer.Context,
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
        dry_run: bool = typer.Option(False, '--dry-run', help='Print commands only.'),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Run the canonical workspace doctor sequence.

        Args:
            ctx (typer.Context): Typer context.
            repo_root (str): Repository root override.
            host_env_manager (str): Host environment manager override.
            work_provider (str): Work tracking provider override.
            mcp_profile (str): MCP profile override.
            ide (str): IDE interaction plane.
            dry_run (bool): Whether to only print commands.
            config_path (Optional[str]): Configuration file path.
            config_section (Optional[str]): Configuration section name.
            log_json (bool): Whether to log in JSON format.

        Returns:
            int: Process exit code.
        """
        from di_effect_tooling.repo.bootstrap_runtime import doctor_workspace
        from di_effect_tooling.repo.env_contract import resolve_repo_root

        prepare_cli_args(
            ctx,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
            script_path=Path(__file__),
            repo_root=repo_root,
            host_env_manager=host_env_manager,
            work_provider=work_provider,
            mcp_profile=mcp_profile,
            ide=ide,
            dry_run=dry_run,
        )
        root = resolve_repo_root(Path(repo_root).expanduser()) if repo_root else resolve_repo_root()
        return doctor_workspace(
            root=root,
            host_env_manager=host_env_manager,
            work_provider=work_provider,
            mcp_profile=mcp_profile,
            ide=ide,
            dry_run=dry_run,
        )

    @env_app.command('python')
    def python_command(
        ctx: typer.Context,
        repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
        host_env_manager: str = typer.Option(
            '',
            '--host-env-manager',
            help='Explicit host env manager override.',
        ),
        ensure: bool = typer.Option(
            False,
            '--ensure',
            help='Ensure the canonical env interpreter exists before printing the path.',
        ),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Print the canonical host-environment Python path.

        Args:
            ctx (typer.Context): Typer context.
            repo_root (str): Repository root override.
            host_env_manager (str): Host environment manager override.
            ensure (bool): Whether to ensure the interpreter exists before printing path.
            config_path (Optional[str]): Configuration file path.
            config_section (Optional[str]): Configuration section name.
            log_json (bool): Whether to log in JSON format.

        Returns:
            int: Process exit code.
        """
        import sys

        from di_effect_tooling.repo.env_contract import resolve_repo_root
        from di_effect_tooling.repo.env_management import doctor_host_env
        from di_effect_tooling.repo.env_management import ensure_host_env_python

        prepare_cli_args(
            ctx,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
            script_path=Path(__file__),
            repo_root=repo_root,
            host_env_manager=host_env_manager,
            ensure=ensure,
        )
        root = resolve_repo_root(Path(repo_root).expanduser()) if repo_root else resolve_repo_root()
        if ensure:
            status = ensure_host_env_python(root, manager_override=host_env_manager)
        else:
            status = doctor_host_env(root, manager_override=host_env_manager)

        if not status.ready:
            from di_effect_tooling.repo.bootstrap_runtime import emit_host_env_status

            return emit_host_env_status(status)

        sys.stdout.write('{0}\n'.format(status.python_path))
        return 0

    @env_app.command('install')
    def install_command(
        ctx: typer.Context,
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
        dry_run: bool = typer.Option(
            False,
            '--dry-run',
            help='Print the commands that would run without executing them.',
        ),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Resolve and install one requirements group.

        Args:
            ctx (typer.Context): Typer context.
            group (str): Requirements group name.
            repo_root (str): Repository root override.
            python_cmd (str): Python interpreter path.
            installer (str): Installer backend name.
            require_lock (bool): Whether to require a lockfile.
            prefer_txt (bool): Whether to prefer .txt over .lock.
            upgrade_pip (bool): Whether to upgrade pip first.
            dry_run (bool): Whether to only print commands.
            config_path (Optional[str]): Configuration file path.
            config_section (Optional[str]): Configuration section name.
            log_json (bool): Whether to log in JSON format.

        Returns:
            int: Process exit code.
        """
        import sys

        from di_effect_tooling.repo.env_contract import resolve_repo_root
        from di_effect_tooling.repo.requirements_management import install_requirements_group

        prepare_cli_args(
            ctx,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
            script_path=Path(__file__),
            group=group,
            repo_root=repo_root,
            python_cmd=python_cmd,
            installer=installer,
            require_lock=require_lock,
            prefer_txt=prefer_txt,
            upgrade_pip=upgrade_pip,
            dry_run=dry_run,
        )
        root = resolve_repo_root(Path(repo_root).expanduser()) if repo_root else resolve_repo_root()
        return install_requirements_group(
            root=root,
            group=group,
            python_cmd=python_cmd or sys.executable,
            installer=installer,
            require_lock=require_lock,
            prefer_txt=prefer_txt,
            upgrade_pip=upgrade_pip,
            dry_run=dry_run,
        )

    app.add_typer(env_app, name='env')

"""Host-environment CLI entrypoint.

Responsibility: expose the canonical host-env CLI surface for prepared-env module execution.
Usage: invoke via `di-effect env` after repo imports are prepared.
Boundary: CLI parsing and reporting only; bootstrap-safe command control lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_tooling.repo.host_env.control as host_env_control
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main

# ============================================================================
# Public API
# ============================================================================


def build_app() -> object:
    """Build the canonical host-env Typer application."""
    app = typer.Typer(
        help='Manage the canonical host development environment.', add_completion=False
    )

    @app.command()
    def apply(
        ctx: typer.Context,
        repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
        manager: str = typer.Option('', '--manager', help='Explicit host env manager override.'),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Create or reconcile the canonical host environment."""
        return run_local_prepared_command(locals(), runner=host_env_control.run_apply_command)

    @app.command()
    def doctor(
        ctx: typer.Context,
        repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
        manager: str = typer.Option('', '--manager', help='Explicit host env manager override.'),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Check the canonical host environment without mutating it."""
        return run_local_prepared_command(locals(), runner=host_env_control.run_doctor_command)

    @app.command()
    def python(
        ctx: typer.Context,
        repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
        manager: str = typer.Option('', '--manager', help='Explicit host env manager override.'),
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
        return run_local_prepared_command(locals(), runner=host_env_control.run_python_command)

    return app


# ============================================================================
# Module State
# ============================================================================

app = build_app()

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

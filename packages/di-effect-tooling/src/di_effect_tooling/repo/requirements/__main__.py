"""Requirements installer CLI entrypoint.

Responsibility: expose the canonical requirements-install CLI surface for prepared-env module execution.
Usage: invoke via `di-effect env install` after repo imports are prepared.
Boundary: CLI parsing and delegation only; bootstrap-safe command control lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Optional

import di_effect_tooling.repo.requirements.control as requirements_control
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main

# ============================================================================
# Public API
# ============================================================================


def build_app() -> object:
    """Build the canonical requirements-install Typer application."""
    app = typer.Typer(help='Resolve and install repo requirements groups.', add_completion=False)

    @app.command()
    def run(  # noqa: PLR0913
        ctx: typer.Context,
        group: str = typer.Option('dev', '--group', help='Requirements group to resolve/install.'),
        repo_root: str = typer.Option(
            '',
            '--repo-root',
            help='Repository root override. Defaults to the current script checkout root.',
        ),
        python_cmd: str = typer.Option(
            sys.executable,
            '--python',
            help='Python executable used for pip installs or uv target selection.',
        ),
        installer: str = typer.Option(
            'pip',
            '--installer',
            help='Installer backend to use.',
        ),
        require_lock: bool = typer.Option(
            False, '--require-lock', help='Fail unless the matching .lock file exists.'
        ),
        prefer_txt: bool = typer.Option(
            False, '--prefer-txt', help='Prefer the .txt manifest even when a lockfile exists.'
        ),
        upgrade_pip: bool = typer.Option(
            False, '--upgrade-pip', help='Upgrade pip before installing requirements.'
        ),
        print_path: bool = typer.Option(
            False,
            '--print-path',
            help='Print the resolved requirements path before any install commands run.',
        ),
        dry_run: bool = dry_run_option(
            help_text='Print the commands that would run without executing them.'
        ),
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Resolve and install one requirements group."""
        return run_local_prepared_command(locals(), runner=requirements_control.run_command)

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

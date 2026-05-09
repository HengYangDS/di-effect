"""Workspace branch cleanup command.

Responsibility: Bind branch cleanup runtime to the public command plane.
Usage: Run through ``di-effect repo workspace clean-branches``.
Boundary: CLI parsing only; cleanup semantics live in ``repo.workspace.branch_cleanup``.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime_support.contracts.surface import quiet_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.workspace.branch_cleanup import run_branch_cleanup

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Delete merged local branch residue outside protected and active worktree branches.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    dry_run: bool = dry_run_option(help_text='Print branches without deleting them.'),
    quiet: bool = quiet_option(help_text='Suppress no-op output.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Clean merged local branch residue from the current repository."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object) -> int:
    return run_branch_cleanup(
        repo_root(),
        dry_run=bool(getattr(args, 'dry_run', False)),
        quiet=bool(getattr(args, 'quiet', False)),
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

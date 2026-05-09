"""Git setup command.

Responsibility: Configure tracked git hooks, fetch pruning, and optional maintenance.
Usage: Run through ``di-effect repo workspace setup-git``.
Boundary: Mutates only git configuration for the current repository.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Configure git hooks, prune defaults, and maintenance for this repo.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    global_prune: bool = typer.Option(
        False,
        '--global-prune',
        help='Also set global fetch.prune and fetch.pruneTags.',
    ),
    skip_maintenance_register: bool = typer.Option(
        False,
        '--skip-maintenance-register',
        help='Skip git maintenance register.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Apply tracked git setup defaults for the current repo."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Public API
# ============================================================================


def setup_git_workspace(
    *,
    root: Path,
    global_prune: bool = False,
    skip_maintenance_register: bool = False,
) -> int:
    """Apply tracked git setup defaults for one repository root."""
    root_path = Path(root).resolve()
    _configure_local(root_path)
    if global_prune:
        _configure_global()
    if not skip_maintenance_register:
        _register_maintenance(root_path)
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object) -> int:
    return setup_git_workspace(
        root=repo_root(),
        global_prune=bool(getattr(args, 'global_prune', False)),
        skip_maintenance_register=bool(getattr(args, 'skip_maintenance_register', False)),
    )


def _configure_local(root: Path) -> None:
    root_text = str(root)
    run_command(['git', '-C', root_text, 'config', '--local', 'core.hooksPath', '.githooks'])
    run_command(['git', '-C', root_text, 'config', '--local', 'fetch.prune', 'true'])
    run_command(['git', '-C', root_text, 'config', '--local', 'fetch.pruneTags', 'true'])


def _configure_global() -> None:
    run_command(['git', 'config', '--global', 'fetch.prune', 'true'])
    run_command(['git', 'config', '--global', 'fetch.pruneTags', 'true'])


def _register_maintenance(root: Path) -> None:
    run_command(['git', '-C', str(root), 'maintenance', 'register'], check=False)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

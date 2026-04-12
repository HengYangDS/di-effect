"""Git setup command.

Responsibility: Configure git hooks, prune defaults, and maintenance for the repo.
Usage: Run via python -m scripts.git.setup.
Boundary: No repo state beyond git config/maintenance commands.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'main',
]

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Configure git hooks, prune defaults, and maintenance for this repo.',
    add_completion=False,
)


@app.command()
def run_cli(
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
    """Apply git hook and prune defaults for the current repo."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        global_prune=global_prune,
        skip_maintenance_register=skip_maintenance_register,
    )
    root = str(repo_root())
    _configure_local(root)
    if args.global_prune:
        _configure_global()
    if not args.skip_maintenance_register:
        _register_maintenance(root)

    return 0


# ============================================================================
# Helpers
# ============================================================================


def _run_cmd(args: Sequence[str], check: bool = True) -> None:
    """Run cmd."""
    run_command(args, check=check)
<<<<<<< HEAD
||||||| cdf0a5b61


def _get_repo_root() -> str:
    """Get repo root."""
    result = run_command(
        ['git', 'rev-parse', '--show-toplevel'],
        check=True,
        capture_output=True,
    )
    return result.stdout.strip()


=======


>>>>>>> dev
def _configure_local(root: str) -> None:
    """Configure local."""
    _run_cmd(['git', '-C', root, 'config', '--local', 'core.hooksPath', '.githooks'])
    _run_cmd(['git', '-C', root, 'config', '--local', 'fetch.prune', 'true'])
    _run_cmd(['git', '-C', root, 'config', '--local', 'fetch.pruneTags', 'true'])


def _configure_global() -> None:
    """Configure global."""
    _run_cmd(['git', 'config', '--global', 'fetch.prune', 'true'])
    _run_cmd(['git', 'config', '--global', 'fetch.pruneTags', 'true'])


def _register_maintenance(root: str) -> None:
    """Register maintenance."""
    run_command(['git', '-C', root, 'maintenance', 'register'], check=False)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

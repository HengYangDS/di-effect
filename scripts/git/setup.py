"""Git setup command.

Responsibility: Configure git hooks, prune defaults, maintenance, and workspace doctor for the repo.
Usage: Run via python -m scripts.git.setup.
Boundary: local git configuration plus non-publishing workspace validation only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command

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
    help='Configure git hooks, prune defaults, maintenance, and workspace doctor for this repo.',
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
    workspace_doctor: bool = typer.Option(
        True,
        '--workspace-doctor/--skip-workspace-doctor',
        help='Run the canonical workspace doctor after git setup.',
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
    """Apply git setup defaults for the current repo."""
    args = SimpleNamespace(
        global_prune=global_prune,
        workspace_doctor=workspace_doctor,
        skip_maintenance_register=skip_maintenance_register,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = _get_repo_root()
    _apply_setup(
        root,
        global_prune=bool(args.global_prune),
        workspace_doctor=bool(args.workspace_doctor),
        skip_maintenance_register=bool(args.skip_maintenance_register),
    )

    return 0


# ============================================================================
# Helpers
# ============================================================================


def _run_cmd(args: Sequence[str], check: bool = True, cwd: Optional[str] = None) -> None:
    """Run cmd."""
    resolved_cwd = Path(cwd) if cwd else None
    run_command(args, check=check, cwd=resolved_cwd)


def _get_repo_root() -> str:
    """Get repo root."""
    result = run_command(
        ['git', 'rev-parse', '--show-toplevel'],
        check=True,
        capture_output=True,
    )
    return result.stdout.strip()


def _apply_setup(
    root: str,
    *,
    global_prune: bool,
    workspace_doctor: bool,
    skip_maintenance_register: bool,
) -> None:
    """Apply git setup and optionally validate the local workspace contract."""
    _configure_local(root)
    if global_prune:
        _configure_global()
    if not skip_maintenance_register:
        _register_maintenance(root)
    if workspace_doctor:
        _doctor_workspace(root)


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


def _doctor_workspace(root: str) -> None:
    """Run the canonical workspace doctor from the configured repo root."""
    _run_cmd(
        [
            sys.executable,
            '-m',
            'scripts.ops.bootstrap_local_workspace',
            'doctor',
        ],
        cwd=root,
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

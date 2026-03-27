"""Apply the tracked PyCharm template to a local IDE settings directory."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


_DEFAULTS = SimpleNamespace(
    check=False,
    ide_dir='.idea',
    ruff_mode=None,
    ruff_path=None,
    mypy_path=None,
    run_on_save=False,
    no_run_on_save=False,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Apply the PyCharm IDE template to .idea.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(
        _DEFAULTS.check,
        '--check',
        help='Check IDE settings alignment without writing changes.',
    ),
    ide_dir: str = typer.Option(
        _DEFAULTS.ide_dir,
        '--ide-dir',
        help='IDE settings directory.',
    ),
    ruff_mode: Optional[str] = typer.Option(
        _DEFAULTS.ruff_mode,
        '--ruff-mode',
        help='Ruff mode override.',
    ),
    ruff_path: Optional[str] = typer.Option(
        _DEFAULTS.ruff_path,
        '--ruff-path',
        help='Ruff binary path override.',
    ),
    mypy_path: Optional[str] = typer.Option(
        _DEFAULTS.mypy_path,
        '--mypy-path',
        help='Mypy binary path override.',
    ),
    run_on_save: bool = typer.Option(
        _DEFAULTS.run_on_save,
        '--run-on-save',
        help='Enable run-on-save for IDE tools.',
    ),
    no_run_on_save: bool = typer.Option(
        _DEFAULTS.no_run_on_save,
        '--no-run-on-save',
        help='Disable run-on-save for IDE tools.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        check=check,
        ide_dir=ide_dir,
        ruff_mode=ruff_mode,
        ruff_path=ruff_path,
        mypy_path=mypy_path,
        run_on_save=run_on_save,
        no_run_on_save=no_run_on_save,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run."""
    root = repo_root()
    if args.run_on_save and args.no_run_on_save:
        emit_line('Cannot set both --run-on-save and --no-run-on-save.', file=sys.stderr)
        return 2
    command = [
        sys.executable,
        'scripts/sync/sync_ide_settings.py',
        '--ide-dir',
        args.ide_dir,
    ]
    if args.check:
        command.append('--check')
    if args.ruff_mode:
        command.extend(['--ruff-mode', args.ruff_mode])
    if args.ruff_path:
        command.extend(['--ruff-path', args.ruff_path])
    if args.mypy_path:
        command.extend(['--mypy-path', args.mypy_path])
    if args.run_on_save:
        command.append('--run-on-save')
    if args.no_run_on_save:
        command.append('--no-run-on-save')
    return run_labeled_command('Applying IDE settings template', command, cwd=root)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

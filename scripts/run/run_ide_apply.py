"""Apply the tracked PyCharm template to a local IDE settings directory."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

app = typer.Typer(help='Apply the PyCharm IDE template to .idea.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    ide_dir: str = typer.Option('.idea', '--ide-dir', help='Target IDE settings directory.'),
    ruff_mode: Optional[str] = typer.Option(
        None, '--ruff-mode', help='Ruff mode: global or project.'
    ),
    ruff_path: Optional[str] = typer.Option(
        None, '--ruff-path', help='Ruff executable path (global mode only).'
    ),
    mypy_path: Optional[str] = typer.Option(
        None, '--mypy-path', help='Mypy executable path (overrides project SDK).'
    ),
    run_on_save: bool = typer.Option(False, '--run-on-save', help='Enable Ruff run on save.'),
    no_run_on_save: bool = typer.Option(
        False, '--no-run-on-save', help='Disable Ruff run on save.'
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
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


def _run(args: SimpleNamespace) -> int:
    root = repo_root()
    if args.run_on_save and args.no_run_on_save:
        print('Cannot set both --run-on-save and --no-run-on-save.', file=sys.stderr)
        return 2
    command = [
        sys.executable,
        'scripts/sync/sync_ide_settings.py',
        '--ide-dir',
        args.ide_dir,
    ]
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
    result = subprocess.run(command, cwd=str(root), check=False)
    return result.returncode


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================


if __name__ == '__main__':
    raise SystemExit(main())

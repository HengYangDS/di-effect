"""Run Import Linter with repo-standard configuration."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._lint_paths import IMPORT_LINTER_CONFIG
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import format_path
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_CONFIG = SCRIPT_ROOT / IMPORT_LINTER_CONFIG
DEFAULT_CACHE_DIR = SCRIPT_ROOT / 'var' / 'cache' / 'import-linter'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run Import Linter with repo defaults.', add_completion=False)

_CONFIG_OPTION = typer.Option(
    DEFAULT_CONFIG,
    '--import-linter-config',
    help='Import Linter config path.',
)
_CONTRACT_OPTION = typer.Option(
    None,
    '--contract',
    help='Limit to specific contract(s).',
)
_CACHE_DIR_OPTION = typer.Option(
    DEFAULT_CACHE_DIR,
    '--cache-dir',
    help='Cache directory for Import Linter.',
)
_CACHE_OPTION = typer.Option(
    True,
    '--cache/--no-cache',
    help='Enable Import Linter cache.',
)


@app.command()
def run(
    ctx: typer.Context,
    config: Path = _CONFIG_OPTION,
    contract: Optional[List[str]] = _CONTRACT_OPTION,
    cache_dir: Path = _CACHE_DIR_OPTION,
    cache: bool = _CACHE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        config=config,
        contract=contract,
        cache_dir=cache_dir,
        cache=cache,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    config_file = Path(args.config).resolve()
    if not config_file.exists():
        typer.echo(f'Config not found: {format_path(config_file, SCRIPT_ROOT)}')
        return 1

    command = shutil.which('lint-imports')
    if not command:
        typer.echo('lint-imports is not available. Install import-linter first.')
        return 1

    env = apply_pythonpath()
    args_list = [command, '--config', str(config_file)]
    if args.cache:
        cache_root = Path(args.cache_dir).resolve()
        cache_root.mkdir(parents=True, exist_ok=True)
        args_list.extend(['--cache-dir', str(cache_root)])
    else:
        args_list.append('--no-cache')
    if args.contract:
        for name in args.contract:
            args_list.extend(['--contract', name])

    return subprocess.run(args_list, check=False, env=env).returncode


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

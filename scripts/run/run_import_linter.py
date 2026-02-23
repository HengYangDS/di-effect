"""Run Import Linter with repo-standard configuration."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
from pathlib import Path
from typing import List
from typing import Optional

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import format_path
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_CONFIG = SCRIPT_ROOT / '.config' / 'lint' / 'import-linter' / 'import-linter.ini'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run Import Linter with repo defaults.', add_completion=False)

_CONFIG_OPTION = typer.Option(
    DEFAULT_CONFIG,
    '--config',
    help='Import Linter config path.',
)
_CONTRACT_OPTION = typer.Option(
    None,
    '--contract',
    help='Limit to specific contract(s).',
)


@app.command()
def run(
    config: Path = _CONFIG_OPTION,
    contract: Optional[List[str]] = _CONTRACT_OPTION,
) -> int:
    config_path = config.resolve()
    if not config_path.exists():
        typer.echo(f'Config not found: {format_path(config_path, SCRIPT_ROOT)}')
        return 1

    command = shutil.which('lint-imports')
    if not command:
        typer.echo('lint-imports is not available. Install import-linter first.')
        return 1

    env = apply_pythonpath()
    args = [command, '--config', str(config_path)]
    if contract:
        for name in contract:
            args.extend(['--contract', name])

    return subprocess.run(args, check=False, env=env).returncode


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

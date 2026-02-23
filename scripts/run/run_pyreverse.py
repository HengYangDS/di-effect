"""Run Pyreverse for architecture diagrams."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
from pathlib import Path
from typing import List

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import format_path
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'diagrams' / 'pyreverse'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run Pyreverse with repo defaults.', add_completion=False)

_PACKAGES_ARG = typer.Argument(
    ...,
    help='Package(s) or module(s) to analyze.',
)
_OUTPUT_DIR_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output-dir',
    help='Output directory for diagrams.',
)
_PROJECT_OPTION = typer.Option(
    'di-effect',
    '--project',
    help='Project name used in diagram titles.',
)
_FORMAT_OPTION = typer.Option(
    'mmd',
    '--format',
    '-o',
    help='Output format (mmd for Mermaid).',
)


@app.command()
def run(
    packages: List[str] = _PACKAGES_ARG,
    output_dir: Path = _OUTPUT_DIR_OPTION,
    project: str = _PROJECT_OPTION,
    format: str = _FORMAT_OPTION,
) -> int:
    output_path = output_dir.resolve()
    output_path.mkdir(parents=True, exist_ok=True)

    command = shutil.which('pyreverse')
    if not command:
        typer.echo('pyreverse is not available. Install pylint first.')
        return 1

    env = apply_pythonpath()
    args = [
        command,
        '-o',
        format,
        '-p',
        project,
        '-d',
        str(output_path),
        *packages,
    ]

    typer.echo(f'Output: {format_path(output_path, SCRIPT_ROOT)}')
    return subprocess.run(args, check=False, env=env).returncode


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

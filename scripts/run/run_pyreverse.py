"""Run Pyreverse for architecture diagrams."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import ensure_output_dir
from scripts._shared._script_utils import format_path
from scripts._shared._tooling import require_executable
from scripts._shared._tooling import run_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'artifacts' / 'diagrams' / 'pyreverse'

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
    ctx: typer.Context,
    packages: List[str] = _PACKAGES_ARG,
    output_dir: Path = _OUTPUT_DIR_OPTION,
    project: str = _PROJECT_OPTION,
    format: str = _FORMAT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        packages=packages,
        output_dir=output_dir,
        project=project,
        format=format,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    output_path = ensure_output_dir(args.output_dir)

    command = require_executable('pyreverse', install_hint='Install pylint first.')
    if not command:
        return 1

    env = apply_pythonpath()
    args = [
        command,
        '-o',
        args.format,
        '-p',
        args.project,
        '-d',
        str(output_path),
        *args.packages,
    ]

    emit_line(f'Output: {format_path(output_path, SCRIPT_ROOT)}')
    return run_command(args, env=env).returncode


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

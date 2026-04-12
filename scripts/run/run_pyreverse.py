"""Run Pyreverse for architecture diagrams."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.diagrams_artifact_defaults import DIAGRAMS_PYREVERSE_DIR
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_dir
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / Path(DIAGRAMS_PYREVERSE_DIR)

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
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        packages=packages,
        output_dir=output_dir,
        project=project,
        format=format,
    )
    return _run(args)


def _run(args) -> int:
    """Execute the prepared command."""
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
    return run_labeled_command('Running pyreverse', args, cwd=SCRIPT_ROOT, env=env)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

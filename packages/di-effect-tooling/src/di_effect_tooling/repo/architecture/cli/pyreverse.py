"""Package-owned CLI surface for pyreverse architecture graphs.

Responsibility: expose the canonical pyreverse CLI surface and emit concise terminal summaries.
Usage: invoke via `di-effect repo architecture pyreverse`.
Boundary: CLI/reporting only; external command execution lives in sibling runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.architecture.runtime.pyreverse import run_pyreverse
from di_effect_tooling.repo.artifact_defaults import DIAGRAMS_PYREVERSE_DIR
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT = Path(DIAGRAMS_PYREVERSE_DIR)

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


@app.command('run')
def run_command(
    ctx: typer.Context,
    packages: List[str] = _PACKAGES_ARG,
    output_dir: Path = _OUTPUT_DIR_OPTION,
    project: str = _PROJECT_OPTION,
    output_format: str = _FORMAT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute pyreverse graph generation."""
    root = repo_root()
    result = run_pyreverse(
        root=root,
        packages=[str(item) for item in args.packages],
        output_dir=resolve_repo_path(root, str(args.output_dir)),
        project=str(args.project),
        output_format=str(args.output_format),
    )
    if result is None:
        return 1
    exit_code, output_path = result
    emit_line(f'Output: {format_path(output_path, root)}')
    return exit_code


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

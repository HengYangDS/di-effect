"""Package-owned CLI runtime for pydeps architecture graphs.

Responsibility: expose the canonical pydeps CLI surface and emit concise terminal summaries.
Usage: invoke from root command-plane bindings, stable script projections, or higher-level package
orchestration.
Boundary: CLI/reporting only; external command execution lives in sibling runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.options import true_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.repo.architecture.runtime.pydeps import run_pydeps
from di_effect_tooling.repo.artifact_defaults import DIAGRAMS_PYDEPS_DOT
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_DOT_OUTPUT = Path(DIAGRAMS_PYDEPS_DOT)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run pydeps with repo defaults.', add_completion=False)

_TARGETS_ARG = typer.Argument(
    ...,
    help='Modules or paths to analyze.',
)

_DOT_OUTPUT_OPTION = typer.Option(
    DEFAULT_DOT_OUTPUT,
    '--dot-output',
    help='Dot output path.',
)

_NO_OUTPUT_OPTION = true_option(
    '--no-output/--render',
    help='Disable rendered output files.',
)

_NO_SHOW_OPTION = true_option(
    '--no-show/--show',
    help='Disable viewer launch.',
)

_PYLIB_OPTION = false_option(
    '--pylib',
    help='Include stdlib modules in the graph.',
)

_MAX_BACON_OPTION = typer.Option(
    None,
    '--max-bacon',
    help='Limit dependency depth (Bacon number).',
)

_MAX_MODULE_DEPTH_OPTION = typer.Option(
    None,
    '--max-module-depth',
    help='Limit module depth in the graph.',
)


@app.command('run')
def run_command(
    ctx: typer.Context,
    targets: list[str] = _TARGETS_ARG,
    dot_output: Path = _DOT_OUTPUT_OPTION,
    *,
    no_output: bool = _NO_OUTPUT_OPTION,
    no_show: bool = _NO_SHOW_OPTION,
    pylib: bool = _PYLIB_OPTION,
    max_bacon: int | None = _MAX_BACON_OPTION,
    max_module_depth: int | None = _MAX_MODULE_DEPTH_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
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
    """Execute pydeps graph generation."""
    root = repo_root()
    dot_output = resolve_repo_path(root, str(args.dot_output))
    result = run_pydeps(
        root=root,
        targets=[str(item) for item in args.targets],
        dot_output=dot_output,
        no_output=bool(args.no_output),
        no_show=bool(args.no_show),
        pylib=bool(args.pylib),
        max_bacon=args.max_bacon,
        max_module_depth=args.max_module_depth,
    )
    if result is None:
        return 1
    exit_code, output_path = result
    emit_line(f'Dot: {format_path(output_path, root)}')
    return exit_code


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

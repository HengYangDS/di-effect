"""Package-owned CLI surface for pyan architecture graphs.

Responsibility: expose the canonical pyan CLI surface and emit concise terminal summaries.
Usage: invoke via `di-effect repo architecture pyan`.
Boundary: CLI/reporting only; file scanning and graph generation live in sibling runtime modules.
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
from di_effect_tooling.repo.architecture.runtime.pyan import build_call_graph_artifact
from di_effect_tooling.repo.artifact_defaults import DIAGRAMS_PYAN_CALL_GRAPH_DOT
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT = Path(DIAGRAMS_PYAN_CALL_GRAPH_DOT)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run pyan call graph generation.', add_completion=False)

_TARGETS_ARG = typer.Argument(
    ...,
    help='Files or directories to analyze.',
)

_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    '-o',
    help='Output file path.',
)

_FORMAT_OPTION = typer.Option(
    'dot',
    '--format',
    help='Output format (dot, svg, html).',
)

_USES_OPTION = typer.Option(
    True,
    '--uses/--no-uses',
    help='Include uses edges.',
)

_DEFINES_OPTION = typer.Option(
    False,
    '--defines/--no-defines',
    help='Include defines edges.',
)

_GROUPED_OPTION = typer.Option(
    True,
    '--grouped/--no-grouped',
    help='Group nodes by module.',
)

_COLORED_OPTION = typer.Option(
    True,
    '--colored/--no-colored',
    help='Color nodes by module.',
)

_ANNOTATED_OPTION = typer.Option(
    True,
    '--annotated/--no-annotated',
    help='Annotate nodes with file paths.',
)

_EXCLUDE_OPTION = typer.Option(
    None,
    '--exclude',
    help='Glob pattern(s) to exclude from analysis.',
)


@app.command('run')
def run_command(
    ctx: typer.Context,
    targets: List[Path] = _TARGETS_ARG,
    output: Path = _OUTPUT_OPTION,
    output_format: str = _FORMAT_OPTION,
    uses: bool = _USES_OPTION,
    defines: bool = _DEFINES_OPTION,
    grouped: bool = _GROUPED_OPTION,
    colored: bool = _COLORED_OPTION,
    annotated: bool = _ANNOTATED_OPTION,
    exclude: Optional[List[str]] = _EXCLUDE_OPTION,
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
    """Execute pyan call-graph generation."""
    root = repo_root()
    try:
        result = build_call_graph_artifact(
            targets=[resolve_repo_path(root, str(path)) for path in args.targets],
            output=resolve_repo_path(root, str(args.output)),
            output_format=str(args.output_format),
            uses=bool(args.uses),
            defines=bool(args.defines),
            grouped=bool(args.grouped),
            colored=bool(args.colored),
            annotated=bool(args.annotated),
            exclude=[str(item) for item in (args.exclude or ())],
        )
    except RuntimeError as exc:
        emit_line(str(exc))
        return 1

    emit_line('Output: {}'.format(format_path(result['output'], root)))
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

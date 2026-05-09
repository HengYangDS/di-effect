"""Package-owned CLI surface for grimp architecture graphs.

Responsibility: expose the canonical grimp CLI surface and emit concise terminal summaries.
Usage: invoke via `di-effect repo architecture grimp`.
Boundary: CLI/reporting only; graph construction lives in sibling runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.cache import cache_option
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.architecture.runtime.grimp import build_import_graph_artifacts
from di_effect_tooling.repo.artifact_defaults import DIAGRAMS_GRIMP_IMPORT_GRAPH_JSON
from di_effect_tooling.repo.paths.resolution import resolve_optional_repo_path
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT = Path(DIAGRAMS_GRIMP_IMPORT_GRAPH_JSON)
DEFAULT_CACHE_DIR = Path('var/cache/grimp')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Build Grimp import graphs for repo modules.', add_completion=False)

_PACKAGES_ARG = typer.Argument(
    ...,
    help='Package(s) or module(s) to analyze.',
)

_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    help='Output JSON path.',
)

_INCLUDE_EXTERNAL_OPTION = typer.Option(
    False,
    '--include-external',
    help='Include external packages in graph.',
)

_INCLUDE_TYPE_CHECKING_OPTION = typer.Option(
    False,
    '--include-type-checking',
    help='Include TYPE_CHECKING-only imports.',
)

_CACHE_OPTION = cache_option('Enable grimp cache.', default=True)

_CACHE_DIR_OPTION = typer.Option(
    DEFAULT_CACHE_DIR,
    '--cache-dir',
    help='Cache directory (when --cache).',
)

_MERMAID_OPTION = typer.Option(
    None,
    '--mermaid',
    help='Optional Mermaid output file path.',
)

_GRAPHVIZ_OPTION = typer.Option(
    None,
    '--graphviz',
    '--dot',
    help='Optional GraphViz output file path.',
)


@app.command('run')
def run_command(
    ctx: typer.Context,
    packages: List[str] = _PACKAGES_ARG,
    output: Path = _OUTPUT_OPTION,
    include_external: bool = _INCLUDE_EXTERNAL_OPTION,
    include_type_checking: bool = _INCLUDE_TYPE_CHECKING_OPTION,
    cache: bool = _CACHE_OPTION,
    cache_dir: Path = _CACHE_DIR_OPTION,
    mermaid: Optional[Path] = _MERMAID_OPTION,
    graphviz: Optional[Path] = _GRAPHVIZ_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Build grimp import graphs and optional diagrams."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute grimp graph generation."""
    root = repo_root()
    try:
        result = build_import_graph_artifacts(
            packages=[str(item) for item in args.packages],
            output=resolve_repo_path(root, str(args.output)),
            include_external=bool(args.include_external),
            include_type_checking=bool(args.include_type_checking),
            cache=bool(args.cache),
            cache_dir=resolve_repo_path(root, str(args.cache_dir)),
            mermaid=_optional_repo_path(root, args.mermaid),
            graphviz=_optional_repo_path(root, args.graphviz),
        )
    except RuntimeError as exc:
        emit_line(str(exc))
        return 1

    raw_payload = result.get('payload')
    if not isinstance(raw_payload, dict):
        emit_line('Invalid grimp result payload.')
        return 1
    payload = cast(Mapping[str, object], raw_payload)
    output_path = result.get('output')
    if not isinstance(output_path, Path):
        emit_line('Invalid grimp output path.')
        return 1
    mermaid_path = result.get('mermaid')
    graphviz_path = result.get('graphviz')
    if isinstance(mermaid_path, Path):
        emit_line(f'Mermaid: {format_path(mermaid_path, root)}')
    if isinstance(graphviz_path, Path):
        emit_line(f'GraphViz: {format_path(graphviz_path, root)}')
    emit_line('Modules: {}'.format(payload.get('module_count', 0)))
    emit_line('Imports: {}'.format(payload.get('import_count', 0)))
    emit_line(f'Output: {format_path(output_path, root)}')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _optional_repo_path(root: Path, value: object) -> Optional[Path]:
    if value in (None, ''):
        return None
    return resolve_optional_repo_path(root, str(value))


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

"""Build Grimp import graphs for repo modules."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.diagrams_artifact_defaults import DIAGRAMS_GRIMP_IMPORT_GRAPH_JSON
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_dir
from di_effect_tooling.repo.paths.output import ensure_output_file

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / Path(DIAGRAMS_GRIMP_IMPORT_GRAPH_JSON)
DEFAULT_CACHE_DIR = SCRIPT_ROOT / 'var' / 'cache' / 'grimp'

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
_CACHE_OPTION = typer.Option(
    True,
    '--cache/--no-cache',
    help='Enable grimp cache.',
)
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


@app.command()
def run(  # noqa: PLR0913 - CLI options surface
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
    """Build grimp import graphs and optional diagrams.

    Args:
        ctx: Typer context.
        packages: Package or module names to analyze.
        output: Output JSON path.
        include_external: Include external packages in the graph.
        include_type_checking: Include TYPE_CHECKING-only imports.
        cache: Whether to enable the grimp cache.
        cache_dir: Cache directory to use when caching.
        mermaid: Optional Mermaid output path.
        graphviz: Optional GraphViz output path.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        packages=packages,
        output=output,
        include_external=include_external,
        include_type_checking=include_type_checking,
        cache=cache,
        cache_dir=cache_dir,
        mermaid=mermaid,
        graphviz=graphviz,
    )
    return _run(args)


def _run(args) -> int:
    """Execute the prepared command."""
    grimp = _load_grimp()
    if grimp is None:
        emit_line('grimp is not available. Install grimp first.')
        return 1

    output_path = ensure_output_file(args.output)

    cache_root = ensure_output_dir(args.cache_dir) if args.cache else None

    graph = grimp.build_graph(
        *args.packages,
        include_external_packages=args.include_external,
        exclude_type_checking_imports=not args.include_type_checking,
        cache_dir=str(cache_root) if cache_root else None,
    )

    payload = _build_payload(graph, args)
    write_json_document(
        output_path,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
    )

    if args.mermaid:
        mermaid_path = ensure_output_file(args.mermaid)
        write_text(
            mermaid_path, _render_mermaid(payload['modules'], payload['edges']), encoding='utf-8'
        )
        emit_line(f'Mermaid: {format_path(mermaid_path, SCRIPT_ROOT)}')

    if args.graphviz:
        graphviz_path = ensure_output_file(args.graphviz)
        write_text(
            graphviz_path, _render_dot(payload['modules'], payload['edges']), encoding='utf-8'
        )
        emit_line(f'GraphViz: {format_path(graphviz_path, SCRIPT_ROOT)}')

    emit_line(f'Modules: {payload["module_count"]}')
    emit_line(f'Imports: {graph.count_imports()}')
    emit_line(f'Output: {format_path(output_path, SCRIPT_ROOT)}')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _load_grimp() -> Optional[Any]:
    """Return the grimp module if available."""
    try:
        import grimp  # type: ignore
    except ImportError:
        return None
    return grimp


def _build_edges(graph) -> List[Dict[str, str]]:
    """Build edge records from the grimp graph."""
    edges: List[Dict[str, str]] = []
    for module in sorted(graph.modules):
        for imported in sorted(graph.find_modules_directly_imported_by(module)):
            edges.append({'importer': module, 'imported': imported})
    return edges


def _build_payload(graph, args: SimpleNamespace) -> Dict[str, Any]:
    """Build the JSON payload for the graph output."""
    modules = sorted(graph.modules)
    return {
        'packages': args.packages,
        'module_count': len(modules),
        'import_count': graph.count_imports(),
        'include_external': args.include_external,
        'include_type_checking': args.include_type_checking,
        'modules': modules,
        'edges': _build_edges(graph),
    }


def _escape_mermaid_label(label: str) -> str:
    """Escape a module name for Mermaid labels."""
    return label.replace('"', '\\"')


def _render_mermaid(modules: List[str], edges: List[Dict[str, str]]) -> str:
    """Render a Mermaid flowchart for the import graph."""
    node_map = {module: f'm{index}' for index, module in enumerate(modules, start=1)}
    lines = ['flowchart LR']
    for module in modules:
        node_id = node_map[module]
        label = _escape_mermaid_label(module)
        lines.append(f'    {node_id}["{label}"]')
    for edge in edges:
        importer = node_map[edge['importer']]
        imported = node_map[edge['imported']]
        lines.append(f'    {importer} --> {imported}')
    return '\n'.join(lines) + '\n'


def _render_dot(modules: List[str], edges: List[Dict[str, str]]) -> str:
    """Render a GraphViz dot graph for the import graph."""
    lines = ['digraph import_graph {', '  rankdir=LR;', '  node [shape=box];']
    for module in modules:
        lines.append(f'  "{module}";')
    for edge in edges:
        lines.append(f'  "{edge["importer"]}" -> "{edge["imported"]}";')
    lines.append('}')
    return '\n'.join(lines) + '\n'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

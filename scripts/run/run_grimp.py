"""Build Grimp import graphs for repo modules."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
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
from scripts._shared._script_utils import format_path

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'artifacts' / 'diagrams' / 'grimp' / 'import-graph.json'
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
    args = SimpleNamespace(
        packages=packages,
        output=output,
        include_external=include_external,
        include_type_checking=include_type_checking,
        cache=cache,
        cache_dir=cache_dir,
        mermaid=mermaid,
        graphviz=graphviz,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    grimp = _load_grimp()
    if grimp is None:
        emit_line('grimp is not available. Install grimp first.')
        return 1

    output_path = Path(args.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    cache_root = Path(args.cache_dir).resolve() if args.cache else None
    if cache_root:
        cache_root.mkdir(parents=True, exist_ok=True)

    graph = grimp.build_graph(
        *args.packages,
        include_external_packages=args.include_external,
        exclude_type_checking_imports=not args.include_type_checking,
        cache_dir=str(cache_root) if cache_root else None,
    )

    payload = _build_payload(graph, args)
    output_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
    )

    if args.mermaid:
        mermaid_path = Path(args.mermaid).resolve()
        mermaid_path.parent.mkdir(parents=True, exist_ok=True)
        mermaid_path.write_text(
            _render_mermaid(payload['modules'], payload['edges']),
            encoding='utf-8',
        )
        emit_line(f'Mermaid: {format_path(mermaid_path, SCRIPT_ROOT)}')

    if args.graphviz:
        graphviz_path = Path(args.graphviz).resolve()
        graphviz_path.parent.mkdir(parents=True, exist_ok=True)
        graphviz_path.write_text(
            _render_dot(payload['modules'], payload['edges']),
            encoding='utf-8',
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
    try:
        import grimp  # type: ignore
    except ImportError:
        return None
    return grimp


def _build_edges(graph) -> List[Dict[str, str]]:
    edges: List[Dict[str, str]] = []
    for module in sorted(graph.modules):
        for imported in sorted(graph.find_modules_directly_imported_by(module)):
            edges.append({'importer': module, 'imported': imported})
    return edges


def _build_payload(graph, args: SimpleNamespace) -> Dict[str, Any]:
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
    return label.replace('"', '\\"')


def _render_mermaid(modules: List[str], edges: List[Dict[str, str]]) -> str:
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
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

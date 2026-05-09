"""Grimp runtime for architecture graph generation.

Responsibility: build import-graph artifacts from grimp and persist canonical graph outputs.
Usage: call `build_import_graph_artifacts(...)` from package CLI modules.
Boundary: local filesystem plus optional grimp import only; terminal output belongs in CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import cast

from typing_extensions import Protocol
from typing_extensions import TypedDict

from di_effect_tooling.repo.paths.output import ensure_output_dir
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_path
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Public API
# ============================================================================


def build_import_graph_artifacts(
    *,
    packages: Sequence[str],
    output: Path,
    include_external: bool,
    include_type_checking: bool,
    cache: bool,
    cache_dir: Path,
    mermaid: Optional[Path],
    graphviz: Optional[Path],
) -> '_ImportGraphArtifacts':
    """Build grimp graph artifacts and return a result payload."""
    grimp = _load_grimp()
    if grimp is None:
        raise RuntimeError('grimp is not available. Install grimp first.')

    cache_root = ensure_output_dir(cache_dir) if cache else None
    graph = grimp.build_graph(
        *tuple(packages),
        include_external_packages=include_external,
        exclude_type_checking_imports=not include_type_checking,
        cache_dir=str(cache_root) if cache_root is not None else None,
    )

    payload = _build_payload(
        graph,
        packages=packages,
        include_external=include_external,
        include_type_checking=include_type_checking,
    )
    output_path = write_json_mapping_path(
        output,
        cast(Mapping[str, object], payload),
        encoding='utf-8',
    )
    modules = payload['modules']
    edges = payload['edges']

    mermaid_path = _write_optional_graph_text(
        mermaid,
        _render_mermaid(modules, edges),
    )
    graphviz_path = _write_optional_graph_text(
        graphviz,
        _render_dot(modules, edges),
    )
    artifacts: _ImportGraphArtifacts = {
        'payload': payload,
        'output': output_path,
        'mermaid': mermaid_path,
        'graphviz': graphviz_path,
    }
    return artifacts


# ============================================================================
# Private Helpers
# ============================================================================


class _ImportEdge(TypedDict):
    importer: str
    imported: str


class _ImportGraphPayload(TypedDict):
    packages: List[str]
    module_count: int
    import_count: int
    include_external: bool
    include_type_checking: bool
    modules: List[str]
    edges: List[_ImportEdge]


class _ImportGraphArtifacts(TypedDict):
    payload: _ImportGraphPayload
    output: Path
    mermaid: Optional[Path]
    graphviz: Optional[Path]


class _GrimpGraph(Protocol):
    modules: Iterable[str]

    def find_modules_directly_imported_by(self, module: str) -> Iterable[str]:
        """Return modules imported directly by one module."""
        ...

    def count_imports(self) -> int:
        """Return the number of imports in the graph."""
        ...


class _GrimpModule(Protocol):
    def build_graph(
        self,
        *packages: str,
        include_external_packages: bool,
        exclude_type_checking_imports: bool,
        cache_dir: Optional[str],
    ) -> _GrimpGraph:
        """Build a grimp import graph."""
        ...


def _load_grimp() -> Optional[_GrimpModule]:
    try:
        import grimp
    except ImportError:
        return None
    return cast(_GrimpModule, grimp)


def _build_edges(graph: _GrimpGraph) -> List[_ImportEdge]:
    edges: List[_ImportEdge] = []
    for module in sorted(graph.modules):
        for imported in sorted(graph.find_modules_directly_imported_by(module)):
            edge: _ImportEdge = {'importer': module, 'imported': imported}
            edges.append(edge)
    return edges


def _build_payload(
    graph: _GrimpGraph,
    *,
    packages: Sequence[str],
    include_external: bool,
    include_type_checking: bool,
) -> _ImportGraphPayload:
    modules = sorted(graph.modules)
    payload: _ImportGraphPayload = {
        'packages': list(packages),
        'module_count': len(modules),
        'import_count': graph.count_imports(),
        'include_external': include_external,
        'include_type_checking': include_type_checking,
        'modules': modules,
        'edges': _build_edges(graph),
    }
    return payload


def _write_optional_graph_text(path: Optional[Path], content: str) -> Optional[Path]:
    if path is None:
        return None
    return write_text_path(path, content, encoding='utf-8')


def _escape_mermaid_label(label: str) -> str:
    return label.replace('"', '\\"')


def _render_mermaid(modules: List[str], edges: List[_ImportEdge]) -> str:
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


def _render_dot(modules: List[str], edges: List[_ImportEdge]) -> str:
    lines = ['digraph import_graph {', '  rankdir=LR;', '  node [shape=box];']
    for module in modules:
        lines.append(f'  "{module}";')
    for edge in edges:
        lines.append('  "{}" -> "{}";'.format(edge['importer'], edge['imported']))
    lines.append('}')
    return '\n'.join(lines) + '\n'

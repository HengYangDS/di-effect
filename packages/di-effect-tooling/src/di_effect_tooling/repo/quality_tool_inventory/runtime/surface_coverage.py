"""Quality-tool inventory surface-coverage collector."""

# ============================================================================
# Imports
# ============================================================================

import ast
from itertools import chain
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_core.graph.kernel.graph import GraphKernel
from di_effect_core.graph.kernel.models import GraphEdge
from di_effect_core.graph.kernel.models import GraphNode
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.metadata.inventory.discovery import is_noncanonical_cli_surface
from di_effect_tooling.repo.ci.template_policy import CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH
from di_effect_tooling.repo.ci.template_policy import CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH
from di_effect_tooling.repo.docs.governance.runbook_registry import load_runbook_cli_inventory
from di_effect_tooling.repo.docs.governance.runbook_registry import resolve_runbook_registry
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
from di_effect_tooling.repo.layout.githooks import GITHOOKS_DIRNAME
from di_effect_tooling.repo.quality_tool_inventory._surface_planes import (
    QUALITY_TOOL_CHECK_SOURCE_PREFIXES,
)
from di_effect_tooling.repo.quality_tool_inventory._surface_planes import (
    QUALITY_TOOL_RUN_SOURCE_PREFIXES,
)
from di_effect_tooling.repo.quality_tool_inventory.surface_paths import collect_repo_surface_paths
from di_effect_tooling.repo.quality_tool_inventory.surface_paths import resolve_repo_surface_path
from di_effect_tooling.repo.quality_tool_inventory.surface_refs import extract_repo_surface_refs
from di_effect_tooling.repo.quality_tool_inventory.text import mapping_rows
from di_effect_tooling.repo.quality_tool_inventory.text import safe_string
from di_effect_tooling.repo.quality_tool_inventory.text import string_list

# ============================================================================
# Types and Constants
# ============================================================================

_InventoryRefSpec = Tuple[str, str, str, str, bool]
_SURFACE_REFERENCE_NODE_KIND = 'surface'
_SURFACE_REFERENCE_RELATION = 'references'
_REPO_MODULE_PREFIXES = ('di_effect_tooling.repo.commands.', 'di_effect_cli.', 'di_effect_tooling.')

# ============================================================================
# Public API
# ============================================================================


def collect_surface_inventory(
    root: Path,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
) -> Dict[str, object]:
    """Collect surface coverage inventory for check and run entrypoints."""
    current_root = root
    surface_paths = tuple(sorted(collect_repo_surface_paths(current_root), key=str.lower))
    known_paths = set(surface_paths)
    packages_root = current_root / 'packages'
    if packages_root.is_dir():
        known_paths.update(
            path.relative_to(current_root).as_posix()
            for src_root in packages_root.glob('*/src')
            if src_root.is_dir()
            for path in src_root.rglob('*.py')
            if path.is_file() and _is_entrypoint_surface(path, stem_prefix='')
        )
    graph = _build_surface_reference_graph(current_root, surface_paths)
    githook_paths = [current_root / rel_path for rel_path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS]
    githooks_dir = current_root / GITHOOKS_DIRNAME
    if githooks_dir.is_dir():
        githook_paths.extend(
            path for path in sorted(githooks_dir.glob('**/*.py')) if path.is_file()
        )
    referenced_surfaces = set().union(
        *(
            _collect_inventory_surface_refs(
                inventory,
                root=current_root,
                known_paths=known_paths,
                spec=spec,
            )
            for inventory, spec in (
                (policy_inventory, _INVENTORY_REFS[0]),
                (pre_commit_inventory, _INVENTORY_REFS[1]),
                (justfile_inventory, _INVENTORY_REFS[2]),
            )
        ),
        {
            ref
            for path in githook_paths
            if path.is_file()
            for ref in _extract_surface_refs_from_python(
                path, root=current_root, known_paths=known_paths
            )
        },
        _extract_surface_refs_from_texts(
            chain(
                (_read_path_text(current_root / rel_path) for rel_path in _CI_TEMPLATE_PATHS),
                (
                    safe_string(row.get(field))
                    for row in load_runbook_cli_inventory(resolve_runbook_registry(current_root))
                    for field in ('command', 'source')
                ),
            ),
            root=current_root,
            known_paths=known_paths,
        ),
    )
    covered_surfaces = _expand_surface_references(referenced_surfaces, graph)
    surface_paths_by_plane = {
        plane_name: sorted(
            (
                path
                for path in surface_paths
                if path.startswith(source_prefixes)
                and _is_entrypoint_surface(current_root / path, stem_prefix=stem_prefix)
            ),
            key=str.lower,
        )
        for plane_name, stem_prefix, source_prefixes in _ENTRYPOINT_PLANES
    }
    return {
        'direct_referenced_surface_count': len(referenced_surfaces),
        'covered_surface_count': len(covered_surfaces),
        **{
            key: value
            for name, paths in surface_paths_by_plane.items()
            for key, value in (
                (f'{name}_surface_count', len(paths)),
                (f'{name}_surfaces', paths),
                (
                    f'uncovered_{name}_surfaces',
                    [path for path in paths if path not in covered_surfaces],
                ),
            )
        },
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _is_entrypoint_surface(path: Path, *, stem_prefix: str) -> bool:
    if path.name == '__init__.py':
        return False
    if path.name == '__main__.py':
        return True
    if is_noncanonical_cli_surface(path):
        return False
    if stem_prefix and path.stem.startswith(stem_prefix):
        return True
    tree = _parse_python_ast(path)
    if tree is None:
        return False
    return _has_typer_app(tree) or any(
        isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == 'main'
        for node in tree.body
    )


def _has_typer_app(tree: ast.Module) -> bool:
    return any(
        isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == 'app' for target in node.targets)
        and _call_name(node.value) == 'typer.Typer'
        for node in tree.body
    )


def _call_name(node: ast.AST) -> str:
    if not isinstance(node, ast.Call):
        return ''
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        return f'{func.value.id}.{func.attr}'
    return ''


def _collect_inventory_surface_refs(
    inventory: Dict[str, object],
    *,
    root: Path,
    known_paths: Set[str],
    spec: _InventoryRefSpec,
) -> Set[str]:
    items_key, value_key, nested_items_key, list_key, keep_raw = spec
    return {
        resolved or raw_token
        for item in mapping_rows(inventory.get(items_key))
        for raw_token in (
            string_list(item.get(list_key))
            if list_key
            else (
                safe_string(row.get(value_key))
                for row in (
                    mapping_rows(item.get(nested_items_key)) if nested_items_key else (item,)
                )
            )
        )
        for resolved in (
            resolve_repo_surface_path(
                raw_token,
                known_paths=known_paths,
                root=root,
            ),
        )
        if resolved or (keep_raw and raw_token)
    }


def _read_path_text(path: Path) -> str:
    try:
        return read_text(path, encoding='utf-8')
    except OSError:
        return ''


def _extract_surface_refs_from_texts(
    texts: Iterable[str], *, known_paths: Set[str], root: Optional[Path] = None
) -> Set[str]:
    return {
        ref
        for text in texts
        if text
        for ref in extract_repo_surface_refs(text, root=root, known_paths=known_paths)
    }


def _refs_from_ast_node(node: ast.AST, known_paths: Set[str]) -> Set[str]:
    if isinstance(node, ast.Import):
        tokens: Iterable[str] = (alias.name for alias in node.names)
    elif isinstance(node, ast.ImportFrom):
        module = safe_string(node.module)
        if not module:
            return set()
        tokens = (
            (module,)
            if not module.startswith(_REPO_MODULE_PREFIXES)
            else (module, *(f'{module}.{alias.name}' for alias in node.names if alias.name != '*'))
        )
    else:
        string_value = getattr(node, 'value', None)
        if not isinstance(string_value, str):
            string_value = getattr(node, '__dict__', {}).get('s')
        return (
            _extract_surface_refs_from_texts((string_value,), known_paths=known_paths)
            if isinstance(string_value, str) and string_value
            else set()
        )
    return {
        path
        for token in tokens
        for path in (resolve_repo_surface_path(token, known_paths=known_paths),)
        if path in known_paths
    }


def _extract_surface_refs_from_python(
    path: Path, *, root: Path, known_paths: Set[str]
) -> List[str]:
    tree = _parse_python_ast(path, filename=path.relative_to(root).as_posix())
    if tree is None:
        return []
    refs = {ref for node in ast.walk(tree) for ref in _refs_from_ast_node(node, known_paths)}
    refs.discard(path.relative_to(root).as_posix())
    return sorted(refs)


def _build_surface_reference_graph(root: Path, surface_paths: Iterable[str]) -> GraphKernel:
    known_paths = tuple(sorted(set(surface_paths)))
    known_path_set = set(known_paths)
    return (
        GraphKernel()
        .with_nodes(GraphNode(rel, kind=_SURFACE_REFERENCE_NODE_KIND) for rel in known_paths)
        .with_edges(
            GraphEdge(source=rel, relation_type=_SURFACE_REFERENCE_RELATION, target=ref)
            for rel in known_paths
            if (root / rel).is_file()
            for ref in _extract_surface_refs_from_python(
                root / rel, root=root, known_paths=known_path_set
            )
        )
    )


def _expand_surface_references(seeds: Set[str], graph: GraphKernel) -> Set[str]:
    graph_node_ids = set(graph.node_ids())
    covered = {seed for seed in seeds if seed in graph_node_ids}
    if covered:
        covered.update(
            graph.reachable(
                tuple(sorted(covered)),
                relation_types=(_SURFACE_REFERENCE_RELATION,),
            )
        )
    covered.update(seed for seed in seeds if seed not in graph_node_ids)
    return covered


def _parse_python_ast(path: Path, *, filename: str = '') -> Optional[ast.Module]:
    source = _read_path_text(path)
    if not source:
        return None
    try:
        return ast.parse(source, filename=filename or path.as_posix())
    except SyntaxError:
        return None


# ============================================================================
# Module State
# ============================================================================

_ENTRYPOINT_PLANES = (
    ('check', 'check_', QUALITY_TOOL_CHECK_SOURCE_PREFIXES),
    ('run', 'run_', QUALITY_TOOL_RUN_SOURCE_PREFIXES),
)
_INVENTORY_REFS = (
    ('steps', '', '', 'surface_paths', True),
    ('hooks', 'tool', '', '', False),
    ('recipes', 'tool', 'commands', '', False),
)
_CI_TEMPLATE_PATHS = (
    Path(str(CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH)),
    Path(str(CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH)),
)

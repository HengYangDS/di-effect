"""Build a lightweight repository graph index for autonomy opportunity analysis."""

# ============================================================================
# Imports
# ============================================================================

import ast
import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    output_path='var/artifacts/refactor/graph_index.json',
    include_tests=False,
)

_INCLUDE_PREFIXES: Sequence[str] = (
    'packages/',
    'scripts/',
    'tools/',
    'skills/',
    'examples/',
    'tests/',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Build a repository graph index from Python AST.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    output_path: str = typer.Option(
        _DEFAULTS.output_path,
        '--output-path',
        help='Output JSON path for graph index.',
    ),
    include_tests: bool = typer.Option(
        _DEFAULTS.include_tests,
        '--include-tests',
        help='Include tests/ modules in graph index.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Build graph index and write JSON output."""
    args = SimpleNamespace(
        output_path=output_path,
        include_tests=include_tests,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute graph-index build flow."""
    root = repo_root()
    output_path = _resolve_path(root, str(args.output_path))
    include_tests = bool(args.include_tests)
    profiles = _collect_profiles(root=root, include_tests=include_tests)
    module_index = _build_module_index(profiles)
    nodes = _build_nodes(profiles)
    edges = _build_edges(profiles=profiles, module_index=module_index)
    metrics = _build_metrics(nodes=nodes, edges=edges)
    payload = {
        'generated_at': _utc_now(),
        'root': str(root),
        'include_tests': include_tests,
        'metrics': metrics,
        'nodes': nodes,
        'edges': edges,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8'
    )
    emit_line(
        'Graph index built: nodes={0} edges={1} output={2}'.format(
            metrics['node_count'],
            metrics['edge_count'],
            output_path,
        )
    )
    return 0


def _collect_profiles(*, root: Path, include_tests: bool) -> List[Dict[str, object]]:
    """Collect per-module AST profile rows."""
    rows: List[Dict[str, object]] = []
    for path in iter_repo_paths_by_suffix(root, suffixes=('.py',)):
        rel = _to_rel(root, path)
        if not rel:
            continue
        if rel.startswith('var/'):
            continue
        if not rel.startswith(_INCLUDE_PREFIXES):
            continue
        if not include_tests and rel.startswith('tests/'):
            continue
        try:
            text = read_text(path, encoding='utf-8', errors='replace')
        except OSError:
            continue
        module_name = _module_name_from_rel(rel)
        imports: Set[str] = set()
        calls: Set[str] = set()
        functions = 0
        classes = 0
        public_defs = 0
        lines = len(text.splitlines())
        syntax_ok = True
        try:
            tree = ast.parse(text)
        except SyntaxError:
            syntax_ok = False
            tree = None
        if tree is not None:
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions += 1
                    if not str(node.name).startswith('_'):
                        public_defs += 1
                elif isinstance(node, ast.ClassDef):
                    classes += 1
                    if not str(node.name).startswith('_'):
                        public_defs += 1
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    imports.update(_extract_imports(node))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    name = _call_name(node)
                    if name:
                        calls.add(name)
        rows.append(
            {
                'path': rel,
                'module': module_name,
                'imports': sorted(imports),
                'calls': sorted(calls),
                'functions': functions,
                'classes': classes,
                'public_defs': public_defs,
                'loc': lines,
                'syntax_ok': syntax_ok,
            }
        )
    rows.sort(key=lambda row: str(row.get('path') or ''))
    return rows


def _build_module_index(profiles: Sequence[Dict[str, object]]) -> Dict[str, str]:
    """Build module->path index."""
    index: Dict[str, str] = {}
    for profile in profiles:
        module = str(profile.get('module') or '')
        path = str(profile.get('path') or '')
        if not module or not path:
            continue
        index[module] = path
    return index


def _build_nodes(profiles: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Build graph node rows."""
    nodes: List[Dict[str, object]] = []
    for profile in profiles:
        nodes.append(
            {
                'id': str(profile.get('path') or ''),
                'path': str(profile.get('path') or ''),
                'module': str(profile.get('module') or ''),
                'loc': int(profile.get('loc') or 0),
                'functions': int(profile.get('functions') or 0),
                'classes': int(profile.get('classes') or 0),
                'public_defs': int(profile.get('public_defs') or 0),
                'syntax_ok': bool(profile.get('syntax_ok', False)),
            }
        )
    return nodes


def _build_edges(
    *,
    profiles: Sequence[Dict[str, object]],
    module_index: Dict[str, str],
) -> List[Dict[str, object]]:
    """Build import edges where targets resolve to in-repo modules."""
    edges: List[Dict[str, object]] = []
    for profile in profiles:
        src = str(profile.get('path') or '')
        imports = profile.get('imports')
        if not src or not isinstance(imports, list):
            continue
        for module in imports:
            token = str(module or '').strip('.')
            if not token:
                continue
            target = _resolve_import_target(token, module_index)
            if not target:
                continue
            if target == src:
                continue
            edges.append(
                {
                    'source': src,
                    'target': target,
                    'type': 'import',
                    'symbol': token,
                }
            )
    edges.sort(
        key=lambda row: (
            str(row.get('source') or ''),
            str(row.get('target') or ''),
            str(row.get('symbol') or ''),
        )
    )
    return edges


def _resolve_import_target(token: str, module_index: Dict[str, str]) -> Optional[str]:
    """Resolve import token to known in-repo module path."""
    if token in module_index:
        return module_index[token]
    parts = token.split('.')
    while len(parts) > 1:
        parts = parts[:-1]
        candidate = '.'.join(parts)
        if candidate in module_index:
            return module_index[candidate]
    return None


def _build_metrics(
    *,
    nodes: Sequence[Dict[str, object]],
    edges: Sequence[Dict[str, object]],
) -> Dict[str, object]:
    """Build aggregate metrics for graph index."""
    in_degree: Dict[str, int] = {}
    out_degree: Dict[str, int] = {}
    for edge in edges:
        source = str(edge.get('source') or '')
        target = str(edge.get('target') or '')
        if source:
            out_degree[source] = out_degree.get(source, 0) + 1
        if target:
            in_degree[target] = in_degree.get(target, 0) + 1
    top_out = sorted(out_degree.items(), key=lambda row: (-row[1], row[0]))[:20]
    top_in = sorted(in_degree.items(), key=lambda row: (-row[1], row[0]))[:20]
    return {
        'node_count': len(nodes),
        'edge_count': len(edges),
        'top_out_degree': [{'path': path, 'degree': degree} for path, degree in top_out],
        'top_in_degree': [{'path': path, 'degree': degree} for path, degree in top_in],
    }


def _extract_imports(node: ast.AST) -> List[str]:
    """Extract module tokens from import node."""
    rows: List[str] = []
    if isinstance(node, ast.Import):
        for alias in node.names:
            token = str(getattr(alias, 'name', '') or '').strip()
            if token:
                rows.append(token)
    elif isinstance(node, ast.ImportFrom):
        module = str(getattr(node, 'module', '') or '').strip()
        if module:
            rows.append(module)
        for alias in node.names:
            token = str(getattr(alias, 'name', '') or '').strip()
            if module and token:
                rows.append('{0}.{1}'.format(module, token))
    return rows


def _call_name(node: ast.Call) -> Optional[str]:
    """Extract canonical call-name token."""
    func = getattr(node, 'func', None)
    if isinstance(func, ast.Name):
        return str(func.id)
    if isinstance(func, ast.Attribute):
        return str(getattr(func, 'attr', '') or '')
    return None


def _module_name_from_rel(path: str) -> str:
    """Convert repo-relative Python path into module token."""
    token = str(path).replace('\\', '/')
    if token.endswith('.py'):
        token = token[:-3]
    if token.endswith('/__init__'):
        token = token[: -len('/__init__')]
    return token.replace('/', '.').strip('.')


def _to_rel(root: Path, path: Path) -> str:
    """Return normalized repo-relative path or empty string."""
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        return ''
    return rel.as_posix()


def _resolve_path(root: Path, value: str) -> Path:
    """Resolve absolute or repo-relative path."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

"""Changed-scope Python dependency graph helpers.

Responsibility: build dependency nodes and reverse import graphs for changed-scope test routing.
Usage: import from changed-scope target resolvers that need shared Python dependency analysis.
Boundary: dependency analysis only; changed-target selection policy stays in caller modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from functools import lru_cache
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import Union

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text

from .common import unique_existing_paths

# ============================================================================
# Types and Constants
# ============================================================================

_DYNAMIC_IMPORT_FUNCTION_NAMES = {'__import__', 'import_module'}

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PythonDependencyNode:
    """One Python node participating in changed-test dependency inference."""

    rel_path: str
    module_name: str
    package_context: str


@lru_cache(maxsize=None)
def _scan_python_paths(root: Path, scan_roots: Tuple[Path, ...]) -> Tuple[str, ...]:
    rows: List[str] = []
    seen: Set[str] = set()
    for scan_root in scan_roots:
        absolute_root = root / scan_root
        if not absolute_root.is_dir():
            continue
        for source_path in sorted(absolute_root.rglob('*.py')):
            rel_path = source_path.relative_to(root).as_posix()
            if rel_path in seen:
                continue
            seen.add(rel_path)
            rows.append(rel_path)
    return tuple(rows)


def _dependency_nodes_from_relative_paths(
    relative_paths: Sequence[str],
) -> Tuple[_PythonDependencyNode, ...]:
    return tuple(
        _make_dependency_node(
            rel_path=rel_path,
            module_name=_module_name_suffix(Path(rel_path)),
        )
        for rel_path in relative_paths
    )


def _make_dependency_node(*, rel_path: str, module_name: str) -> _PythonDependencyNode:
    package_context = ''
    if module_name:
        if Path(rel_path).name == '__init__.py':
            package_context = module_name
        elif '.' in module_name:
            package_context = module_name.rsplit('.', 1)[0]
    return _PythonDependencyNode(
        rel_path=rel_path,
        module_name=module_name,
        package_context=package_context,
    )


def _module_name_from_package_source(
    path: Path,
    *,
    source_root: Path,
    package_module_name: str,
) -> str:
    relative = path.relative_to(source_root)
    suffix = _module_name_suffix(relative)
    return package_module_name if not suffix else f'{package_module_name}.{suffix}'


def _module_name_suffix(relative_path: Path) -> str:
    parts = list(relative_path.with_suffix('').parts)
    if parts and parts[-1] == '__init__':
        parts = parts[:-1]
    return '.'.join(parts)


@lru_cache(maxsize=None)
def _dependency_module_index(
    nodes: Tuple[_PythonDependencyNode, ...],
) -> Dict[str, str]:
    return {node.module_name: node.rel_path for node in nodes if node.module_name}


@lru_cache(maxsize=None)
def _reverse_dependency_graph(
    root: Path,
    *,
    nodes: Tuple[_PythonDependencyNode, ...],
) -> Dict[str, Tuple[str, ...]]:
    module_index = _dependency_module_index(nodes)
    reverse: Dict[str, Set[str]] = {}
    for node in nodes:
        for dependency in _collect_import_dependencies(
            root,
            node=node,
            module_index=module_index,
        ):
            if dependency == node.rel_path:
                continue
            reverse.setdefault(dependency, set()).add(node.rel_path)
    return {key: tuple(sorted(value)) for key, value in reverse.items()}


def _collect_reverse_dependency_targets(
    root: Path,
    *,
    changed_path: str,
    reverse_graph: Mapping[str, Tuple[str, ...]],
    include_path: Callable[[str], bool],
) -> List[Path]:
    queue = list(reverse_graph.get(changed_path, ()))
    seen: Set[str] = set()
    selected: List[Path] = []
    while queue:
        candidate = queue.pop()
        if candidate in seen:
            continue
        seen.add(candidate)
        if include_path(candidate):
            selected.append(root / candidate)
        queue.extend(reverse_graph.get(candidate, ()))
    return unique_existing_paths(selected)


def _collect_import_dependencies(  # noqa: C901
    root: Path,
    *,
    node: _PythonDependencyNode,
    module_index: Mapping[str, str],
) -> Tuple[str, ...]:
    candidate = root / node.rel_path
    try:
        tree = ast.parse(read_text(candidate, encoding='utf-8'), filename=node.rel_path)
    except SyntaxError:
        return ()

    wrapper_names = _dynamic_import_wrapper_names(tree)
    dependencies: Set[str] = set()
    for child in ast.walk(tree):
        if isinstance(child, ast.Import):
            for alias in child.names:
                dependency = module_index.get(str(alias.name or '').strip())
                if dependency:
                    dependencies.add(dependency)
            continue
        if isinstance(child, ast.ImportFrom):
            resolved_module = _resolve_import_from_module(
                module=str(child.module or '').strip(),
                level=int(getattr(child, 'level', 0) or 0),
                package_context=node.package_context,
            )
            if not resolved_module:
                continue
            base_dependency = module_index.get(resolved_module)
            if base_dependency:
                dependencies.add(base_dependency)
            for alias in child.names:
                imported_name = str(alias.name or '').strip()
                if not imported_name or imported_name == '*':
                    continue
                dependency = module_index.get(f'{resolved_module}.{imported_name}')
                if dependency:
                    dependencies.add(dependency)
            continue
        if isinstance(child, ast.Call):
            dependencies.update(
                _collect_dynamic_import_dependencies(
                    child,
                    wrapper_names=wrapper_names,
                    module_index=module_index,
                )
            )
    return tuple(sorted(dependencies))


def _resolve_import_from_module(*, module: str, level: int, package_context: str) -> str:
    normalized_module = str(module or '').strip()
    if level <= 0:
        return normalized_module
    if not package_context:
        return ''
    base_parts = package_context.split('.')
    keep_parts = len(base_parts) - (level - 1)
    if keep_parts < 0:
        return ''
    parts = list(base_parts[:keep_parts])
    if normalized_module:
        parts.extend(token for token in normalized_module.split('.') if token)
    return '.'.join(parts)


def _dynamic_import_wrapper_names(tree: ast.AST) -> Tuple[str, ...]:
    names: List[str] = []
    seen: Set[str] = set()
    for child in ast.walk(tree):
        if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        parameter_names = _function_parameter_names(child)
        if not parameter_names:
            continue
        if not _function_wraps_dynamic_import(child, parameter_names):
            continue
        if child.name in seen:
            continue
        seen.add(child.name)
        names.append(child.name)
    return tuple(names)


def _function_parameter_names(
    node: Union[ast.FunctionDef, ast.AsyncFunctionDef],
) -> Set[str]:
    names = {arg.arg for arg in getattr(node.args, 'posonlyargs', ())}
    names.update(arg.arg for arg in node.args.args)
    names.update(arg.arg for arg in node.args.kwonlyargs)
    if node.args.vararg is not None:
        names.add(node.args.vararg.arg)
    if node.args.kwarg is not None:
        names.add(node.args.kwarg.arg)
    return names


def _function_wraps_dynamic_import(
    node: Union[ast.FunctionDef, ast.AsyncFunctionDef],
    parameter_names: Set[str],
) -> bool:
    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue
        if not _is_dynamic_import_callable(child.func):
            continue
        argument = _call_module_argument(child)
        if isinstance(argument, ast.Name) and argument.id in parameter_names:
            return True
    return False


def _collect_dynamic_import_dependencies(
    call: ast.Call,
    *,
    wrapper_names: Tuple[str, ...],
    module_index: Mapping[str, str],
) -> Tuple[str, ...]:
    if not _is_dynamic_import_reference(call.func, wrapper_names=wrapper_names):
        return ()
    argument = _call_module_argument(call)
    if not isinstance(argument, ast.Constant) or not isinstance(argument.value, str):
        return ()
    module_name = str(argument.value).strip()
    if not module_name:
        return ()
    dependency = module_index.get(module_name)
    if not dependency:
        return ()
    return (dependency,)


def _is_dynamic_import_reference(
    func: ast.expr,
    *,
    wrapper_names: Tuple[str, ...],
) -> bool:
    if _is_dynamic_import_callable(func):
        return True
    return isinstance(func, ast.Name) and func.id in wrapper_names


def _is_dynamic_import_callable(func: ast.expr) -> bool:
    if isinstance(func, ast.Name):
        return func.id in _DYNAMIC_IMPORT_FUNCTION_NAMES
    if isinstance(func, ast.Attribute):
        return func.attr == 'import_module'
    return False


def _call_module_argument(call: ast.Call) -> Optional[ast.expr]:
    if call.args:
        return call.args[0]
    for keyword in call.keywords:
        if keyword.arg in {'name', 'module_name'}:
            return keyword.value
    return None

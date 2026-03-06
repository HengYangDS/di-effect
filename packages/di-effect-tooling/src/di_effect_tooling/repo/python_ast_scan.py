"""Shared Python AST scanning helpers.

Responsibility: Provide reusable import/symbol scanners for policy checks.
Usage: Import scanners from checks under scripts/checks and maintenance tooling.
Boundary: Pure AST analysis only; no filesystem or policy loading.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Iterable
from typing import Iterator
from typing import NamedTuple
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ImportTarget',
    'SymbolDefinition',
    'TypeVarDefinition',
    'has_future_annotations_import',
    'iter_annotation_nodes',
    'iter_import_targets',
    'iter_typevar_definitions',
    'iter_top_level_symbol_definitions',
]

# ============================================================================
# Types and Constants
# ============================================================================

_TYPE_ALIAS_NODE = getattr(ast, 'TypeAlias', None)


class ImportTarget(NamedTuple):
    """Imported module target with location."""

    module: str
    lineno: int


class SymbolDefinition(NamedTuple):
    """Top-level symbol definition with location and kind."""

    name: str
    lineno: int
    kind: str


class TypeVarDefinition(NamedTuple):
    """TypeVar variable definition with location."""

    name: str
    lineno: int


# ============================================================================
# Public API
# ============================================================================


def iter_import_targets(
    tree: ast.AST,
    *,
    include_private_from_aliases: bool = False,
) -> Iterator[ImportTarget]:
    """Yield import targets discovered in a parsed module.

    Args:
        tree (ast.AST): Parsed module tree.
        include_private_from_aliases (bool): Include ``from pkg import _x`` as
            ``pkg._x`` targets.

    Yields:
        ImportTarget: Imported module target plus source line.
    """
    for node in ast.walk(tree):
        lineno = int(getattr(node, 'lineno', 1))
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield ImportTarget(alias.name, lineno)
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level and node.level > 0:
            continue
        if not node.module:
            continue
        yield ImportTarget(node.module, lineno)
        if not include_private_from_aliases:
            continue
        for alias in node.names:
            if not alias.name.startswith('_'):
                continue
            yield ImportTarget('{0}.{1}'.format(node.module, alias.name), lineno)


def iter_top_level_symbol_definitions(tree: ast.AST) -> Iterator[SymbolDefinition]:  # noqa: C901
    """Yield top-level symbol definitions in module body order.

    Args:
        tree (ast.AST): Parsed module tree.

    Yields:
        SymbolDefinition: Symbol name, source line, and definition kind.
    """
    body = getattr(tree, 'body', ())
    if not isinstance(body, list):
        return
    for node in body:
        lineno = int(getattr(node, 'lineno', 1))
        if isinstance(node, ast.ClassDef):
            yield SymbolDefinition(node.name, lineno, 'class')
            continue
        if isinstance(node, ast.FunctionDef):
            yield SymbolDefinition(node.name, lineno, 'function')
            continue
        if isinstance(node, ast.AsyncFunctionDef):
            yield SymbolDefinition(node.name, lineno, 'async_function')
            continue
        if isinstance(node, ast.Assign):
            for target in node.targets:
                for name in _iter_target_names(target):
                    yield SymbolDefinition(name, lineno, 'assignment')
            continue
        if isinstance(node, ast.AnnAssign):
            for name in _iter_target_names(node.target):
                yield SymbolDefinition(name, lineno, 'assignment')
            continue
        type_alias_name = _type_alias_name(node)
        if type_alias_name:
            yield SymbolDefinition(type_alias_name, lineno, 'type_alias')


def iter_typevar_definitions(tree: ast.AST) -> Iterator[TypeVarDefinition]:
    """Yield TypeVar variable definitions discovered in a parsed module.

    Args:
        tree (ast.AST): Parsed module tree.

    Yields:
        TypeVarDefinition: Variable name and source line.
    """
    for node in ast.walk(tree):
        lineno = int(getattr(node, 'lineno', 1))
        if isinstance(node, ast.Assign) and _is_typevar_call(node.value):
            for target in node.targets:
                for name in _iter_target_names(target):
                    yield TypeVarDefinition(name, lineno)
            continue
        if (
            isinstance(node, ast.AnnAssign)
            and node.value is not None
            and _is_typevar_call(node.value)
            and isinstance(node.target, ast.Name)
        ):
            yield TypeVarDefinition(node.target.id, lineno)


def iter_annotation_nodes(tree: ast.AST) -> Iterator[ast.AST]:
    """Yield annotation AST nodes from the parsed module.

    Args:
        tree (ast.AST): Parsed module tree.

    Yields:
        ast.AST: Annotation expressions used in assignments/functions.
    """
    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign):
            yield node.annotation
            continue
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.returns is not None:
            yield node.returns
        arg_nodes = list(node.args.args) + list(node.args.kwonlyargs)
        if hasattr(node.args, 'posonlyargs'):
            arg_nodes.extend(node.args.posonlyargs)
        if node.args.vararg is not None:
            arg_nodes.append(node.args.vararg)
        if node.args.kwarg is not None:
            arg_nodes.append(node.args.kwarg)
        for arg in arg_nodes:
            if arg.annotation is not None:
                yield arg.annotation


def has_future_annotations_import(tree: ast.AST) -> bool:
    """Return whether module imports ``__future__.annotations``.

    Args:
        tree (ast.AST): Parsed module tree.

    Returns:
        bool: True when future annotations import is present.
    """
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.module != '__future__':
            continue
        for alias in node.names:
            if alias.name == 'annotations':
                return True
    return False


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_target_names(target: ast.AST) -> Iterable[str]:
    """Yield local names from assignment targets."""
    if isinstance(target, ast.Name):
        yield target.id
        return
    if isinstance(target, (ast.Tuple, ast.List)):
        for item in target.elts:
            for name in _iter_target_names(item):
                yield name


def _is_typevar_call(node: ast.AST) -> bool:
    """Return whether node is a TypeVar(...) call."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return func.id == 'TypeVar'
    if isinstance(func, ast.Attribute):
        return func.attr == 'TypeVar'
    return False


def _type_alias_name(node: ast.AST) -> Optional[str]:
    """Return type-alias name when node is a supported alias definition."""
    if _TYPE_ALIAS_NODE is None or not isinstance(node, _TYPE_ALIAS_NODE):
        return None
    name = getattr(node, 'name', None)
    if isinstance(name, ast.Name):
        return name.id
    if isinstance(name, str):
        return name
    return None

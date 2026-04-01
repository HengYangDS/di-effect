"""Shared Python AST scanning helpers.

Responsibility: Provide reusable import/symbol scanners for policy checks.
Usage: Import scanners from checks under scripts/checks and maintenance tooling.
Boundary: Pure AST analysis only; no filesystem or policy loading.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Dict
from typing import Iterable
from typing import Iterator
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ImportTarget',
    'InlinePythonCommand',
    'SymbolDefinition',
    'TypeVarDefinition',
    'has_future_annotations_import',
    'iter_annotation_nodes',
    'iter_inline_python_commands',
    'iter_import_targets',
    'iter_typevar_definitions',
    'iter_top_level_symbol_definitions',
    'map_inline_script_lineno',
]

# ============================================================================
# Types and Constants
# ============================================================================

_TYPE_ALIAS_NODE = getattr(ast, 'TypeAlias', None)


class ImportTarget(NamedTuple):
    """Imported module target with location.

    Attributes:
        module (str): Imported module path.
        lineno (int): Source line where the import appears.
    """

    module: str
    lineno: int


class SymbolDefinition(NamedTuple):
    """Top-level symbol definition with location and kind.

    Attributes:
        name (str): Symbol name.
        lineno (int): Source line where the symbol is defined.
        kind (str): Symbol definition kind.
    """

    name: str
    lineno: int
    kind: str


class TypeVarDefinition(NamedTuple):
    """TypeVar variable definition with location.

    Attributes:
        name (str): Variable name bound to a TypeVar call.
        lineno (int): Source line where the binding appears.
    """

    name: str
    lineno: int


class InlinePythonCommand(NamedTuple):
    """Static ``python -c`` payload extracted from an AST.

    Attributes:
        script_text (str): Resolved inline Python source text.
        line_map (Tuple[int, ...]): Outer-source line mapping for each script line.
        call_lineno (int): Source line for the enclosing Python call.
    """

    script_text: str
    line_map: Tuple[int, ...]
    call_lineno: int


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


def iter_inline_python_commands(tree: ast.AST) -> Iterator[InlinePythonCommand]:
    """Yield static ``python -c`` payloads discovered in a parsed module.

    Args:
        tree (ast.AST): Parsed module tree.

    Yields:
        InlinePythonCommand: Resolved inline Python source plus outer-source mapping.
    """
    bindings = _collect_static_string_bindings(tree)
    for node in sorted(ast.walk(tree), key=_node_lineno):
        if not isinstance(node, ast.Call):
            continue
        candidate_nodes = list(node.args) + [keyword.value for keyword in node.keywords]
        for candidate in candidate_nodes:
            payload = _inline_script_payload(candidate, bindings)
            if payload is None:
                continue
            script_text, line_map = payload
            yield InlinePythonCommand(
                script_text=script_text,
                line_map=line_map,
                call_lineno=_node_lineno(node),
            )


def map_inline_script_lineno(
    inner_lineno: Optional[int],
    line_map: Tuple[int, ...],
    fallback: int,
) -> int:
    """Return the outer-source line for an inline-script line number.

    Args:
        inner_lineno (Optional[int]): Inline-script line number from an inner parse result.
        line_map (Tuple[int, ...]): Outer-source line mapping for each inner line.
        fallback (int): Outer-source line to use when no mapping exists.

    Returns:
        int: Outer-source line number that best matches the inline line.
    """
    if inner_lineno is None or inner_lineno <= 0:
        return fallback
    if inner_lineno <= len(line_map):
        return int(line_map[inner_lineno - 1])
    return fallback


# ============================================================================
# Private Helpers
# ============================================================================


def _node_lineno(node: ast.AST) -> int:
    """Return a stable 1-based line number for one AST node.

    Args:
        node (ast.AST): AST node to inspect.

    Returns:
        int: Best-effort source line number for the node.
    """
    return int(getattr(node, 'lineno', 1))


def _line_map_for_text(text: str, lineno: int) -> Tuple[int, ...]:
    """Return a best-effort outer-source line map for one static string.

    Args:
        text (str): Static source text.
        lineno (int): Outer-source line where the text originates.

    Returns:
        Tuple[int, ...]: Outer-source line number for each line in ``text``.
    """
    count = max(1, str(text).count('\n') + 1)
    return tuple(lineno for _ in range(count))


def _string_literal_value(node: ast.AST) -> Optional[str]:
    """Return string literal value for ``ast.Constant`` and ``ast.Str`` nodes.

    Args:
        node (ast.AST): AST node to inspect.

    Returns:
        Optional[str]: String literal value when the node encodes one.
    """
    if hasattr(ast, 'Constant') and isinstance(node, ast.Constant):
        if isinstance(node.value, str):
            return str(node.value)
        return None
    if node.__class__.__name__ == 'Str':
        value = getattr(node, 's', None)
        if isinstance(value, str):
            return value
    return None


def _resolve_static_string_binding(
    name: str,
    bindings: Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]],
    *,
    before_line: int,
) -> Optional[Tuple[str, Tuple[int, ...]]]:
    """Return the nearest static string binding before a source line.

    Args:
        name (str): Binding name to resolve.
        bindings (Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]]): Static string
            bindings indexed by local name.
        before_line (int): Source line upper bound for the binding lookup.

    Returns:
        Optional[Tuple[str, Tuple[int, ...]]]: Resolved string payload when available.
    """
    candidates = bindings.get(name)
    if not candidates:
        return None
    for lineno, payload in reversed(candidates):
        if lineno <= before_line:
            return payload
    return None


def _resolve_static_join_call(
    node: ast.Call,
    bindings: Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]],
) -> Optional[Tuple[str, Tuple[int, ...]]]:
    """Resolve a static ``separator.join([...])`` call when possible.

    Args:
        node (ast.Call): Candidate call node.
        bindings (Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]]): Static string
            bindings indexed by local name.

    Returns:
        Optional[Tuple[str, Tuple[int, ...]]]: Joined static payload when resolution succeeds.
    """
    if node.keywords or len(node.args) != 1:
        return None
    func = node.func
    if not isinstance(func, ast.Attribute) or func.attr != 'join':
        return None
    separator_payload = _resolve_static_string(func.value, bindings)
    if separator_payload is None:
        return None
    sequence = node.args[0]
    if not isinstance(sequence, (ast.List, ast.Tuple)):
        return None

    part_payloads = []
    for item in sequence.elts:
        payload = _resolve_static_string(item, bindings)
        if payload is None:
            return None
        part_payloads.append(payload)

    separator = separator_payload[0]
    value = separator.join(part for part, _ in part_payloads)
    if separator == '\n':
        line_map = tuple(line for _, lines in part_payloads for line in lines)
        return value, line_map or _line_map_for_text(value, _node_lineno(node))
    return value, _line_map_for_text(value, _node_lineno(node))


def _resolve_static_string(
    node: ast.AST,
    bindings: Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]],
) -> Optional[Tuple[str, Tuple[int, ...]]]:
    """Resolve one AST node to a static string payload when possible.

    Args:
        node (ast.AST): AST node to resolve.
        bindings (Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]]): Static string
            bindings indexed by local name.

    Returns:
        Optional[Tuple[str, Tuple[int, ...]]]: Static string payload when resolution succeeds.
    """
    value = _string_literal_value(node)
    if value is not None:
        return value, _line_map_for_text(value, _node_lineno(node))
    if isinstance(node, ast.Name):
        return _resolve_static_string_binding(node.id, bindings, before_line=_node_lineno(node))
    if isinstance(node, ast.Call):
        return _resolve_static_join_call(node, bindings)
    return None


def _collect_static_string_bindings(
    tree: ast.AST,
) -> Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]]:
    """Collect simple static string bindings in source order.

    Args:
        tree (ast.AST): Parsed module tree.

    Returns:
        Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]]: Resolved bindings grouped
            by local name.
    """
    bindings: Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]] = {}
    for node in sorted(ast.walk(tree), key=_node_lineno):
        target_name = None
        value_node = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name):
                target_name = target.id
                value_node = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_name = node.target.id
            value_node = node.value
        if target_name is None or value_node is None:
            continue
        payload = _resolve_static_string(value_node, bindings)
        if payload is None:
            continue
        bindings.setdefault(target_name, []).append((_node_lineno(node), payload))
    return bindings


def _inline_script_payload(
    node: ast.AST,
    bindings: Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]],
) -> Optional[Tuple[str, Tuple[int, ...]]]:
    """Return static inline Python passed via ``-c`` when resolvable.

    Args:
        node (ast.AST): Candidate argument node.
        bindings (Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]]): Static string
            bindings indexed by local name.

    Returns:
        Optional[Tuple[str, Tuple[int, ...]]]: Resolved inline Python payload when available.
    """
    if not isinstance(node, (ast.List, ast.Tuple)):
        return None
    for index, item in enumerate(node.elts):
        payload = _resolve_static_string(item, bindings)
        if payload is None:
            continue
        if payload[0] != '-c':
            continue
        if index + 1 >= len(node.elts):
            return None
        return _resolve_static_string(node.elts[index + 1], bindings)
    return None


def _iter_target_names(target: ast.AST) -> Iterable[str]:
    """Yield local names from assignment targets.

    Args:
        target (ast.AST): Assignment target node to inspect.

    Yields:
        str: Local target name discovered in the assignment target.
    """
    if isinstance(target, ast.Name):
        yield target.id
        return
    if isinstance(target, (ast.Tuple, ast.List)):
        for item in target.elts:
            for name in _iter_target_names(item):
                yield name


def _is_typevar_call(node: ast.AST) -> bool:
    """Return whether node is a TypeVar(...) call.

    Args:
        node (ast.AST): AST node to inspect.

    Returns:
        bool: ``True`` when the node is a TypeVar call.
    """
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return func.id == 'TypeVar'
    if isinstance(func, ast.Attribute):
        return func.attr == 'TypeVar'
    return False


def _type_alias_name(node: ast.AST) -> Optional[str]:
    """Return type-alias name when node is a supported alias definition.

    Args:
        node (ast.AST): AST node to inspect.

    Returns:
        Optional[str]: Type-alias name when the node is a supported alias definition.
    """
    if _TYPE_ALIAS_NODE is None or not isinstance(node, _TYPE_ALIAS_NODE):
        return None
    name = getattr(node, 'name', None)
    if isinstance(name, ast.Name):
        return name.id
    if isinstance(name, str):
        return name
    return None

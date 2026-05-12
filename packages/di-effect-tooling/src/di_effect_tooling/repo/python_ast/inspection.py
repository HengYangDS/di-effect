"""Shared Python AST inspection helpers.

Responsibility: provide reusable import and symbol inspection helpers for policy checks.
Usage: Import scanners from package-owned checks and maintenance tooling.
Boundary: Pure AST analysis only; no filesystem or policy loading.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Dict
from typing import Iterator
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.python_ast.taint.targets import iter_target_names

# ============================================================================
# Types and Constants
# ============================================================================

_CONSTANT_NODE = ast.__dict__.get('Constant')
_LEGACY_STR_NODE = ast.__dict__.get('Str')
_TYPE_ALIAS_NODE = ast.__dict__.get('TypeAlias')

# ============================================================================
# Public API
# ============================================================================


def iter_import_targets(
    tree: ast.AST,
    *,
    include_private_from_aliases: bool = False,
) -> Iterator['_ImportTarget']:
    """Yield import targets discovered in a parsed module."""
    for node in ast.walk(tree):
        lineno = int(getattr(node, 'lineno', 1))
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield _ImportTarget(alias.name, lineno)
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level and node.level > 0:
            continue
        if not node.module:
            continue
        yield _ImportTarget(node.module, lineno)
        if not include_private_from_aliases:
            continue
        for alias in node.names:
            if not alias.name.startswith('_'):
                continue
            yield _ImportTarget(f'{node.module}.{alias.name}', lineno)


def iter_top_level_symbol_definitions(tree: ast.AST) -> Iterator['_SymbolDefinition']:  # noqa: C901
    """Yield top-level symbol definitions in module body order."""
    body = getattr(tree, 'body', ())
    if not isinstance(body, list):
        return
    for node in body:
        lineno = int(getattr(node, 'lineno', 1))
        if isinstance(node, ast.ClassDef):
            yield _SymbolDefinition(node.name, lineno, 'class')
            continue
        if isinstance(node, ast.FunctionDef):
            yield _SymbolDefinition(node.name, lineno, 'function')
            continue
        if isinstance(node, ast.AsyncFunctionDef):
            yield _SymbolDefinition(node.name, lineno, 'async_function')
            continue
        if isinstance(node, ast.Assign):
            for target in node.targets:
                for name in iter_target_names(target):
                    yield _SymbolDefinition(name, lineno, 'assignment')
            continue
        if isinstance(node, ast.AnnAssign):
            for name in iter_target_names(node.target):
                yield _SymbolDefinition(name, lineno, 'assignment')
            continue
        type_alias_name = _type_alias_name(node)
        if type_alias_name:
            yield _SymbolDefinition(type_alias_name, lineno, 'type_alias')


def iter_typevar_definitions(tree: ast.AST) -> Iterator['_TypeVarDefinition']:
    """Yield TypeVar variable definitions discovered in a parsed module."""
    for node in ast.walk(tree):
        lineno = int(getattr(node, 'lineno', 1))
        if isinstance(node, ast.Assign) and _is_typevar_call(node.value):
            for target in node.targets:
                for name in iter_target_names(target):
                    yield _TypeVarDefinition(name, lineno)
            continue
        if (
            isinstance(node, ast.AnnAssign)
            and node.value is not None
            and _is_typevar_call(node.value)
            and isinstance(node.target, ast.Name)
        ):
            yield _TypeVarDefinition(node.target.id, lineno)


def iter_annotation_nodes(tree: ast.AST) -> Iterator[ast.AST]:
    """Yield annotation AST nodes from the parsed module."""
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
    """Return whether module imports ``__future__.annotations``."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.module != '__future__':
            continue
        for alias in node.names:
            if alias.name == 'annotations':
                return True
    return False


def iter_inline_python_commands(tree: ast.AST) -> Iterator['_InlinePythonCommand']:
    """Yield static ``python -c`` payloads discovered in a parsed module."""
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
            yield _InlinePythonCommand(
                script_text=script_text,
                line_map=line_map,
                call_lineno=_node_lineno(node),
            )


def map_inline_script_lineno(
    inner_lineno: Optional[int],
    line_map: Tuple[int, ...],
    fallback: int,
) -> int:
    """Return the outer-source line for an inline-script line number."""
    if inner_lineno is None or inner_lineno <= 0:
        return fallback
    if inner_lineno <= len(line_map):
        return int(line_map[inner_lineno - 1])
    return fallback


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ImportTarget:
    module: str
    lineno: int


@frozen
class _SymbolDefinition:
    name: str
    lineno: int
    kind: str


@frozen
class _TypeVarDefinition:
    name: str
    lineno: int


@frozen
class _InlinePythonCommand:
    script_text: str
    line_map: Tuple[int, ...]
    call_lineno: int


def _node_lineno(node: ast.AST) -> int:
    return int(getattr(node, 'lineno', 1))


def _line_map_for_text(text: str, lineno: int) -> Tuple[int, ...]:
    count = max(1, str(text).count('\n') + 1)
    return tuple(lineno for _ in range(count))


def _resolve_static_string_binding(
    name: str,
    bindings: Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]],
    *,
    before_line: int,
) -> Optional[Tuple[str, Tuple[int, ...]]]:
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
    if isinstance(_CONSTANT_NODE, type) and isinstance(node, _CONSTANT_NODE):
        constant_value = getattr(node, 'value', None)
        if isinstance(constant_value, str):
            return constant_value, _line_map_for_text(constant_value, _node_lineno(node))
    if isinstance(_LEGACY_STR_NODE, type) and isinstance(node, _LEGACY_STR_NODE):
        value = str(getattr(node, 's', ''))
        return value, _line_map_for_text(value, _node_lineno(node))
    if isinstance(node, ast.Name):
        return _resolve_static_string_binding(node.id, bindings, before_line=_node_lineno(node))
    if isinstance(node, ast.Call):
        return _resolve_static_join_call(node, bindings)
    return None


def _collect_static_string_bindings(
    tree: ast.AST,
) -> Dict[str, List[Tuple[int, Tuple[str, Tuple[int, ...]]]]]:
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


def _is_typevar_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return func.id == 'TypeVar'
    if isinstance(func, ast.Attribute):
        return func.attr == 'TypeVar'
    return False


def _type_alias_name(node: ast.AST) -> Optional[str]:
    if _TYPE_ALIAS_NODE is None or not isinstance(node, _TYPE_ALIAS_NODE):
        return None
    name = getattr(node, 'name', None)
    if isinstance(name, ast.Name):
        return name.id
    if isinstance(name, str):
        return name
    return None

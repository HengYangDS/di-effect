"""Definition and symbol helpers for module-layout governance.

Responsibility: inspect imports, definitions, and top-level names for one module AST.
Usage: import from rule modules that need public-definition or symbol-collection queries.
Boundary: symbol inspection only; no bootstrap classification, section parsing, or reporting.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import Union

from .ast_nodes import decorator_base_name
from .ast_nodes import is_docstring
from .bindings import is_all_assign
from .constants import TYPE_STUB_DECORATORS

# ============================================================================
# Types and Constants
# ============================================================================

_DefinitionNode = Union[ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef]

# ============================================================================
# Private Helpers
# ============================================================================


def _is_constant_style_name(name: str) -> bool:
    if not name or name.startswith('_'):
        return False
    has_alpha = False
    for char in name:
        if not char.isalpha():
            continue
        has_alpha = True
        if char != char.upper():
            return False
    return has_alpha


def _last_import_line(tree: ast.Module) -> Optional[int]:
    lines = [
        int(getattr(node, 'lineno', 1))
        for node in tree.body
        if isinstance(node, (ast.Import, ast.ImportFrom))
    ]
    return max(lines) if lines else None


def _first_public_def_line(tree: ast.Module) -> Optional[int]:
    records = _collect_public_definition_records(tree.body)
    return records[0][1] if records else None


def _first_public_symbol_line(tree: ast.Module) -> Optional[int]:
    records = [
        (name, lineno)
        for name, lineno in _direct_public_symbol_records(tree.body)
        if not name.startswith('_')
    ]
    return records[0][1] if records else None


def _public_defs(tree: ast.Module) -> List[str]:
    return [name for name, _lineno in _collect_public_definition_records(tree.body)]


def _public_definition_records(tree: ast.Module) -> List[Tuple[str, int]]:
    return _collect_public_definition_records(tree.body)


def _public_reference_binding_records(tree: ast.Module) -> List[Tuple[str, int]]:
    return [
        (name, lineno)
        for name, lineno in _collect_reference_binding_records(tree.body)
        if not name.startswith('_') and not _is_constant_style_name(name)
    ]


def _public_class_defs(tree: ast.Module) -> List[str]:
    names: List[str] = []
    for node in _iter_public_definition_nodes(tree.body):
        if isinstance(node, ast.ClassDef):
            names.append(node.name)
    return names


def _public_function_defs(tree: ast.Module) -> List[str]:
    names: List[str] = []
    for node in _iter_public_definition_nodes(tree.body):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.append(node.name)
    return names


def _public_symbol_records(tree: ast.Module) -> List[Tuple[str, int]]:
    return [
        (name, lineno)
        for name, lineno in _collect_binding_records(tree.body)
        if not name.startswith('_')
    ]


def _public_symbol_names(tree: ast.Module) -> List[str]:
    return [name for name, _lineno in _public_symbol_records(tree)]


def _definition_time_private_names(tree: ast.Module) -> List[str]:
    private_bindings = {
        name for name, _lineno in _collect_binding_records(tree.body) if name.startswith('_')
    }
    if not private_bindings:
        return []
    names: Set[str] = set()
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if _is_type_stub_definition(node):
            continue
        if node.name.startswith('_'):
            continue
        names.update(_definition_time_load_names(node))
    return sorted(name for name in names if name in private_bindings)


def _collect_defined_names(tree: ast.Module) -> List[str]:
    return [name for name, _lineno in _collect_binding_records(tree.body)]


def _collect_imported_names(tree: ast.Module) -> List[str]:
    return [name for name, _lineno in _collect_import_records(tree.body)]


def _collect_binding_records(nodes: Sequence[ast.AST]) -> List[Tuple[str, int]]:
    records: List[Tuple[str, int]] = []
    seen: Set[str] = set()
    for node in nodes:
        _extend_binding_records(node, records, seen)
    return records


def _direct_public_symbol_records(nodes: Sequence[ast.AST]) -> List[Tuple[str, int]]:
    records: List[Tuple[str, int]] = []
    seen: Set[str] = set()
    for node in nodes:
        direct_records = _direct_binding_records(node)
        if direct_records is None:
            continue
        for name, lineno in direct_records:
            _append_record(records, seen, name, lineno)
    return records


def _collect_import_records(nodes: Sequence[ast.AST]) -> List[Tuple[str, int]]:
    records: List[Tuple[str, int]] = []
    seen: Set[str] = set()
    for node in nodes:
        _extend_import_records(node, records, seen)
    return records


def _collect_public_definition_records(nodes: Sequence[ast.AST]) -> List[Tuple[str, int]]:
    records: List[Tuple[str, int]] = []
    for node in _iter_public_definition_nodes(nodes):
        records.append((node.name, int(getattr(node, 'lineno', 1))))
    return records


def _collect_reference_binding_records(nodes: Sequence[ast.AST]) -> List[Tuple[str, int]]:
    records: List[Tuple[str, int]] = []
    seen: Set[str] = set()
    for node in nodes:
        _extend_reference_binding_records(node, records, seen)
    return records


def _iter_public_definition_nodes(
    nodes: Sequence[ast.AST],
) -> List[_DefinitionNode]:
    collected: List[_DefinitionNode] = []
    for node in nodes:
        if is_docstring(node):
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not node.name.startswith('_') and not _is_type_stub_definition(node):
                collected.append(node)
            continue
        for child in _iter_module_scope_children(node):
            collected.extend(_iter_public_definition_nodes([child]))
    return collected


def _extend_binding_records(
    node: ast.AST,
    records: List[Tuple[str, int]],
    seen: Set[str],
) -> None:
    if is_docstring(node):
        return
    direct_records = _direct_binding_records(node)
    if direct_records is not None:
        for name, lineno in direct_records:
            _append_record(records, seen, name, lineno)
        return
    for child in _iter_module_scope_children(node):
        _extend_binding_records(child, records, seen)


def _extend_import_records(
    node: ast.AST,
    records: List[Tuple[str, int]],
    seen: Set[str],
) -> None:
    if is_docstring(node):
        return
    if isinstance(node, ast.Import):
        for alias in node.names:
            _append_record(
                records,
                seen,
                alias.asname or alias.name,
                int(getattr(node, 'lineno', 1)),
            )
        return
    if isinstance(node, ast.ImportFrom):
        for alias in node.names:
            _append_record(
                records,
                seen,
                alias.asname or alias.name,
                int(getattr(node, 'lineno', 1)),
            )
        return
    for child in _iter_module_scope_children(node):
        _extend_import_records(child, records, seen)


def _extend_reference_binding_records(
    node: ast.AST,
    records: List[Tuple[str, int]],
    seen: Set[str],
) -> None:
    if is_docstring(node):
        return
    direct_records = _reference_binding_records(node)
    if direct_records is not None:
        for name, lineno in direct_records:
            _append_record(records, seen, name, lineno)
        return
    for child in _iter_module_scope_children(node):
        _extend_reference_binding_records(child, records, seen)


def _iter_module_scope_children(node: ast.AST) -> Sequence[ast.AST]:
    if isinstance(node, ast.If):
        if _is_type_checking_guard(node):
            return list(node.orelse)
        return list(node.body) + list(node.orelse)
    if isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
        return list(node.body) + list(node.orelse)
    if isinstance(node, (ast.With, ast.AsyncWith)):
        return list(node.body)
    if isinstance(node, ast.Try):
        children: List[ast.AST] = list(node.body)
        for handler in node.handlers:
            children.extend(handler.body)
        children.extend(node.orelse)
        children.extend(node.finalbody)
        return children
    match_node = getattr(ast, 'Match', None)
    if match_node is not None and isinstance(node, match_node):
        children = []
        for case in getattr(node, 'cases', []):
            children.extend(getattr(case, 'body', []))
        return children
    return []


def _is_type_checking_guard(node: ast.If) -> bool:
    test = node.test
    return isinstance(test, ast.Name) and test.id == 'TYPE_CHECKING'


def _append_record(
    records: List[Tuple[str, int]],
    seen: Set[str],
    name: str,
    lineno: int,
) -> None:
    if name == '__all__' or name in seen:
        return
    seen.add(name)
    records.append((name, lineno))


def _binding_target_records(target: ast.AST, *, default_lineno: int) -> List[Tuple[str, int]]:
    if isinstance(target, ast.Name):
        return [(target.id, int(getattr(target, 'lineno', default_lineno)))]
    if isinstance(target, (ast.Tuple, ast.List)):
        records: List[Tuple[str, int]] = []
        for item in target.elts:
            records.extend(_binding_target_records(item, default_lineno=default_lineno))
        return records
    return []


def _direct_binding_records(node: ast.AST) -> Optional[List[Tuple[str, int]]]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        if _is_type_stub_definition(node):
            return []
        return [(node.name, int(getattr(node, 'lineno', 1)))]
    if isinstance(node, ast.Assign) and not is_all_assign(node):
        records: List[Tuple[str, int]] = []
        for target in node.targets:
            records.extend(_binding_target_records(target, default_lineno=node.lineno))
        return records
    if isinstance(node, (ast.AnnAssign, ast.AugAssign)) and not is_all_assign(node):
        return _binding_target_records(node.target, default_lineno=node.lineno)
    type_alias = getattr(ast, 'TypeAlias', None)
    if type_alias is None or not isinstance(node, type_alias):
        return None
    alias_name = getattr(node, 'name', None)
    if not isinstance(alias_name, ast.Name):
        return []
    return [(alias_name.id, int(getattr(alias_name, 'lineno', getattr(node, 'lineno', 1))))]


def _reference_binding_records(node: ast.AST) -> Optional[List[Tuple[str, int]]]:
    if isinstance(node, ast.Assign) and not is_all_assign(node) and _is_reference_value(node.value):
        records: List[Tuple[str, int]] = []
        for target in node.targets:
            records.extend(_binding_target_records(target, default_lineno=node.lineno))
        return records
    if (
        isinstance(node, ast.AnnAssign)
        and not is_all_assign(node)
        and _is_reference_value(node.value)
    ):
        return _binding_target_records(node.target, default_lineno=node.lineno)
    return None


def _is_reference_value(node: Optional[ast.AST]) -> bool:
    return isinstance(node, ast.Attribute)


def _is_type_stub_definition(node: ast.AST) -> bool:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    return any(
        decorator_base_name(decorator) in TYPE_STUB_DECORATORS for decorator in node.decorator_list
    )


def _definition_time_load_names(node: ast.AST) -> Set[str]:
    names: Set[str] = set()
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        for child in _function_definition_time_nodes(node):
            names.update(_load_names(child))
        return names
    if isinstance(node, ast.ClassDef):
        for child in _class_definition_time_nodes(node):
            names.update(_definition_time_load_names(child))
        return names
    names.update(_load_names(node))
    return names


def _function_definition_time_nodes(
    node: ast.AST,
) -> List[ast.AST]:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return []
    children: List[ast.AST] = list(node.decorator_list)
    children.extend(node.args.defaults)
    children.extend(default for default in node.args.kw_defaults if default is not None)
    children.extend(
        annotation for annotation in _argument_annotations(node.args) if annotation is not None
    )
    if node.returns is not None:
        children.append(node.returns)
    return children


def _class_definition_time_nodes(node: ast.AST) -> List[ast.AST]:
    if not isinstance(node, ast.ClassDef):
        return [node]
    children: List[ast.AST] = list(node.decorator_list)
    children.extend(node.bases)
    children.extend(keyword.value for keyword in node.keywords)
    children.extend(node.body)
    return children


def _argument_annotations(args: ast.arguments) -> List[Optional[ast.AST]]:
    annotations: List[Optional[ast.AST]] = []
    annotations.extend(arg.annotation for arg in args.args)
    annotations.extend(arg.annotation for arg in getattr(args, 'posonlyargs', []))
    annotations.extend(arg.annotation for arg in args.kwonlyargs)
    if args.vararg is not None:
        annotations.append(args.vararg.annotation)
    if args.kwarg is not None:
        annotations.append(args.kwarg.annotation)
    return annotations


def _load_names(node: ast.AST) -> Set[str]:
    names: Set[str] = set()
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        for child in _function_definition_time_nodes(node):
            names.update(_load_names(child))
        return names
    if isinstance(node, ast.ClassDef):
        for child in _class_definition_time_nodes(node):
            names.update(_load_names(child))
        return names
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load):
            names.add(child.id)
    return names

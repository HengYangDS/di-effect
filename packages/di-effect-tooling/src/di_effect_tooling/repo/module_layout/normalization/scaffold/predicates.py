"""Module-layout scaffold predicate helpers.

Responsibility: detect AST node shapes used by scaffold section classification.
Usage: import from scaffold classification helpers only.
Boundary: node-shape inspection only; section decisions stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_tooling.repo.module_layout.rules.bootstrap import top_level_call_name
from di_effect_tooling.repo.module_layout.rules.definitions import _is_constant_style_name

# ============================================================================
# Private Helpers
# ============================================================================


def _decorator_name(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        root = _decorator_name(node.value)
        return node.attr if root is None else f'{root}.{node.attr}'
    if isinstance(node, ast.Call):
        return _decorator_name(node.func)
    return None


def _assignment_target_names(node: ast.AST) -> Tuple[str, ...]:
    names: List[str] = []
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name):
                names.append(target.id)
    elif isinstance(node, (ast.AnnAssign, ast.AugAssign)) and isinstance(node.target, ast.Name):
        names.append(node.target.id)
    return tuple(names)


def _is_public_reference_alias(node: ast.AST) -> bool:
    if not isinstance(node, (ast.Assign, ast.AnnAssign)):
        return False
    target_names = _assignment_target_names(node)
    if not target_names or any(
        name.startswith('_') or _is_constant_style_name(name) for name in target_names
    ):
        return False
    value = node.value
    return isinstance(value, ast.Attribute)


def _is_type_checking_guard(node: ast.AST) -> bool:
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if isinstance(test, ast.Name):
        return test.id == 'TYPE_CHECKING'
    if isinstance(test, ast.Attribute):
        return test.attr == 'TYPE_CHECKING'
    return False


def _is_cli_assignment(node: ast.AST) -> bool:
    if not isinstance(node, (ast.Assign, ast.AnnAssign)):
        return False
    value = _assignment_value(node)
    call_name = _call_name(value) if value is not None else None
    if call_name in {'typer.Typer', 'typer.Option', 'typer.Argument'}:
        return True
    target_names = _assignment_target_names(node)
    if not target_names:
        return False
    return any(name.endswith(('_OPTION', '_ARGUMENT')) for name in target_names)


def _assignment_value(node: Union[ast.Assign, ast.AnnAssign]) -> Optional[ast.AST]:
    value = node.value
    return value if isinstance(value, ast.AST) else None


def _is_cli_definition(node: ast.AST) -> bool:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    decorator_names = {_decorator_name(decorator) for decorator in node.decorator_list}
    return any(name in {'app.command', 'app.callback'} for name in decorator_names)


def _is_fixture_definition(node: ast.AST) -> bool:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    return any(
        (_decorator_name(decorator) or '').endswith('fixture') for decorator in node.decorator_list
    )


def _is_test_definition(node: ast.AST) -> bool:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return node.name.startswith('test_')
    if isinstance(node, ast.ClassDef):
        return node.name.startswith('Test')
    return False


def _is_fake_definition(node: ast.AST) -> bool:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return False
    return node.name.startswith(('Fake', 'Dummy', 'Stub'))


def _is_exception_definition(node: ast.AST) -> bool:
    if not isinstance(node, ast.ClassDef):
        return False
    if node.name.endswith(('Error', 'Exception')):
        return True
    for base in node.bases:
        name = top_level_call_name(base)
        if name in {'Exception', 'BaseException'} or (name or '').endswith('Exception'):
            return True
    return False


def _is_protocol_definition(node: ast.AST) -> bool:
    if not isinstance(node, ast.ClassDef):
        return False
    if node.name.endswith('Protocol'):
        return True
    return any((top_level_call_name(base) or '').endswith('Protocol') for base in node.bases)


def _is_main_surface(node: ast.AST) -> bool:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return node.name == 'main'
    return 'main' in _assignment_target_names(node)


def _is_pre_definition_node(node: ast.AST, first_def_line: Optional[int]) -> bool:
    lineno = getattr(node, 'lineno', None)
    if lineno is None or first_def_line is None:
        return first_def_line is None
    return lineno < first_def_line


def _call_name(value: ast.AST) -> Optional[str]:
    if not isinstance(value, ast.Call):
        return None
    return top_level_call_name(value.func)

"""Entrypoint-wrapper convergence-shape category detection.

Responsibility: detect repeated CLI entrypoint wrapper protocols in parsed Python modules.
Usage: import `entrypoint_wrapper_category_records(...)` from the shape category family.
Boundary: wrapper AST predicates and category records only; snapshot reporting stays upstream.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.python_ast.patterns import is_docstring_expr
from di_effect_tooling.repo.python_ast.patterns import unwrap_subscript_slice
from di_effect_tooling.repo.python_ast.resolution.literals import is_literal_value

# ============================================================================
# Types and Constants
# ============================================================================

_IF_NONE_THEN_TYPER_BODY_LENGTH = 2
_RUN_TYPER_APP_ARG_COUNT = 2
_TEST_RUN_OPTION_ROOT = '/di_effect_tooling/tests/'

# ============================================================================
# Public API
# ============================================================================


def entrypoint_wrapper_category_records(rel: str, tree: ast.Module) -> Tuple[Tuple[str, bool], ...]:
    """Return entrypoint-wrapper convergence category records for one parsed module."""
    return (
        ('typer_argv_projection_copies', has_typer_argv_projection_copy(rel, tree)),
        ('typer_main_wrapper_copies', has_typer_main_wrapper_copy(tree)),
        ('typer_run_app_main_wrapper_copies', has_run_app_main_wrapper_copy(tree)),
        ('declared_issue_main_wrapper_copies', has_declared_issue_main_wrapper_copy(tree)),
        (
            'declared_issue_check_facade_copies',
            has_declared_issue_check_facade_copy(tree),
        ),
        ('test_run_app_main_wrapper_copies', has_test_run_app_main_wrapper_copy(rel, tree)),
    )


def has_typer_argv_projection_copy(rel: str, tree: ast.AST) -> bool:
    """Return whether one module rewrites sys.argv for a Typer wrapper."""
    if rel.endswith('/cli/runtime_support/entrypoint.py'):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not any(_is_sys_argv_attr(target) for target in node.targets):
            continue
        if _is_sys_argv_projection(node.value):
            return True
    return False


def has_typer_main_wrapper_copy(tree: ast.Module) -> bool:
    """Return whether one module repeats the canonical Typer main wrapper."""
    main = _top_level_main_function(tree)
    if main is None:
        return False
    body = _body_without_docstring(main)
    if len(body) == 1 and isinstance(body[0], ast.Return):
        return _is_run_typer_app_return(body[0]) or _is_typer_app_main_return(body[0])
    if (
        len(body) != _IF_NONE_THEN_TYPER_BODY_LENGTH
        or not isinstance(body[0], ast.If)
        or not isinstance(body[1], ast.Return)
    ):
        return False
    if not _is_argv_none_check(body[0].test):
        return False
    if len(body[0].body) != 1 or not isinstance(body[0].body[0], ast.Return):
        return False
    return _is_run_app_return(body[0].body[0]) and (
        _is_run_typer_app_return(body[1]) or _is_typer_app_main_return(body[1])
    )


def has_run_app_main_wrapper_copy(tree: ast.Module) -> bool:
    """Return whether one module repeats a bare run_app main wrapper."""
    main = _top_level_main_function(tree)
    if main is None or main.args.args or main.args.kwonlyargs:
        return False
    if main.args.vararg is not None or main.args.kwarg is not None:
        return False
    body = _body_without_docstring(main)
    return len(body) == 1 and isinstance(body[0], ast.Return) and _is_run_app_return(body[0])


def has_declared_issue_main_wrapper_copy(tree: ast.Module) -> bool:
    """Return whether one module repeats declared issue-check main wrapping."""
    main = _top_level_main_function(tree)
    if main is None:
        return False
    body = _body_without_docstring(main)
    return len(body) == 1 and isinstance(body[0], ast.Return) and _is_cli_check_run_return(body[0])


def has_declared_issue_check_facade_copy(tree: ast.Module) -> bool:
    """Return whether one module preserves CLI_CHECK as a declared-check facade."""
    has_cli_check_declaration = False
    has_main_alias = False
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if not isinstance(target, ast.Name):
                continue
            if target.id == 'CLI_CHECK' and _is_declared_issue_check_constructor(node.value):
                has_cli_check_declaration = True
            if target.id == 'main' and _is_cli_check_name(node.value):
                has_main_alias = True
    return has_cli_check_declaration and has_main_alias


def has_test_run_app_main_wrapper_copy(rel: str, tree: ast.Module) -> bool:
    """Return whether a test-run module repeats the run_app main wrapper."""
    if _TEST_RUN_OPTION_ROOT not in rel:
        return False
    return has_run_app_main_wrapper_copy(tree)


# ============================================================================
# Private Helpers
# ============================================================================


def _top_level_main_function(tree: ast.Module) -> Optional[ast.FunctionDef]:
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == 'main':
            return node
    return None


def _body_without_docstring(node: ast.FunctionDef) -> Tuple[ast.stmt, ...]:
    body = tuple(node.body)
    if body and is_docstring_expr(body[0]):
        return body[1:]
    return body


def _is_argv_none_check(node: ast.AST) -> bool:
    if not isinstance(node, ast.Compare):
        return False
    if len(node.ops) != 1 or not isinstance(node.ops[0], ast.Is):
        return False
    if len(node.comparators) != 1:
        return False
    left = node.left
    right = node.comparators[0]
    return _is_argv_name(left) and _is_none_constant(right)


def _is_run_app_return(node: ast.Return) -> bool:
    value = node.value
    return (
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Name)
        and value.func.id == 'run_app'
        and len(value.args) == 1
        and isinstance(value.args[0], ast.Name)
        and value.args[0].id == 'app'
        and not value.keywords
    )


def _is_run_typer_app_return(node: ast.Return) -> bool:
    value = node.value
    return (
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Name)
        and value.func.id == 'run_typer_app'
        and len(value.args) == _RUN_TYPER_APP_ARG_COUNT
        and isinstance(value.args[0], ast.Name)
        and value.args[0].id == 'app'
        and _is_argv_name(value.args[1])
        and not value.keywords
    )


def _is_typer_app_main_return(node: ast.Return) -> bool:
    value = node.value
    if not isinstance(value, ast.Call):
        return False
    factory_call = value.func
    return (
        isinstance(factory_call, ast.Call)
        and isinstance(factory_call.func, ast.Name)
        and factory_call.func.id == 'typer_app_main'
        and len(factory_call.args) == 1
        and isinstance(factory_call.args[0], ast.Name)
        and factory_call.args[0].id == 'app'
        and not factory_call.keywords
        and len(value.args) == 1
        and _is_argv_name(value.args[0])
        and not value.keywords
    )


def _is_cli_check_run_return(node: ast.Return) -> bool:
    value = node.value
    if not isinstance(value, ast.Call):
        return False
    if not isinstance(value.func, ast.Attribute) or value.func.attr != 'run':
        return False
    if not isinstance(value.func.value, ast.Name) or value.func.value.id != 'CLI_CHECK':
        return False
    return not value.args and any(
        keyword.arg == 'argv' and _is_argv_name(keyword.value) for keyword in value.keywords
    )


def _is_declared_issue_check_constructor(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    name = _call_name(node.func)
    return name in {'RootIssueCheck', 'ScopedIssueCheck'}


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ''


def _is_cli_check_name(node: ast.AST) -> bool:
    return isinstance(node, ast.Name) and node.id == 'CLI_CHECK'


def _is_argv_name(node: ast.AST) -> bool:
    return isinstance(node, ast.Name) and node.id == 'argv'


def _is_none_constant(node: ast.AST) -> bool:
    return is_literal_value(node, None)


def _is_sys_argv_projection(value: ast.AST) -> bool:
    if not isinstance(value, ast.List):
        return False
    return any(_is_sys_argv_zero(elt) for elt in value.elts) and any(
        _is_starred_list_argv(elt) for elt in value.elts
    )


def _is_sys_argv_attr(node: ast.AST) -> bool:
    if not isinstance(node, ast.Attribute):
        return False
    return isinstance(node.value, ast.Name) and node.value.id == 'sys' and node.attr == 'argv'


def _is_sys_argv_zero(node: ast.AST) -> bool:
    if not isinstance(node, ast.Subscript):
        return False
    if not _is_sys_argv_attr(node.value):
        return False
    index = unwrap_subscript_slice(node)
    return is_literal_value(index, 0)


def _is_starred_list_argv(node: ast.AST) -> bool:
    if not isinstance(node, ast.Starred):
        return False
    value = node.value
    if not isinstance(value, ast.Call):
        return False
    if not isinstance(value.func, ast.Name) or value.func.id != 'list':
        return False
    return (
        len(value.args) == 1 and isinstance(value.args[0], ast.Name) and value.args[0].id == 'argv'
    )

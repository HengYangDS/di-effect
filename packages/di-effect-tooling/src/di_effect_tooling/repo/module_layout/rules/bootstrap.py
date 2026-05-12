"""Bootstrap and entrypoint helpers for module-layout governance.

Responsibility: classify bootstrap setup and ``__main__`` execution surfaces in one module AST.
Usage: import from rule modules that need bootstrap or main-guard inspection.
Boundary: AST bootstrap analysis only; no schema loading, filesystem IO, or reporting behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.python_ast.resolution.literals import is_literal_value
from di_effect_tooling.repo.python_ast.resolution.literals import literal_value

# ============================================================================
# Types and Constants
# ============================================================================

_BOOTSTRAP_ASSIGNMENT_NAMES = {
    'PACKAGE_DIRS',
    'ROOT',
    'ROOT_VALUE',
    '_SCRIPT_PATH',
    '_SCRIPT_REPO_ROOT',
    '_SCRIPT_REPO_ROOT_VALUE',
    'message',
    'repo_root_value',
}
_BOOTSTRAP_ASSIGNMENT_PREFIXES = (
    '_REPO_',
    '_SCRIPT_',
    'ROOT_',
)
BOOTSTRAP_FRIENDLY_CONTEXTS = {
    'entrypoint',
    'example',
    'pytest_plugin',
    'script',
    'script_shared',
    'tool',
}
MAIN_IMPORT_BOUND_CONTEXTS = BOOTSTRAP_FRIENDLY_CONTEXTS | {
    'checker_engine',
    'cli_aggregator',
    'package_cli',
}
MAIN_FACTORY_CALL_NAMES = {
    'RootIssueCheck',
    'ScopedIssueCheck',
    'container_plan_main',
    'issue_check_dispatch_main',
    'parsed_check_main',
    'typer_app_main',
}
_BOOTSTRAP_CALL_NAMES = {
    'bootstrap_analysis_entrypoint',
    'bootstrap_autonomy_entrypoint',
    'bootstrap_ci_entrypoint',
    'bootstrap_docs_entrypoint',
    'bootstrap_entrypoint',
    'bootstrap_governance_entrypoint',
    'bootstrap_openspec_entrypoint',
    'bootstrap_python_entrypoint',
    'bootstrap_quality_entrypoint',
    'bootstrap_runtime_entrypoint',
    'bootstrap_scenario_entrypoint',
    'bootstrap_tests_entrypoint',
    'bootstrap_work_tracking_entrypoint',
    'bootstrap_workspace_entrypoint',
    'bootstrap_repo_paths',
    'configure_pycache_prefix',
    'root_path_bootstrap.bootstrap_repo_paths',
    'sys.path.insert',
}
_MISSING_LITERAL = object()

# ============================================================================
# Public API
# ============================================================================


def has_main_guard(tree: ast.Module) -> bool:
    """Return whether one module includes a ``__main__`` guard."""
    return any(_is_main_guard(node) for node in tree.body)


def main_guard_span(tree: ast.Module) -> Tuple[Optional[int], Optional[int]]:
    """Return the line span of the top-level ``__main__`` guard."""
    for node in tree.body:
        if isinstance(node, ast.If) and _is_main_guard(node):
            start = getattr(node, 'lineno', None)
            end = getattr(node, 'end_lineno', None) or start
            return start, end
    return None, None


def main_def_line(tree: ast.Module) -> Optional[int]:
    """Return the line number of the top-level ``main`` execution surface."""
    callable_name = _main_guard_called_name(tree)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == 'main':
            return getattr(node, 'lineno', None)
        if is_main_assignment_declaration(node):
            return getattr(node, 'lineno', None)
        if callable_name and _import_binds_name(node, callable_name):
            return getattr(node, 'lineno', None)
    return None


def main_import_line(tree: ast.Module) -> Optional[int]:
    """Return the line number of the top-level import that binds the guard callable."""
    callable_name = _main_guard_called_name(tree)
    if not callable_name:
        return None
    for node in tree.body:
        if _import_binds_name(node, callable_name):
            return getattr(node, 'lineno', None)
    return None


def top_level_call_name(node: ast.AST) -> Optional[str]:
    """Return a dotted top-level call name when available."""
    if isinstance(node, ast.Name):
        return node.id
    if not isinstance(node, ast.Attribute):
        return None
    root = top_level_call_name(node.value)
    if root is None:
        return node.attr
    return f'{root}.{node.attr}'


def is_bootstrap_assignment(node: ast.AST) -> bool:
    """Return whether one assignment-like node belongs to bootstrap setup."""
    target_names = _assignment_target_names(node)
    if not target_names:
        return False
    return all(_is_bootstrap_binding_name(name) for name in target_names)


def is_bootstrap_statement(node: ast.AST, *, allowed_calls: Sequence[str] = ()) -> bool:
    """Return whether one top-level statement belongs to bootstrap setup."""
    if _is_package_bootstrap_import_guard(node):
        return True
    if is_bootstrap_assignment(node):
        return True
    if _is_bootstrap_call_assignment(node, allowed_calls=allowed_calls):
        return True
    if _is_bootstrap_call_statement(node, allowed_calls=allowed_calls):
        return True
    if isinstance(node, ast.Pass):
        return True
    if isinstance(node, ast.If):
        return all(
            is_bootstrap_statement(stmt, allowed_calls=allowed_calls)
            or isinstance(stmt, (ast.Break, ast.Continue, ast.Raise))
            for stmt in [*node.body, *node.orelse]
        )
    if isinstance(node, ast.For):
        return all(
            is_bootstrap_statement(stmt, allowed_calls=allowed_calls)
            or isinstance(stmt, (ast.Break, ast.Continue, ast.Raise))
            for stmt in [*node.body, *node.orelse]
        )
    return False


def is_main_assignment_declaration(node: ast.AST) -> bool:
    """Return whether one assignment declares the canonical ``main`` callable."""
    target, value = _main_assignment_parts(node)
    if target is None or value is None:
        return False
    if isinstance(value, ast.Call):
        return top_level_call_name(value.func) in MAIN_FACTORY_CALL_NAMES
    return False


# ============================================================================
# Private Helpers
# ============================================================================


def _main_assignment_parts(node: ast.AST) -> Tuple[Optional[ast.Name], Optional[ast.AST]]:
    target = None
    value = None
    if isinstance(node, ast.Assign):
        if len(node.targets) != 1:
            return None, None
        target = node.targets[0]
        value = node.value
    elif isinstance(node, ast.AnnAssign):
        target = node.target
        value = node.value
    if not isinstance(target, ast.Name) or target.id != 'main':
        return None, None
    return target, value


def _import_binds_name(node: ast.AST, name: str) -> bool:
    if not isinstance(node, (ast.Import, ast.ImportFrom)):
        return False
    return any((alias.asname or alias.name) == name for alias in node.names)


def _assignment_value(node: ast.AST) -> Optional[ast.AST]:
    if isinstance(node, ast.Assign):
        return node.value
    if isinstance(node, ast.AnnAssign):
        return node.value
    return None


def _is_bootstrap_call_assignment(
    node: ast.AST,
    *,
    allowed_calls: Sequence[str],
) -> bool:
    value = _assignment_value(node)
    if not isinstance(value, ast.Call):
        return False
    call_name = top_level_call_name(value.func)
    if call_name is None:
        return False
    return call_name in {*_BOOTSTRAP_CALL_NAMES, *allowed_calls}


def _main_guard_called_name(tree: ast.Module) -> Optional[str]:
    for node in tree.body:
        if isinstance(node, ast.If) and _is_main_guard(node):
            callable_node = _main_guard_callable(node)
            if callable_node is None or not isinstance(callable_node.func, ast.Name):
                return None
            return callable_node.func.id
    return None


def _is_main_guard(node: ast.AST) -> bool:
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if not isinstance(test, ast.Compare):
        return False
    if len(test.ops) != 1 or len(test.comparators) != 1:
        return False
    left = test.left
    right = test.comparators[0]

    def _is_name(expr: ast.AST) -> bool:
        return isinstance(expr, ast.Name) and expr.id == '__name__'

    def _is_main(expr: ast.AST) -> bool:
        return is_literal_value(expr, '__main__')

    return (_is_name(left) and _is_main(right)) or (_is_name(right) and _is_main(left))


def _main_guard_callable(node: ast.If) -> Optional[ast.Call]:
    if len(node.body) != 1:
        return None
    raise_node = node.body[0]
    if not isinstance(raise_node, ast.Raise):
        return None
    exc = raise_node.exc
    if not isinstance(exc, ast.Call):
        return None
    if not _is_system_exit_call(exc):
        return None
    callable_node = exc.args[0]
    if not isinstance(callable_node, ast.Call):
        return None
    if callable_node.args:
        return None
    return callable_node


def _is_system_exit_call(node: Optional[ast.AST]) -> bool:
    if not isinstance(node, ast.Call):
        return False
    return (
        isinstance(node.func, ast.Name)
        and node.func.id == 'SystemExit'
        and len(node.args) == 1
        and not node.keywords
    )


def _is_package_bootstrap_import_guard(node: ast.AST) -> bool:
    if not isinstance(node, ast.If):
        return False
    statements = [*node.body, *node.orelse]
    if not statements:
        return False
    if not all(isinstance(stmt, (ast.Import, ast.ImportFrom)) for stmt in statements):
        return False
    return _is_empty_package_guard(node.test)


def _is_empty_package_guard(node: ast.AST) -> bool:
    if not isinstance(node, ast.Compare):
        return False
    if len(node.ops) != 1 or len(node.comparators) != 1:
        return False
    if not (isinstance(node.left, ast.Name) and node.left.id == '__package__'):
        return False
    comparator = node.comparators[0]
    values: Tuple[object, ...]
    if isinstance(comparator, (ast.Set, ast.Tuple, ast.List)):
        values = tuple(
            value
            for element in comparator.elts
            for value in (literal_value(element, default=_MISSING_LITERAL),)
            if value is not _MISSING_LITERAL
        )
    else:
        value = literal_value(comparator, default=_MISSING_LITERAL)
        if value is _MISSING_LITERAL:
            return False
        values = (value,)
    return isinstance(node.ops[0], (ast.In, ast.Eq)) and set(values) <= {None, ''}


def _assignment_target_names(node: ast.AST) -> Tuple[str, ...]:
    names: List[str] = []
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name):
                names.append(target.id)
    elif isinstance(node, (ast.AnnAssign, ast.AugAssign)) and isinstance(node.target, ast.Name):
        names.append(node.target.id)
    return tuple(names)


def _is_bootstrap_binding_name(name: str) -> bool:
    if name in _BOOTSTRAP_ASSIGNMENT_NAMES:
        return True
    return name.startswith(_BOOTSTRAP_ASSIGNMENT_PREFIXES)


def _is_bootstrap_call_name(name: Optional[str], allowed_calls: Sequence[str]) -> bool:
    if name is None:
        return False
    if name in _BOOTSTRAP_CALL_NAMES:
        return True
    return name in set(allowed_calls)


def _is_bootstrap_call_statement(node: ast.AST, *, allowed_calls: Sequence[str]) -> bool:
    if not isinstance(node, ast.Expr) or not isinstance(node.value, ast.Call):
        return False
    return _is_bootstrap_call_name(top_level_call_name(node.value.func), allowed_calls)

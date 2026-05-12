"""Thin entrypoint delegation AST helpers.

Responsibility: detect the canonical package module delegated by one direct entrypoint residue.
Usage: import the public extractors when residue projection or policy checks need delegation lookup.
Boundary: parse AST only; no filesystem access, imports, or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Dict
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value

# ============================================================================
# Types and Constants
# ============================================================================

_RUN_MODULE_MAIN_PROVIDER_MODULES = frozenset({'repo_path_bootstrap'})
_RUN_APP_PROVIDER_MODULES = frozenset({'di_effect_tooling.cli.runtime_support.entrypoint'})
_RUN_MODULE_MAIN_TARGET_ARG_COUNT = 2
_RUN_MODULE_MAIN_TARGET_ARG_INDEX = 1

# ============================================================================
# Public API
# ============================================================================


def extract_delegated_main_module(
    text: str,
    *,
    filename: str = '<unknown>',
) -> Optional[str]:
    """Return one delegated package module from direct-entrypoint source text."""
    try:
        tree = ast.parse(text, filename=filename)
    except SyntaxError:
        return None
    return extract_delegated_main_module_tree(tree)


def extract_delegated_main_module_tree(tree: ast.AST) -> Optional[str]:
    """Return one delegated package module from one entrypoint AST."""
    delegated = _run_module_main_target_module(tree)
    if delegated is not None:
        return delegated
    delegated = _run_app_target_module(tree)
    if delegated is not None:
        return delegated
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or not node.module:
            continue
        if any(alias.name == 'main' for alias in node.names):
            return str(node.module).strip() or None
    return None


# ============================================================================
# Private Helpers
# ============================================================================


def _run_module_main_target_module(tree: ast.AST) -> Optional[str]:
    function_names, module_aliases = _run_module_main_bindings(tree)
    if not function_names and not module_aliases:
        return None
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        target_module = _delegated_module_literal(
            node,
            function_names=function_names,
            module_aliases=module_aliases,
        )
        if target_module is not None:
            return target_module
    return None


def _run_module_main_bindings(tree: ast.AST) -> Tuple[Set[str], Set[str]]:
    function_names = set()
    module_aliases = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module in _RUN_MODULE_MAIN_PROVIDER_MODULES:
            for alias in node.names:
                if alias.name != 'run_module_main':
                    continue
                function_names.add(alias.asname or alias.name)
            continue
        if not isinstance(node, ast.Import):
            continue
        for alias in node.names:
            if alias.name not in _RUN_MODULE_MAIN_PROVIDER_MODULES:
                continue
            module_aliases.add(alias.asname or alias.name.rsplit('.', maxsplit=1)[-1])
    return function_names, module_aliases


def _run_app_target_module(tree: ast.AST) -> Optional[str]:
    function_names, module_aliases, app_modules = _run_app_bindings(tree)
    if not function_names and not module_aliases:
        return None
    if not app_modules:
        return None
    for node in ast.walk(tree):
        delegated = _delegated_run_app_module(
            node,
            function_names=function_names,
            module_aliases=module_aliases,
            app_modules=app_modules,
        )
        if delegated is not None:
            return delegated
    return None


def _run_app_bindings(tree: ast.AST) -> Tuple[Set[str], Set[str], Dict[str, str]]:
    function_names: Set[str] = set()
    module_aliases: Set[str] = set()
    app_modules: Dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            _collect_run_app_importfrom(
                node,
                function_names=function_names,
                app_modules=app_modules,
            )
            continue
        if isinstance(node, ast.Import):
            _collect_run_app_import(node, module_aliases=module_aliases)
    return function_names, module_aliases, app_modules


def _delegated_module_literal(
    node: ast.Call,
    *,
    function_names: Set[str],
    module_aliases: Set[str],
) -> Optional[str]:
    if not _is_run_module_main_call(
        node.func,
        function_names=function_names,
        module_aliases=module_aliases,
    ):
        return None
    if len(node.args) >= _RUN_MODULE_MAIN_TARGET_ARG_COUNT:
        target_module = _string_literal(node.args[_RUN_MODULE_MAIN_TARGET_ARG_INDEX])
        if target_module is not None:
            return target_module
    for keyword in node.keywords:
        if keyword.arg != 'target_module':
            continue
        target_module = _string_literal(keyword.value)
        if target_module is not None:
            return target_module
    return None


def _delegated_run_app_module(
    node: ast.AST,
    *,
    function_names: Set[str],
    module_aliases: Set[str],
    app_modules: Dict[str, str],
) -> Optional[str]:
    if not isinstance(node, ast.Call):
        return None
    if not _is_run_app_call(
        node.func,
        function_names=function_names,
        module_aliases=module_aliases,
    ):
        return None
    if node.args:
        delegated = _imported_app_module(node.args[0], app_modules=app_modules)
        if delegated is not None:
            return delegated
    for keyword in node.keywords:
        if keyword.arg != 'app':
            continue
        delegated = _imported_app_module(keyword.value, app_modules=app_modules)
        if delegated is not None:
            return delegated
    return None


def _collect_run_app_importfrom(
    node: ast.ImportFrom,
    *,
    function_names: Set[str],
    app_modules: Dict[str, str],
) -> None:
    if node.module in _RUN_APP_PROVIDER_MODULES:
        for alias in node.names:
            if alias.name != 'run_app':
                continue
            function_names.add(alias.asname or alias.name)
        return
    for alias in node.names:
        if alias.name != 'app':
            continue
        app_modules[alias.asname or alias.name] = str(node.module).strip()


def _collect_run_app_import(node: ast.Import, *, module_aliases: Set[str]) -> None:
    for alias in node.names:
        if alias.name not in _RUN_APP_PROVIDER_MODULES:
            continue
        module_aliases.add(alias.asname or alias.name.rsplit('.', maxsplit=1)[-1])


def _is_run_module_main_call(
    node: ast.expr,
    *,
    function_names: Set[str],
    module_aliases: Set[str],
) -> bool:
    if isinstance(node, ast.Name):
        return node.id in function_names
    if not isinstance(node, ast.Attribute) or node.attr != 'run_module_main':
        return False
    if not isinstance(node.value, ast.Name):
        return False
    return node.value.id in module_aliases


def _is_run_app_call(
    node: ast.expr,
    *,
    function_names: Set[str],
    module_aliases: Set[str],
) -> bool:
    if isinstance(node, ast.Name):
        return node.id in function_names
    if not isinstance(node, ast.Attribute) or node.attr != 'run_app':
        return False
    if not isinstance(node.value, ast.Name):
        return False
    return node.value.id in module_aliases


def _imported_app_module(node: ast.expr, *, app_modules: Dict[str, str]) -> Optional[str]:
    if not isinstance(node, ast.Name):
        return None
    return app_modules.get(node.id)


def _string_literal(node: ast.expr) -> Optional[str]:
    value = string_literal_value(node)
    if value is None:
        return None
    value = value.strip()
    return value or None

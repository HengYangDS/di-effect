"""Import-surface rules for module-layout governance.

Responsibility: evaluate import ordering and import-time side effects for one module surface.
Usage: import from the module-layout checker when validating import discipline.
Boundary: import-surface analysis only; no export thresholds, git access, or reporting behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.module_layout.context.calls import context_allowed_top_level_calls
from di_effect_tooling.repo.module_layout.rules.ast_nodes import is_docstring
from di_effect_tooling.repo.module_layout.rules.bootstrap import is_bootstrap_statement
from di_effect_tooling.repo.module_layout.rules.bootstrap import top_level_call_name
from di_effect_tooling.repo.module_layout.topology.targets.context import (
    path_allowed_top_level_calls,
)

# ============================================================================
# Public API
# ============================================================================


def import_block_violations(
    tree: ast.Module,
    context: str,
    *,
    root: Optional[Path] = None,
    path: Optional[Path] = None,
    schema: Optional[dict] = None,
) -> List[str]:
    """Return import-block violations for one module context."""
    if context in (
        'checker_engine',
        'cli_aggregator',
        'entrypoint',
        'example',
        'package_cli',
        'pytest_plugin',
        'script',
        'script_shared',
        'tool',
    ):
        return _script_import_violations(
            tree,
            allowed_calls=_allowed_top_level_call_names(
                context,
                root=root,
                path=path,
                schema=schema,
            ),
        )
    return _module_import_violations(tree)


def side_effect_violations(
    tree: ast.Module,
    context: str,
    *,
    root: Path,
    path: Path,
    schema: dict,
) -> List[str]:
    """Return import-time side-effect violations."""
    allowed_calls = set(context_allowed_top_level_calls(schema, context))
    allowed_calls.update(path_allowed_top_level_calls(root, path, schema))
    issues: List[str] = []
    for node in tree.body:
        if is_docstring(node):
            continue
        if is_bootstrap_statement(node, allowed_calls=tuple(sorted(allowed_calls))):
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call_name = top_level_call_name(node.value.func)
            if call_name is not None and call_name in allowed_calls:
                continue
        if isinstance(node, ast.Expr):
            issues.append('Import-time expression (side effect) is not allowed')
            break
    return issues


def dead_bootstrap_binding_violations(tree: ast.Module) -> List[str]:
    """Return violations for unused ``bootstrap_entrypoint(...)`` root bindings."""
    issues: List[str] = []
    for node in tree.body:
        binding_name = _entrypoint_root_bootstrap_binding_name(node)
        if binding_name is None:
            continue
        if _name_has_load_usage(tree, binding_name):
            continue
        issues.append(f'Unused bootstrap root binding `{binding_name}` is not allowed')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _allowed_top_level_call_names(
    context: str,
    *,
    root: Optional[Path],
    path: Optional[Path],
    schema: Optional[dict],
) -> Tuple[str, ...]:
    if schema is None:
        return ()
    allowed = set(context_allowed_top_level_calls(schema, context))
    if root is not None and path is not None:
        allowed.update(path_allowed_top_level_calls(root, path, schema))
    return tuple(sorted(allowed))


def _entrypoint_root_bootstrap_binding_name(node: ast.AST) -> Optional[str]:
    target: Optional[ast.Name] = None
    value: Optional[ast.AST] = None
    if isinstance(node, ast.Assign):
        if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            return None
        target = node.targets[0]
        value = node.value
    elif isinstance(node, ast.AnnAssign):
        if not isinstance(node.target, ast.Name):
            return None
        target = node.target
        value = node.value
    if target is None or value is None:
        return None
    if target.id not in {'RETIRED_ENTRYPOINT_ROOT', '_RETIRED_ENTRYPOINT_ROOT'}:
        return None
    if not isinstance(value, ast.Call):
        return None
    return target.id if top_level_call_name(value.func) == 'bootstrap_entrypoint' else None


def _name_has_load_usage(tree: ast.Module, name: str) -> bool:
    return any(
        isinstance(node, ast.Name) and node.id == name and isinstance(node.ctx, ast.Load)
        for node in ast.walk(tree)
    )


def _script_import_violations(
    tree: ast.Module,
    *,
    allowed_calls: Tuple[str, ...],
) -> List[str]:
    issues: List[str] = []
    saw_import = False
    saw_non_bootstrap_gap = False
    for node in tree.body:
        if is_docstring(node):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if saw_non_bootstrap_gap:
                issues.append('Import appears after non-import statement')
                break
            saw_import = True
            continue
        if saw_import and is_bootstrap_statement(node, allowed_calls=allowed_calls):
            continue
        if saw_import:
            saw_non_bootstrap_gap = True
    return issues


def _module_import_violations(tree: ast.Module) -> List[str]:
    issues: List[str] = []
    saw_non_import = False
    seen_import = False
    for node in tree.body:
        if is_docstring(node):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if saw_non_import and seen_import:
                issues.append('Import appears after non-import statement')
            seen_import = True
            continue
        saw_non_import = True
    return issues

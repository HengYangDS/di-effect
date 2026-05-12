"""Definition-surface rules for module-layout governance.

Responsibility: evaluate export, forwarding, wrapper, and state-placement rules for definitions.
Usage: import from the module-layout checker when validating library definition surfaces.
Boundary: definition-surface analysis only; no size thresholds, schema loading, or reporting.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.repo.module_layout.contract import ModuleLayoutContract
from di_effect_tooling.repo.module_layout.rules.bindings import all_assign_line
from di_effect_tooling.repo.module_layout.rules.bindings import all_entries
from di_effect_tooling.repo.module_layout.rules.definitions import _collect_defined_names
from di_effect_tooling.repo.module_layout.rules.definitions import _collect_imported_names
from di_effect_tooling.repo.python_ast.patterns import is_docstring_expr

# ============================================================================
# Public API
# ============================================================================


def empty_export_shell_violations(tree: ast.Module, context: str) -> List[str]:
    """Return violations for empty ``__all__`` shells without a real export contract."""
    if context == 'package_boundary':
        return []
    exported_entries = all_entries(tree)
    if exported_entries != []:
        return []
    return [
        'Empty __all__ export shell is not allowed; omit __all__ when no export contract exists'
    ]


def import_only_shell_violations(tree: ast.Module, path: Path) -> List[str]:
    """Return violations for import-only shell modules outside explicit compat/package boundaries."""
    if path.name == '__init__.py' or 'di_effect_compat' in str(path):
        return []
    body = _body_without_docstring(tree)
    if not body:
        return []
    if not all(isinstance(node, (ast.Import, ast.ImportFrom, ast.Assign)) for node in body):
        return []
    imported = 0
    for node in body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imported += 1
            continue
        if _is_all_assign(node):
            continue
        return []
    if imported == 0:
        return []
    return ['Import-only shell module is not allowed; import concrete authorities directly']


def public_export_violations(
    tree: ast.Module,
    context: str,
    *,
    targeted: bool = False,
) -> List[str]:
    """Return violations for explicit export surfaces in concrete modules."""
    _ = targeted
    if context == 'package_boundary':
        return []
    if all_assign_line(tree) is None:
        return []
    if all_entries(tree) == []:
        return []
    return ['Explicit __all__ export surface is not allowed; expose concrete definitions only']


def optional_handle_violations(tree: ast.Module, context: str) -> List[str]:
    """Return optional-handle naming violations."""
    if context != 'library':
        return []
    issues: List[str] = []
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            continue
        name = target.id
        if name.startswith('_'):
            continue
        if _is_optional_call(node.value):
            issues.append('Optional dependency handles must be private (prefix underscore)')
            break
    return issues


def trivial_alias_violations(tree: ast.Module, context: str) -> List[str]:
    """Return trivial-alias violations."""
    if context != 'library':
        return []
    issues: List[str] = []
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        target = None
        value = None
        if isinstance(node, ast.Assign):
            if len(node.targets) != 1:
                continue
            target = node.targets[0]
            value = node.value
        elif isinstance(node, ast.AnnAssign):
            target = node.target
            value = node.value
        if not isinstance(target, ast.Name) or not isinstance(value, ast.Name):
            continue
        target_name = target.id
        if target_name.startswith('__'):
            continue
        if target_name.startswith('_') and target_name.lstrip('_') == value.id:
            issues.append('Trivial alias with leading underscore is not allowed')
            break
    return issues


def pure_forwarding_module_violations(
    tree: ast.Module,
    path: Path,
    contract: Optional[ModuleLayoutContract],
) -> List[str]:
    """Return pure-forwarding-module violations."""
    if contract is None or contract.reach != 'public':
        return []
    if 'di_effect_compat' in str(path):
        return []
    issue = _pure_forwarding_module_issue(tree)
    return [issue] if issue else []


def trivial_wrapper_violations(tree: ast.Module, context: str) -> List[str]:
    """Return trivial-wrapper violations."""
    if context != 'library':
        return []
    for node in tree.body:
        if _is_trivial_wrapper(node):
            return ['Trivial public wrapper must add rationale or inline logic']
    return []


def package_boundary_violations(tree: ast.Module, context: str) -> List[str]:
    """Return declaration-only boundary violations for package ``__init__`` modules."""
    if context != 'package_boundary':
        return []
    issues: List[str] = []
    if any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in tree.body):
        issues.append(
            'Package boundary modules must not import or forward symbols; import concrete '
            'submodules directly'
        )
    if all_assign_line(tree) is not None:
        issues.append(
            'Package boundary modules must not define __all__; keep package roots declaration-only'
        )
    if any(
        isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        for node in tree.body
    ):
        issues.append(
            'Package boundary modules must not define top-level functions or classes; '
            'move behavior into concrete submodules'
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _is_optional_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Name) and func.id == 'optional') or (
        isinstance(func, ast.Attribute) and func.attr == 'optional'
    )


def _pure_forwarding_module_issue(tree: ast.Module) -> Optional[str]:
    exported_entries = all_entries(tree)
    if not exported_entries:
        return None
    if _collect_defined_names(tree):
        return None
    imported = _collect_imported_names(tree)
    if all(entry in imported for entry in exported_entries):
        return 'Pure forwarding module is not allowed outside Python-portability boundary'
    return None


def _is_wrapper_exempt(node: ast.AST) -> bool:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return True
    return bool(node.name.startswith('_') or ast.get_docstring(node) or node.decorator_list)


def _wrapper_call(node: ast.AST) -> Optional[ast.Call]:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    if len(node.body) != 1:
        return None
    stmt = node.body[0]
    if not isinstance(stmt, ast.Return):
        return None
    call = stmt.value
    if not isinstance(call, ast.Call) or call.keywords:
        return None
    return call


def _call_matches_params(call: ast.Call, args: ast.arguments) -> bool:
    if args.vararg or args.kwarg or args.kwonlyargs:
        return False
    params = [arg.arg for arg in args.args]
    arg_names = []
    for arg in call.args:
        if not isinstance(arg, ast.Name):
            return False
        arg_names.append(arg.id)
    return params == arg_names


def _body_without_docstring(tree: ast.Module) -> List[ast.stmt]:
    body = list(tree.body)
    if not body:
        return body
    first = body[0]
    if not isinstance(first, ast.Expr):
        return body
    if not is_docstring_expr(first):
        return body
    return body[1:]


def _is_all_assign(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == '__all__'
    )


def _is_trivial_wrapper(node: ast.AST) -> bool:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    if _is_wrapper_exempt(node):
        return False
    call = _wrapper_call(node)
    if call is None:
        return False
    return _call_matches_params(call, node.args)

"""Ordering-surface rules for module-layout governance.

Responsibility: evaluate definition ordering and module-state placement rules.
Usage: import from the module-layout checker when validating library ordering constraints.
Boundary: ordering analysis only; no export validation, wrapper checks, or schema thresholds.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List

from di_effect_tooling.repo.module_layout.rules.ast_nodes import is_docstring
from di_effect_tooling.repo.module_layout.rules.definitions import _definition_time_private_names

# ============================================================================
# Public API
# ============================================================================


def public_private_violations(tree: ast.Module) -> List[str]:
    """Return public/private ordering violations."""
    issues: List[str] = []
    definition_time_private_names = set(_definition_time_private_names(tree))
    saw_private = False
    saw_public_after_private = False
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if _is_type_declaration_definition(node):
                continue
            name = node.name
            if name.startswith('_'):
                if name in definition_time_private_names:
                    continue
                if not saw_public_after_private:
                    saw_private = True
                continue
            if saw_private:
                saw_public_after_private = True
    if saw_public_after_private:
        issues.append('Public definitions appear after private helpers')
    return issues


def module_state_violations(tree: ast.Module) -> List[str]:
    """Return module-state placement violations."""
    issues: List[str] = []
    saw_def = False
    saw_state = False
    for node in tree.body:
        if is_docstring(node):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if _is_type_declaration_definition(node):
                continue
            if saw_state:
                issues.append('Module state must be contiguous at end (defs after state)')
                break
            saw_def = True
            continue
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            if saw_def:
                saw_state = True
            continue
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _is_type_declaration_definition(node: ast.AST) -> bool:
    """Return whether one top-level class is typing-only definition support."""
    if not isinstance(node, ast.ClassDef):
        return False
    if node.name.endswith('Protocol'):
        return True
    return any((_base_name(base) or '').endswith(('Protocol', 'TypedDict')) for base in node.bases)


def _base_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return _base_name(node.value)
    return ''

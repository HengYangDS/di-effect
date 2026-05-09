"""Divider-requirement rules for module-layout governance.

Responsibility: decide when divider structure becomes mandatory for one module.
Usage: import from the module-layout checker and normalization control.
Boundary: requirement gating only; spacing and section-content checks stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.module_layout.rules.ast_nodes import is_docstring
from di_effect_tooling.repo.module_layout.rules.bindings import is_all_assign
from di_effect_tooling.repo.module_layout.rules.bootstrap import BOOTSTRAP_FRIENDLY_CONTEXTS
from di_effect_tooling.repo.module_layout.rules.bootstrap import is_bootstrap_assignment
from di_effect_tooling.repo.module_layout.rules.constants import MIN_CONTENT_SECTIONS

# ============================================================================
# Public API
# ============================================================================


def divider_required(tree: ast.Module, _lines: List[str], context: str) -> bool:
    """Return whether divider structure is required for one module."""
    if context == 'package_boundary':
        return False
    if not _has_non_docstring_content(tree):
        return False
    first_def_line, has_public_defs, has_private_defs = _definition_layout_flags(tree)
    has_constants, has_module_state = _assignment_layout_flags(
        tree,
        first_def_line=first_def_line,
        context=context,
    )
    content_sections = sum((has_constants, has_public_defs, has_private_defs, has_module_state))
    return content_sections >= MIN_CONTENT_SECTIONS


# ============================================================================
# Private Helpers
# ============================================================================


def _has_non_docstring_content(tree: ast.Module) -> bool:
    return any(not is_docstring(node) for node in tree.body)


def _definition_layout_flags(tree: ast.Module) -> Tuple[Optional[int], bool, bool]:
    definitions = [
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    ]
    first_def_line = min((node.lineno for node in definitions), default=None)
    has_public_defs = any(not node.name.startswith('_') for node in definitions)
    has_private_defs = any(node.name.startswith('_') for node in definitions)
    return first_def_line, has_public_defs, has_private_defs


def _assignment_layout_flags(
    tree: ast.Module,
    *,
    first_def_line: Optional[int],
    context: str,
) -> Tuple[bool, bool]:
    has_constants = False
    has_module_state = False
    for node in tree.body:
        if not _is_top_level_assignment(node):
            continue
        if first_def_line is None or node.lineno < first_def_line:
            if context in BOOTSTRAP_FRIENDLY_CONTEXTS and is_bootstrap_assignment(node):
                continue
            has_constants = True
            continue
        if node.lineno > first_def_line:
            has_module_state = True
    return has_constants, has_module_state


def _is_top_level_assignment(node: ast.AST) -> bool:
    return isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)) and not is_all_assign(node)

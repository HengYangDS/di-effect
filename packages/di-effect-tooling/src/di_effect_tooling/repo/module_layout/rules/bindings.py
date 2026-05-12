"""Export-binding helpers for module-layout governance.

Responsibility: inspect ``__all__`` assignments and literal export entries in one module AST.
Usage: import from rule modules that need export-binding queries.
Boundary: export-binding inspection only; no definition ordering, bootstrap, or reporting behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Optional

from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value

# ============================================================================
# Public API
# ============================================================================


def all_assign_lines(tree: ast.Module) -> List[int]:
    """Return top-level ``__all__`` assignment line numbers."""
    lines: List[int] = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == '__all__':
                    lines.append(node.lineno)
        elif (
            isinstance(node, (ast.AnnAssign, ast.AugAssign))
            and isinstance(node.target, ast.Name)
            and node.target.id == '__all__'
        ):
            lines.append(node.lineno)
    return lines


def all_assign_line(tree: ast.Module) -> Optional[int]:
    """Return the first top-level ``__all__`` assignment line."""
    lines = all_assign_lines(tree)
    return min(lines) if lines else None


def is_all_assign(node: ast.AST) -> bool:
    """Return whether one AST node assigns ``__all__``."""
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == '__all__':
                return True
    elif (
        isinstance(node, (ast.AnnAssign, ast.AugAssign))
        and isinstance(node.target, ast.Name)
        and node.target.id == '__all__'
    ):
        return True
    return False


def all_entries(tree: ast.Module) -> Optional[List[str]]:
    """Return literal ``__all__`` entries when available."""
    for node in tree.body:
        if not is_all_assign(node):
            continue
        value = getattr(node, 'value', None)
        if not isinstance(value, (ast.List, ast.Tuple)):
            return None
        entries: List[str] = []
        for elt in value.elts:
            entry = string_literal_value(elt)
            if entry is None:
                return None
            entries.append(entry)
        return entries
    return None

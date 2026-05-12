"""AST-node shape helpers for module-layout governance.

Responsibility: expose docstring detection and top-level node-span queries reused by rule modules.
Usage: import from rule modules that need AST node typing or node-neighborhood inspection.
Boundary: AST shape inspection only; no policy loading, filesystem IO, or reporting behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.python_ast.patterns import is_docstring_expr
from di_effect_tooling.repo.python_ast.patterns import top_level_statement_spans

# ============================================================================
# Public API
# ============================================================================


def is_docstring(node: ast.AST) -> bool:
    """Return whether one AST node is a docstring expression."""
    return is_docstring_expr(node)


def decorator_base_name(node: ast.AST) -> str:
    """Return the base name for one decorator AST node."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ''


def collect_top_level_nodes(tree: ast.Module) -> List[Tuple[str, int, int]]:
    """Return top-level node kinds with start/end line spans."""
    nodes: List[Tuple[str, int, int]] = []
    total_lines = _module_total_lines(tree)
    for node, start_index, end_index in top_level_statement_spans(tree.body, total_lines):
        if is_docstring(node):
            continue
        kind = 'other'
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            kind = 'def'
        nodes.append((kind, start_index + 1, end_index))
    return nodes


def nearest_previous_node(
    nodes: List[Tuple[str, int, int]], line: int
) -> Optional[Tuple[str, int, int]]:
    """Return the nearest top-level node ending before one line."""
    return _nearest_node(nodes, line, use_previous=True)


def nearest_next_node(
    nodes: List[Tuple[str, int, int]], line: int
) -> Optional[Tuple[str, int, int]]:
    """Return the nearest top-level node starting after one line."""
    return _nearest_node(nodes, line, use_previous=False)


# ============================================================================
# Private Helpers
# ============================================================================


def _nearest_node(
    nodes: List[Tuple[str, int, int]],
    line: int,
    *,
    use_previous: bool,
) -> Optional[Tuple[str, int, int]]:
    nearest: Optional[Tuple[str, int, int]] = None
    for node in nodes:
        if use_previous:
            if node[2] < line and (nearest is None or node[2] > nearest[2]):
                nearest = node
            continue
        if node[1] > line and (nearest is None or node[1] < nearest[1]):
            nearest = node
    return nearest


def _module_total_lines(tree: ast.Module) -> int:
    line_numbers = [
        int(line)
        for node in ast.walk(tree)
        for line in (getattr(node, 'end_lineno', None), getattr(node, 'lineno', None))
        if isinstance(line, int)
    ]
    return max(line_numbers or [1])

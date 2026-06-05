"""Python AST literal resolution helpers.

Responsibility: normalize literal node access for the active Python 3.12+ parser shape.
Usage: import literal helpers from AST inspection and policy modules.
Boundary: pure AST value extraction only; no scanning, issue formatting, or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

import ast

# ============================================================================
# Types and Constants
# ============================================================================

_MISSING = object()

# ============================================================================
# Public API
# ============================================================================


def literal_value(node: ast.AST, *, default: object = None) -> object:
    """Return one Python literal AST value from ``ast.Constant``."""
    if isinstance(node, ast.Constant):
        return node.value
    return default


def is_literal_value(node: ast.AST, expected: object) -> bool:
    """Return whether one literal AST node carries ``expected``."""
    return literal_value(node, default=_MISSING) == expected


def string_literal_value(node: ast.AST) -> str | None:
    """Return a string literal value from ``ast.Constant``."""
    value = literal_value(node, default=_MISSING)
    return value if isinstance(value, str) else None

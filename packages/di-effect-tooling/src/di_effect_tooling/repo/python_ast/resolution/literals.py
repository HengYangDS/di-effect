"""Python AST literal resolution helpers.

Responsibility: normalize literal node access across supported Python parser shapes.
Usage: import literal helpers from AST inspection and policy modules.
Boundary: pure AST value extraction only; no scanning, issue formatting, or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Optional

# ============================================================================
# Types and Constants
# ============================================================================

_MISSING = object()

# ============================================================================
# Public API
# ============================================================================


def literal_value(node: ast.AST, *, default: object = None) -> object:
    """Return one Python literal AST value across old and new parser node shapes."""
    if isinstance(node, ast.Constant):
        return node.value
    node_type = type(node).__name__
    if node_type in {'Str', 'Bytes'}:
        return getattr(node, 's', default)
    if node_type == 'Num':
        return getattr(node, 'n', default)
    if node_type == 'NameConstant':
        return getattr(node, 'value', default)
    return default


def is_literal_value(node: ast.AST, expected: object) -> bool:
    """Return whether one literal AST node carries ``expected``."""
    return literal_value(node, default=_MISSING) == expected


def string_literal_value(node: ast.AST) -> Optional[str]:
    """Return a string literal value across old and new parser node shapes."""
    value = literal_value(node, default=_MISSING)
    return value if isinstance(value, str) else None

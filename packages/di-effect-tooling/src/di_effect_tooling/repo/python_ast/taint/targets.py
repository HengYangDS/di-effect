"""Python AST target-name helpers.

Responsibility: extract assignment and with-target names from AST nodes.
Usage: import from AST visitors and scanners that need reusable target iteration.
Boundary: pure AST traversal only; no filesystem, policy loading, or diagnostics.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from collections.abc import Callable
from collections.abc import Iterator

# ============================================================================
# Public API
# ============================================================================


def iter_target_names(target: ast.AST) -> Iterator[str]:
    """Yield local names from assignment targets."""
    if isinstance(target, ast.Name):
        name = str(target.id or '').strip()
        if name:
            yield name
        return
    if isinstance(target, (ast.List, ast.Tuple)):
        for item in target.elts:
            yield from iter_target_names(item)


def iter_with_optional_target_names(
    node: ast.AST,
    *,
    context_matcher: Callable[[ast.AST], bool],
) -> Iterator[str]:
    """Yield optional target names from matching ``with`` items."""
    items = getattr(node, 'items', ())
    if not isinstance(items, list):
        return
    for item in items:
        context_expr = getattr(item, 'context_expr', None)
        optional_vars = getattr(item, 'optional_vars', None)
        if context_expr is None or optional_vars is None:
            continue
        if not context_matcher(context_expr):
            continue
        yield from iter_target_names(optional_vars)

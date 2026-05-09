"""Python AST call-resolution helpers.

Responsibility: resolve dotted attributes, direct calls, and argument lookups from AST nodes.
Usage: import from AST checks that need reusable call and attribute resolution primitives.
Boundary: pure AST analysis only; no filesystem, policy loading, or diagnostics.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from functools import partial
from typing import Callable
from typing import Collection
from typing import Optional
from typing import Set

# ============================================================================
# Public API
# ============================================================================


def bind_direct_call_matcher(*, attribute_name: str) -> Callable[..., bool]:
    """Return one direct-call matcher with a bound attribute name."""
    return partial(
        is_direct_call,
        attribute_name=attribute_name,
    )


def bind_call_argument_resolver(
    *, position: int, keyword: str
) -> Callable[[ast.Call], Optional[ast.AST]]:
    """Return one call-argument resolver with a bound position/keyword lookup."""
    return partial(
        call_argument,
        position=position,
        keyword=keyword,
    )


def attribute_chain(node: ast.AST) -> str:
    """Return the dotted attribute chain for ``ast.Name`` or ``ast.Attribute`` nodes."""
    if isinstance(node, ast.Name):
        return str(node.id or '').strip()
    if not isinstance(node, ast.Attribute):
        return ''
    prefix = attribute_chain(node.value)
    if not prefix:
        return str(node.attr or '').strip()
    return f'{prefix}.{node.attr}'


def is_direct_call(
    node: ast.AST,
    *,
    function_aliases: Set[str],
    module_aliases: Set[str],
    attribute_name: str,
) -> bool:
    """Return whether one call resolves through local function or module aliases."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in function_aliases
    if not isinstance(func, ast.Attribute):
        return False
    if str(func.attr or '').strip() != attribute_name:
        return False
    return attribute_chain(func.value) in module_aliases


def resolve_direct_or_attribute_call_issue_label(
    node: ast.AST,
    *,
    function_aliases: Collection[str],
    module_aliases: Collection[str],
    attribute_name: str,
    alias_issue_label: str,
    fallback_attribute_issue_label: Optional[str] = None,
) -> Optional[str]:
    """Return one issue label for a call resolved through function or module aliases."""
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Name):
        return alias_issue_label if str(func.id or '').strip() in function_aliases else None
    if not isinstance(func, ast.Attribute):
        return None
    if str(func.attr or '').strip() != attribute_name:
        return None
    if attribute_chain(func.value) in module_aliases:
        return alias_issue_label
    return fallback_attribute_issue_label


def call_argument(node: ast.Call, *, position: int, keyword: str) -> Optional[ast.AST]:
    """Return one call argument by positional slot or keyword name."""
    if len(node.args) > position:
        return node.args[position]
    for candidate in node.keywords:
        if str(candidate.arg or '').strip() == keyword:
            return candidate.value
    return None


def call_keyword_names(node: ast.Call) -> Set[str]:
    """Return explicit keyword names for one call."""
    return {str(keyword.arg or '').strip() for keyword in node.keywords if keyword.arg}

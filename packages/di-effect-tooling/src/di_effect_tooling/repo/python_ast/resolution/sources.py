"""Python AST recursive-source resolution helpers.

Responsibility: detect recursive taint, attribute-chain, and literal-suffix source patterns in AST nodes.
Usage: import from AST checks that need reusable recursive source matching behavior.
Boundary: pure AST analysis only; no filesystem, policy loading, or diagnostics.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from functools import partial
from typing import Callable
from typing import Collection
from typing import Iterable
from typing import Optional

from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value

from .calls import attribute_chain

# ============================================================================
# Public API
# ============================================================================


def bind_recursive_source_matcher(
    *,
    name_calls: Iterable[str] = (),
    direct_attribute_calls: Iterable[str] = (),
    recursive_attribute_calls: Iterable[str] = (),
    attribute_chains: Iterable[str] = (),
    recursive_binop_add: bool = False,
    descendant_string_literal_suffixes: Iterable[str] = (),
    call_matcher: Optional[Callable[[ast.AST], bool]] = None,
) -> Callable[..., bool]:
    """Return one recursive source matcher with bound call-chain policy tables."""
    return partial(
        _matches_recursive_source_node,
        direct_name_calls=frozenset(name_calls),
        direct_attribute_names=frozenset(direct_attribute_calls),
        recursive_attribute_names=frozenset(recursive_attribute_calls),
        direct_attribute_chains=frozenset(attribute_chains),
        recursive_binop_add=recursive_binop_add,
        string_literal_suffixes=tuple(descendant_string_literal_suffixes),
        call_matcher=call_matcher,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _matches_recursive_source_node(
    node: ast.AST,
    *,
    tainted_names: Collection[str],
    direct_name_calls: Collection[str],
    direct_attribute_names: Collection[str],
    recursive_attribute_names: Collection[str],
    direct_attribute_chains: Collection[str],
    recursive_binop_add: bool,
    string_literal_suffixes: Collection[str],
    call_matcher: Optional[Callable[[ast.AST], bool]],
) -> bool:
    tainted_match = _match_tainted_name_or_subscript(
        node,
        tainted_names=tainted_names,
        matcher=partial(
            _matches_recursive_source_node,
            direct_name_calls=direct_name_calls,
            direct_attribute_names=direct_attribute_names,
            recursive_attribute_names=recursive_attribute_names,
            direct_attribute_chains=direct_attribute_chains,
            recursive_binop_add=recursive_binop_add,
            string_literal_suffixes=string_literal_suffixes,
            call_matcher=call_matcher,
        ),
    )
    if tainted_match is not None:
        return tainted_match
    additive_match = _match_recursive_binop_add(
        node,
        tainted_names=tainted_names,
        recursive_binop_add=recursive_binop_add,
        matcher=partial(
            _matches_recursive_source_node,
            direct_name_calls=direct_name_calls,
            direct_attribute_names=direct_attribute_names,
            recursive_attribute_names=recursive_attribute_names,
            direct_attribute_chains=direct_attribute_chains,
            recursive_binop_add=recursive_binop_add,
            string_literal_suffixes=string_literal_suffixes,
            call_matcher=call_matcher,
        ),
    )
    if additive_match is not None:
        return additive_match
    if _matches_string_suffix_or_attribute_chain(
        node,
        string_literal_suffixes=string_literal_suffixes,
        direct_attribute_chains=direct_attribute_chains,
    ):
        return True
    return _matches_recursive_source_call(
        node,
        tainted_names=tainted_names,
        direct_name_calls=direct_name_calls,
        direct_attribute_names=direct_attribute_names,
        recursive_attribute_names=recursive_attribute_names,
        direct_attribute_chains=direct_attribute_chains,
        recursive_binop_add=recursive_binop_add,
        string_literal_suffixes=string_literal_suffixes,
        call_matcher=call_matcher,
    )


def _match_tainted_name_or_subscript(
    node: ast.AST,
    *,
    tainted_names: Collection[str],
    matcher: Callable[..., bool],
) -> Optional[bool]:
    if isinstance(node, ast.Name):
        return str(node.id or '').strip() in tainted_names
    if isinstance(node, ast.Subscript):
        return matcher(node.value, tainted_names=tainted_names)
    return None


def _match_recursive_binop_add(
    node: ast.AST,
    *,
    tainted_names: Collection[str],
    recursive_binop_add: bool,
    matcher: Callable[..., bool],
) -> Optional[bool]:
    if (
        not recursive_binop_add
        or not isinstance(node, ast.BinOp)
        or not isinstance(node.op, ast.Add)
    ):
        return None
    return matcher(node.left, tainted_names=tainted_names) or matcher(
        node.right,
        tainted_names=tainted_names,
    )


def _matches_string_suffix_or_attribute_chain(
    node: ast.AST,
    *,
    string_literal_suffixes: Collection[str],
    direct_attribute_chains: Collection[str],
) -> bool:
    if string_literal_suffixes and _contains_descendant_string_literal_suffix(
        node,
        suffixes=string_literal_suffixes,
    ):
        return True
    return isinstance(node, ast.Attribute) and attribute_chain(node) in direct_attribute_chains


def _matches_recursive_source_call(
    node: ast.AST,
    *,
    tainted_names: Collection[str],
    direct_name_calls: Collection[str],
    direct_attribute_names: Collection[str],
    recursive_attribute_names: Collection[str],
    direct_attribute_chains: Collection[str],
    recursive_binop_add: bool,
    string_literal_suffixes: Collection[str],
    call_matcher: Optional[Callable[[ast.AST], bool]],
) -> bool:
    if call_matcher is not None and call_matcher(node):
        return True
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in direct_name_calls
    if not isinstance(func, ast.Attribute):
        return False
    attr_name = str(func.attr or '').strip()
    if attr_name in direct_attribute_names:
        return True
    if attr_name not in recursive_attribute_names:
        return False
    return _matches_recursive_source_node(
        func.value,
        tainted_names=tainted_names,
        direct_name_calls=direct_name_calls,
        direct_attribute_names=direct_attribute_names,
        recursive_attribute_names=recursive_attribute_names,
        direct_attribute_chains=direct_attribute_chains,
        recursive_binop_add=recursive_binop_add,
        string_literal_suffixes=string_literal_suffixes,
        call_matcher=call_matcher,
    )


def _contains_descendant_string_literal_suffix(
    node: ast.AST,
    *,
    suffixes: Collection[str],
) -> bool:
    for child in ast.walk(node):
        literal = string_literal_value(child)
        if literal is None:
            continue
        value = literal.strip()
        if any(value.endswith(suffix) for suffix in suffixes):
            return True
    return False

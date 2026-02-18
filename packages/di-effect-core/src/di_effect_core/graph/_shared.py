"""Shared graph helpers.

Responsibility: Provide internal helpers for graph formatting so call sites stay consistent.
Usage: Internal-only; not part of public API.
Boundary: No IO side effects.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Iterable
from typing import List
from typing import Tuple

from graphlib import CycleError

from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.metadata import key_metadata

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_CYCLE_ARGS_MIN = 2
_CYCLE_ARGS_INDEX = 1

# ============================================================================
# Private Helpers
# ============================================================================


def _node_id(node: DepKey) -> str:
    return key_id(node)


def _node_name(node: DepKey) -> str:
    display = key_metadata(node).get('display')
    if isinstance(display, str) and display:
        return display
    return key_display(node)


def _mermaid_id(node: DepKey) -> str:
    return re.sub(r'[^0-9A-Za-z_]', '_', key_id(node))


def _normalize_scope_name(scope_name: str) -> str:
    if scope_name in ('scoped', 'request'):
        return 'request'
    return scope_name


def _cycle_from_exception(exc: CycleError) -> List[DepKey]:
    if len(exc.args) >= _CYCLE_ARGS_MIN and isinstance(exc.args[_CYCLE_ARGS_INDEX], list):
        return exc.args[_CYCLE_ARGS_INDEX]
    return []


def _normalize_cycles(cycles: Iterable[Iterable[DepKey]]) -> List[List[DepKey]]:
    normalized = []
    for cycle in cycles:
        items = list(cycle)
        if not items:
            continue
        normalized.append(_rotate_cycle(items))
    normalized.sort(key=_cycle_sort_key)
    return normalized


def _rotate_cycle(nodes: List[DepKey]) -> List[DepKey]:
    ids = [key_id(node) for node in nodes]
    min_id = min(ids)
    start = ids.index(min_id)
    return nodes[start:] + nodes[:start]


def _cycle_sort_key(nodes: List[DepKey]) -> Tuple[str, ...]:
    return tuple(key_id(node) for node in nodes)

"""Shared graph helpers.

Responsibility: Provide internal helpers for graph formatting so call sites stay consistent.
Usage: Internal-only; not part of public API.
Boundary: No IO side effects.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import re
from typing import Any
from typing import Iterable
from typing import List
from typing import Tuple
from typing import cast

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
_GRAPHLIB = cast(Any, importlib.import_module('graphlib'))
CycleError = _GRAPHLIB.CycleError

# ============================================================================
# Private Helpers
# ============================================================================


def _node_id(node: DepKey) -> str:
    """Return node ID.

    Args:
        node (DepKey): Input node.

    Returns:
        str: Computed result.
    """
    return key_id(node)


def _node_name(node: DepKey) -> str:
    """Return node name.

    Args:
        node (DepKey): Input node.

    Returns:
        str: Computed result.
    """
    display = key_metadata(node).get('display')
    if isinstance(display, str) and display:
        return display
    return key_display(node)


def _mermaid_id(node: DepKey) -> str:
    """Return mermaid ID.

    Args:
        node (DepKey): Input node.

    Returns:
        str: Computed result.
    """
    return re.sub(r'[^0-9A-Za-z_]', '_', key_id(node))


def _normalize_scope_name(scope_name: str) -> str:
    """Normalize scope name.

    Args:
        scope_name (str): Input scope name.

    Returns:
        str: Computed result.
    """
    if scope_name in ('scoped', 'request'):
        return 'request'
    return scope_name


def _cycle_from_exception(exc: Any) -> List[DepKey]:
    """Return cycle from exception.

    Args:
        exc (Any): Input exc.

    Returns:
        List[DepKey]: Computed result.
    """
    if len(exc.args) >= _CYCLE_ARGS_MIN and isinstance(exc.args[_CYCLE_ARGS_INDEX], list):
        return cast(List[DepKey], exc.args[_CYCLE_ARGS_INDEX])
    return []


def _normalize_cycles(cycles: Iterable[Iterable[DepKey]]) -> List[List[DepKey]]:
    """Normalize cycles.

    Args:
        cycles (Iterable[Iterable[DepKey]]): Input cycles.

    Returns:
        List[List[DepKey]]: Computed result.
    """
    normalized = []
    for cycle in cycles:
        items = list(cycle)
        if not items:
            continue
        normalized.append(_rotate_cycle(items))
    normalized.sort(key=_cycle_sort_key)
    return normalized


def _rotate_cycle(nodes: List[DepKey]) -> List[DepKey]:
    """Return rotate cycle.

    Args:
        nodes (List[DepKey]): Input nodes.

    Returns:
        List[DepKey]: Computed result.
    """
    ids = [key_id(node) for node in nodes]
    min_id = min(ids)
    start = ids.index(min_id)
    return nodes[start:] + nodes[:start]


def _cycle_sort_key(nodes: List[DepKey]) -> Tuple[str, ...]:
    """Build cycle sort key.

    Args:
        nodes (List[DepKey]): Input nodes.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    return tuple(key_id(node) for node in nodes)

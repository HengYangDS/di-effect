"""Unary query transform node models.

Responsibility: Define relational nodes that transform one input node via projection or filtering.
Usage: Import from query planners and adapters that need unary relational transform contracts.
Boundary: Unary data models only; source nodes, joins, aggregates, and plan containers live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import List
from typing import Union

import di_effect_compat.runtime.attrs as attrs

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.ir.query_relations import AggregateNodeIR
    from di_effect_core.ir.query_relations import JoinNodeIR
    from di_effect_core.ir.query_sources import ReadNodeIR

# ============================================================================
# Types and Constants
# ============================================================================

_RelationalNodeIR = Union[
    'ReadNodeIR',
    'ProjectNodeIR',
    'FilterNodeIR',
    'JoinNodeIR',
    'AggregateNodeIR',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen(slots=True)
class ProjectNodeIR:
    """Logical Project operation (Select/Map)."""

    input_node: '_RelationalNodeIR'
    expressions: List[str]


@attrs.frozen(slots=True)
class FilterNodeIR:
    """Logical Filter operation (Where)."""

    input_node: '_RelationalNodeIR'
    condition: str

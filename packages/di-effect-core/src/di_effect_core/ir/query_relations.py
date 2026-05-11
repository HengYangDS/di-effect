"""Composite relational query node models.

Responsibility: Define relational nodes that combine or aggregate existing query inputs.
Usage: Import from query planners and adapters that need join and aggregate contracts.
Boundary: Composite data models only; source nodes, unary transforms, and plan containers live elsewhere.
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
    from di_effect_core.ir.query_sources import ReadNodeIR
    from di_effect_core.ir.query_transforms import FilterNodeIR
    from di_effect_core.ir.query_transforms import ProjectNodeIR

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
class JoinNodeIR:
    """Logical Join operation."""

    left: '_RelationalNodeIR'
    right: '_RelationalNodeIR'
    join_type: str
    on_condition: str


@attrs.frozen(slots=True)
class AggregateNodeIR:
    """Logical Aggregate operation (Group By)."""

    input_node: '_RelationalNodeIR'
    grouping_keys: List[str]
    measures: List[str]

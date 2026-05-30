"""Composite relational query node models.

Responsibility: Define relational nodes that combine or aggregate existing query inputs.
Usage: Import from query planners and adapters that need join and aggregate contracts.
Boundary: Composite data models only; source nodes, unary transforms, and plan containers live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING

import attrs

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

type _RelationalNodeIR = ReadNodeIR | ProjectNodeIR | FilterNodeIR | JoinNodeIR | AggregateNodeIR

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen(slots=True)
class JoinNodeIR:
    """Logical Join operation."""

    left: _RelationalNodeIR
    right: _RelationalNodeIR
    join_type: str
    on_condition: str


@attrs.frozen(slots=True)
class AggregateNodeIR:
    """Logical Aggregate operation (Group By)."""

    input_node: _RelationalNodeIR
    grouping_keys: list[str]
    measures: list[str]

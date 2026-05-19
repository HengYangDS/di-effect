"""Logical Query Intermediate Representation based on Substrait semantics.

Responsibility: Define the public query-plan surface and compose engine-agnostic relational node models.
Usage: Embed within PipelineStepIR payloads and adapter contracts that exchange logical relational plans.
Boundary: Public IR contract only; individual node families live in sibling query node modules.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_foundation.runtime.attrs as attrs
from di_effect_core.ir.query_relations import AggregateNodeIR
from di_effect_core.ir.query_relations import JoinNodeIR
from di_effect_core.ir.query_sources import ReadNodeIR
from di_effect_core.ir.query_transforms import FilterNodeIR
from di_effect_core.ir.query_transforms import ProjectNodeIR

# ============================================================================
# Types and Constants
# ============================================================================

type RelationalNodeIR = ReadNodeIR | ProjectNodeIR | FilterNodeIR | JoinNodeIR | AggregateNodeIR

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen(slots=True)
class QueryPlanIR:
    """Container for a logical relational plan."""

    root: 'RelationalNodeIR'
    metadata: dict[str, object] = attrs.field(factory=dict)

"""Logical Query Intermediate Representation based on Substrait semantics.

Responsibility: define engine-agnostic relational plan nodes.
Usage: embed within PipelineStepIR payload for SQL/relational steps.
Boundary: logical subset of Substrait plan nodes.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Union

import di_effect_compat.attrs as attrs  # noqa: PLR0402

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AggregateNodeIR',
    'FilterNodeIR',
    'JoinNodeIR',
    'ProjectNodeIR',
    'QueryPlanIR',
    'ReadNodeIR',
]

# ============================================================================
# Nodes
# ============================================================================


@attrs.frozen(slots=True)
class ReadNodeIR:
    """Logical Read operation (Scan).

    Attributes:
        table_name (str): Name of the table or resource to read.
        columns (List[str]): Optional list of columns to project.
        base_schema (Optional[str]): Optional schema name.
    """

    table_name: str
    columns: List[str] = attrs.field(factory=list)
    base_schema: Optional[str] = None


@attrs.frozen(slots=True)
class ProjectNodeIR:
    """Logical Project operation (Select/Map).

    Attributes:
        input_node (RelationalNodeIR): The input relational node.
        expressions (List[str]): List of expressions to project.
    """

    input_node: 'RelationalNodeIR'
    expressions: List[str]  # Simplified for foundation stage


@attrs.frozen(slots=True)
class FilterNodeIR:
    """Logical Filter operation (Where).

    Attributes:
        input_node (RelationalNodeIR): The input relational node.
        condition (str): The filter condition expression.
    """

    input_node: 'RelationalNodeIR'
    condition: str  # Simplified for foundation stage


@attrs.frozen(slots=True)
class JoinNodeIR:
    """Logical Join operation.

    Attributes:
        left (RelationalNodeIR): The left input node.
        right (RelationalNodeIR): The right input node.
        join_type (str): Join type (e.g., 'inner', 'left').
        on_condition (str): The join condition expression.
    """

    left: 'RelationalNodeIR'
    right: 'RelationalNodeIR'
    join_type: str  # 'inner', 'left', etc.
    on_condition: str


@attrs.frozen(slots=True)
class AggregateNodeIR:
    """Logical Aggregate operation (Group By).

    Attributes:
        input_node (RelationalNodeIR): The input relational node.
        grouping_keys (List[str]): List of columns to group by.
        measures (List[str]): List of aggregate expressions.
    """

    input_node: 'RelationalNodeIR'
    grouping_keys: List[str]
    measures: List[str]


RelationalNodeIR = Union[ReadNodeIR, ProjectNodeIR, FilterNodeIR, JoinNodeIR, AggregateNodeIR]


@attrs.frozen(slots=True)
class QueryPlanIR:
    """Container for a logical relational plan.

    Attributes:
        root (RelationalNodeIR): The root node of the query tree.
        metadata (Dict[str, object]): Supplemental plan metadata.
    """

    root: RelationalNodeIR
    metadata: Dict[str, object] = attrs.field(factory=dict)

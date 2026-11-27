"""Tests for di_effect_core.ir.query."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.ir.query import QueryPlanIR
from di_effect_core.ir.query import ReadNodeIR

# ============================================================================
# Tests
# ============================================================================


def test_query_plan_ir_accepts_read_node_root() -> None:
    root = ReadNodeIR(table_name="positions")

    plan = QueryPlanIR(root=root)

    assert plan.root == root
    assert plan.metadata == {}

"""IR-first DuckDB execution adapter.

Responsibility: Translate and execute Core IR on DuckDB-compatible connections.
Usage: Instantiate directly or inject a connection for tests and alternate runtimes.
Boundary: Only translates trusted internal IR nodes; it is not a general SQL sanitizer.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional

from di_effect_adapters.database.backends.duckdb import create_duckdb_connection
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.ir.base import PipelineIR
from di_effect_core.ir.base import PipelineStepIR
from di_effect_core.ir.query import FilterNodeIR
from di_effect_core.ir.query import ProjectNodeIR
from di_effect_core.ir.query import QueryPlanIR
from di_effect_core.ir.query import ReadNodeIR

# ============================================================================
# Public API
# ============================================================================


class DuckDBEngineAdapter:
    """Execution adapter backed by one DuckDB-style connection."""

    def __init__(self, connection: Optional[DynamicValue] = None) -> None:
        """Initialize the adapter."""
        self._conn: DynamicValue = connection or create_duckdb_connection()

    def execute_pipeline(
        self, pipeline_ir: PipelineIR, context: Optional[object] = None
    ) -> Dict[str, object]:
        """Execute one pipeline IR graph."""
        results: Dict[str, object] = {}
        for step in pipeline_ir.steps:
            results[step.id] = self._execute_step(step, context)
        return results

    def execute_query(self, query_plan: QueryPlanIR, _context: Optional[object] = None) -> object:
        """Execute one logical query plan."""
        sql = self.translate_query_to_sql(query_plan)
        return self._conn.execute(sql).fetchall()

    def translate_query_to_sql(self, query_plan: QueryPlanIR) -> str:
        """Translate one logical query plan to DuckDB SQL."""
        return self._translate_node(query_plan.root)

    def _execute_step(self, step: PipelineStepIR, context: Optional[object]) -> object:
        """Execute one pipeline step."""
        if step.kind == 'sql':
            query_plan = step.payload.get('query_plan')
            if isinstance(query_plan, QueryPlanIR):
                return self.execute_query(query_plan, context)

        sql = step.payload.get('sql.text')
        if sql:
            return self._conn.execute(sql).fetchall()
        return None

    def _translate_node(self, node: object) -> str:
        """Translate one IR node recursively."""
        if isinstance(node, ReadNodeIR):
            columns = ', '.join(node.columns) if node.columns else '*'
            # Internal IR nodes are already typed and owned by the repo runtime.
            return f"SELECT {columns} FROM '{node.table_name}'"  # noqa: S608

        if isinstance(node, ProjectNodeIR):
            input_sql = self._translate_node(node.input_node)
            expressions = ', '.join(node.expressions)
            return f'SELECT {expressions} FROM ({input_sql}) AS _project'  # noqa: S608

        if isinstance(node, FilterNodeIR):
            input_sql = self._translate_node(node.input_node)
            return f'SELECT * FROM ({input_sql}) AS _filter WHERE {node.condition}'  # noqa: S608

        message = f'Unsupported IR node type: {type(node)}'
        raise NotImplementedError(message)

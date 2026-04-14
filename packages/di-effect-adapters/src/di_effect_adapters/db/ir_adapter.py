"""IR-first DuckDB execution adapter.

Responsibility: translate and execute Core IR on DuckDB.
Usage: instantiate and pass to IRRunner.
Boundary: DuckDB engine-specific implementation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Optional
from typing import cast

from di_effect_core.ir.base import PipelineIR
from di_effect_core.ir.base import PipelineStepIR
from di_effect_core.ir.query import FilterNodeIR
from di_effect_core.ir.query import ProjectNodeIR
from di_effect_core.ir.query import QueryPlanIR
from di_effect_core.ir.query import ReadNodeIR
from di_effect_adapters.db.duckdb import create_duckdb_connection

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DuckDBEngineAdapter',
]

# ============================================================================
# Public API
# ============================================================================


class DuckDBEngineAdapter:
    """Execution engine adapter for DuckDB."""

    def __init__(self, connection: Optional[Any] = None) -> None:
        """Initialize the DuckDB engine adapter.

        Args:
            connection (Optional[Any]): Optional DuckDB connection override.
        """
        self._conn = connection or create_duckdb_connection()

    def execute_pipeline(
        self, pipeline_ir: PipelineIR, context: Optional[Any] = None
    ) -> Dict[str, Any]:
        """Execute one data pipeline IR end-to-end on DuckDB.

        Args:
            pipeline_ir (PipelineIR): Pipeline Intermediate Representation.
            context (Optional[Any]): Runtime context.

        Returns:
            Dict[str, Any]: Mapping of step IDs to execution results.
        """
        results = {}
        for step in pipeline_ir.steps:
            results[step.id] = self._execute_step(step, context)
        return results

    def _execute_step(self, step: PipelineStepIR, context: Optional[Any]) -> Any:
        """Execute one IR step.

        Args:
            step (PipelineStepIR): The pipeline step IR.
            context (Optional[Any]): Runtime context.

        Returns:
            Any: Step execution result.
        """
        if step.kind == 'sql':
            # Check for Substrait logical plan in payload
            substrait_plan = step.payload.get('substrait.logical.plan')
            if isinstance(substrait_plan, dict):
                return self.execute_substrait(cast(Dict[str, Any], substrait_plan), context)

            query_plan = step.payload.get('query_plan')
            if isinstance(query_plan, QueryPlanIR):
                return self.execute_query(query_plan, context)

        # Default fallback for simple SQL text in payload
        sql = step.payload.get('sql.text')
        if sql:
            return self._conn.execute(sql).fetchall()

        return None

    def execute_substrait(self, plan: Dict[str, Any], context: Optional[Any] = None) -> Any:  # noqa: ARG002
        """Execute a Substrait logical plan subset on DuckDB.

        Args:
            plan (Dict[str, Any]): Substrait logical plan (JSON-like).
            context (Optional[Any]): Runtime context.

        Returns:
            Any: Execution result.
        """
        sql = self.translate_substrait_to_sql(plan)
        return self._conn.execute(sql).fetchall()

    def translate_substrait_to_sql(self, plan: Dict[str, Any]) -> str:
        """Translate a Substrait logical plan subset into SQL.

        Args:
            plan (Dict[str, Any]): Substrait logical plan.

        Returns:
            str: SQL statement.
        """
        # Very minimal Substrait-like translator for demonstration
        # Real Substrait would use protobuf or a robust library
        rel = plan.get('relations', [{}])[0].get('rel', {})
        return self._translate_substrait_rel(rel)

    def _translate_substrait_rel(self, rel: Dict[str, Any]) -> str:
        """Recursive Substrait relation translator.

        Args:
            rel (Dict[str, Any]): Substrait relation.

        Returns:
            str: Translated SQL.

        Raises:
            NotImplementedError: When the relation type is unsupported.
        """
        if 'read' in rel:
            read = rel['read']
            named_table = read.get('namedTable', {})
            names = named_table.get('names', ['unknown'])
            table = names[0]
            base_schema = read.get('baseSchema', {})
            names = base_schema.get('names', [])
            cols = ', '.join(names) if names else '*'
            return f"SELECT {cols} FROM '{table}'"  # noqa: S608

        if 'project' in rel:
            project = rel['project']
            input_sql = self._translate_substrait_rel(project['input'])
            exprs = [str(e) for e in project.get('expressions', [])]
            cols = ', '.join(exprs) if exprs else '*'
            return f'SELECT {cols} FROM ({input_sql}) AS _project'  # noqa: S608

        if 'filter' in rel:
            filt = rel['filter']
            input_sql = self._translate_substrait_rel(filt['input'])
            condition = filt.get('condition', '1=1')
            return f'SELECT * FROM ({input_sql}) AS _filter WHERE {condition}'  # noqa: S608

        raise NotImplementedError(f'Unsupported Substrait relation: {rel.keys()}')

    def execute_query(self, query_plan: QueryPlanIR, context: Optional[Any] = None) -> Any:  # noqa: ARG002
        """Execute one relational query plan on DuckDB.

        Args:
            query_plan (QueryPlanIR): Logical Query IR.
            context (Optional[Any]): Runtime context.

        Returns:
            Any: DuckDB query result.
        """
        sql = self.translate_query_to_sql(query_plan)
        return self._conn.execute(sql).fetchall()

    def translate_query_to_sql(self, query_plan: QueryPlanIR) -> str:
        """Translate logical Query IR into DuckDB SQL dialect.

        Args:
            query_plan (QueryPlanIR): Logical Query IR.

        Returns:
            str: DuckDB SQL statement.
        """
        return self._translate_node(query_plan.root)

    def _translate_node(self, node: Any) -> str:
        """Recursive node translator.

        Args:
            node (Any): Relational IR node.

        Returns:
            str: Translated SQL.

        Raises:
            NotImplementedError: When the node type is unsupported.
        """
        if isinstance(node, ReadNodeIR):
            cols = ', '.join(node.columns) if node.columns else '*'
            return f"SELECT {cols} FROM '{node.table_name}'"  # noqa: S608

        if isinstance(node, ProjectNodeIR):
            input_sql = self._translate_node(node.input_node)
            exprs = ', '.join(node.expressions)
            return f'SELECT {exprs} FROM ({input_sql}) AS _project'  # noqa: S608

        if isinstance(node, FilterNodeIR):
            input_sql = self._translate_node(node.input_node)
            return f'SELECT * FROM ({input_sql}) AS _filter WHERE {node.condition}'  # noqa: S608

        raise NotImplementedError(f'Unsupported IR node type: {type(node)}')

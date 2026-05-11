"""Bridge from di-effect-data PipelineSpec to core PipelineIR.

Responsibility: Translate high-level pipeline specs into the core IR substrate.
Usage: Call during pipeline emission or runtime transition.
Boundary: di-effect-data to di-effect-core mapping only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Tuple
from typing import cast

from di_effect_core.ir.base import PipelineIR
from di_effect_core.ir.base import PipelineStepIR
from di_effect_data.ir.query.loading import load_query_sql_text
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_SQL
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Public API
# ============================================================================


def translate_spec_to_ir(spec: PipelineSpec) -> PipelineIR:
    """Translate one PipelineSpec into a core PipelineIR container."""
    graph_projection = spec.graph_projection()
    dependencies_by_step = _dependencies_by_step(
        cast(Iterable[Tuple[str, str]], graph_projection['edges'])
    )
    steps: List[PipelineStepIR] = []
    for step in spec.ordered_steps():
        steps.append(
            _translate_step(
                step,
                dependencies=dependencies_by_step.get(step.name, ()),
            )
        )

    return PipelineIR(
        name=spec.name,
        version='1.0',
        steps=steps,
        metadata=dict(spec.metadata.items()),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _translate_step(
    step: StepSpec,
    *,
    dependencies: Iterable[str],
) -> PipelineStepIR:
    """Translate one StepSpec into a core PipelineStepIR."""
    payload = dict(step.metadata.items())

    # Basic logical query IR support for SQL steps
    if payload.get(RESOURCE_TYPE) == RESOURCE_TYPE_SQL:
        # Create a minimal logical plan foundation
        uri = str(payload.get(RESOURCE_URI) or '')
        # For this foundation stage, if it's a SQL resource, we might want to
        # represent it differently. But if we use ReadNodeIR, let's make sure
        # it's understood as a query if it's a file.
        # Actually, let's just pass the SQL text in the payload for now.
        sql_text = load_query_sql_text(uri)
        if sql_text:
            payload['sql.text'] = sql_text

    return PipelineStepIR(
        id=step.name,
        kind=str(payload.get(RESOURCE_TYPE) or 'generic'),
        payload=payload,
        dependencies=list(dependencies),
    )


def _dependencies_by_step(edges: Iterable[Tuple[str, str]]) -> Dict[str, List[str]]:
    """Return deterministic upstream step ids for each downstream step."""
    dependencies: Dict[str, List[str]] = {}
    for upstream, downstream in edges:
        dependencies.setdefault(downstream, []).append(upstream)
    return dependencies

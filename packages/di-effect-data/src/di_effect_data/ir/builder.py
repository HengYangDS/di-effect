"""Bridge from di-effect-data PipelineSpec to core PipelineIR.

Responsibility: translate high-level pipeline specs into core IR substrate.
Usage: call during pipeline emission or runtime transition.
Boundary: di-effect-data to di-effect-core mapping only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import cast

from di_effect_core.ir.base import PipelineIR
from di_effect_core.ir.base import PipelineStepIR
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'translate_spec_to_ir',
]

# ============================================================================
# Public API
# ============================================================================


def translate_spec_to_ir(spec: PipelineSpec) -> PipelineIR:
    """Translate one PipelineSpec into a core PipelineIR container.

    Args:
        spec (PipelineSpec): High-level pipeline specification.

    Returns:
        PipelineIR: The core IR container.
    """
    steps = []
    for step in spec.steps:
        steps.append(_translate_step(step))

    return PipelineIR(
        name=spec.name,
        version='1.0',
        steps=steps,
        metadata=dict(spec.metadata.items()),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _translate_step(step: StepSpec) -> PipelineStepIR:
    """Translate one StepSpec into a core PipelineStepIR.

    Args:
        step (StepSpec): High-level step specification.

    Returns:
        PipelineStepIR: The core step IR.
    """
    metadata = step.metadata or {}
    if hasattr(metadata, 'items'):
        payload = dict(cast(Any, metadata).items())
    else:
        payload = dict(cast(Any, metadata))

    # Basic logical query IR support for SQL steps
    if payload.get(RESOURCE_TYPE) == 'sql':
        # Create a minimal logical plan foundation
        uri = str(payload.get(RESOURCE_URI) or '')
        # For this foundation stage, if it's a SQL resource, we might want to
        # represent it differently. But if we use ReadNodeIR, let's make sure
        # it's understood as a query if it's a file.
        # Actually, let's just pass the SQL text in the payload for now.
        from di_effect_data.ir.query import _load_sql_text

        sql_text = _load_sql_text(uri)
        if sql_text:
            payload['sql.text'] = sql_text

    return PipelineStepIR(
        id=step.name,
        kind=str(payload.get(RESOURCE_TYPE) or 'generic'),
        payload=payload,
        dependencies=list(step.inputs),  # di-effect-data uses inputs for dependency resolution
    )

"""Pipeline IR helpers.

Responsibility: Build canonical pipeline IR payloads and hashes.
Usage: Use when emitting IR artifacts for audit and replay.
Boundary: No execution or orchestration side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import cast

from di_effect_data.ir.canonical import canonicalize_value
from di_effect_data.ir.constants import PIPELINE_IR_SCHEMA_VERSION
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_pipeline_ir',
]

# ============================================================================
# Public API
# ============================================================================


def build_pipeline_ir(spec: PipelineSpec) -> Mapping[str, object]:
    """Build a canonical pipeline IR payload.

    Args:
        spec (PipelineSpec): Pipeline specification.

    Returns:
        Mapping[str, object]: Canonical mapping for serialization and hashing.
    """
    payload: Dict[str, object] = {
        'schema_version': PIPELINE_IR_SCHEMA_VERSION,
        'name': spec.name,
        'mode': spec.mode,
        'schedule': spec.schedule,
        'owner': spec.owner,
        'tags': list(spec.tags),
        'metadata': canonicalize_value(spec.metadata),
        'edges': list(spec.deterministic_edges()),
        'order': list(spec.ordered_step_names()),
        'steps': [_step_payload(step) for step in spec.steps],
    }
    if spec.run_context is not None:
        payload['run_context'] = canonicalize_value(spec.run_context.to_payload())
    return cast(Mapping[str, object], canonicalize_value(payload))


# ============================================================================
# Private Helpers
# ============================================================================


def _step_payload(step: StepSpec) -> Mapping[str, object]:
    payload: Dict[str, object] = {
        'name': step.name,
        'inputs': list(step.inputs),
        'outputs': list(step.outputs),
        'retries': step.retries,
        'timeout_s': step.timeout_s,
        'tags': list(step.tags),
        'metadata': canonicalize_value(step.metadata),
    }
    if step.run_context is not None:
        payload['run_context'] = canonicalize_value(step.run_context.to_payload())
    return payload

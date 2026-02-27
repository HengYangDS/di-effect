"""Pipeline IR helpers.

Responsibility: Build canonical pipeline IR payloads and hashes.
Usage: Use when emitting IR artifacts for audit and replay.
Boundary: No execution or orchestration side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_core.serde.core import safe_encode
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
        'metadata': _canonicalize_value(spec.metadata),
        'edges': list(spec.deterministic_edges()),
        'order': list(spec.ordered_step_names()),
        'steps': [_step_payload(step) for step in spec.steps],
    }
    if spec.run_context is not None:
        payload['run_context'] = _canonicalize_value(spec.run_context.to_payload())
    return _canonicalize_value(payload)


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
        'metadata': _canonicalize_value(step.metadata),
    }
    if step.run_context is not None:
        payload['run_context'] = _canonicalize_value(step.run_context.to_payload())
    return payload


def _canonicalize_value(value: Any) -> Any:
    to_dict = getattr(value, 'to_dict', None)
    if callable(to_dict):
        try:
            return _canonicalize_value(to_dict())
        except Exception:
            pass
    encoded = safe_encode(value)
    if isinstance(encoded, Mapping):
        return _canonicalize_mapping(encoded)
    if isinstance(encoded, (list, tuple)):
        return [_canonicalize_value(item) for item in encoded]
    if isinstance(encoded, set):
        return _canonicalize_sequence(sorted(encoded, key=_sort_key))
    return encoded


def _canonicalize_mapping(value: Mapping[object, object]) -> Dict[str, object]:
    payload: Dict[str, object] = {}
    for key in sorted(value.keys(), key=_sort_key):
        payload[str(key)] = _canonicalize_value(value[key])
    return payload


def _canonicalize_sequence(value: Sequence[object]) -> Sequence[object]:
    return [_canonicalize_value(item) for item in value]


def _sort_key(value: object) -> Tuple[str, str]:
    return (str(type(value).__name__), str(value))

"""Test factories for di-effect."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import TYPE_CHECKING
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

if TYPE_CHECKING:
    from di_effect_data.pipeline.spec.core import PipelineSpec
    from di_effect_data.pipeline.spec.core import StepSpec
    from di_effect_data.runtime import AdapterContext
    from di_effect_data.runtime import RunContext

# ============================================================================
# Helpers
# ============================================================================

__all__ = [
    'adapter_context_factory',
    'pipeline_spec_factory',
    'run_context_factory',
    'step_spec_factory',
]


def _noop(*_args: object, **_kwargs: object) -> None:
    return None


def run_context_factory(**overrides: object) -> 'RunContext':
    from di_effect_data.runtime import RunContext

    defaults = {
        'run_id': 'run_20260205_001',
        'mode': 'backfill',
        'as_of': datetime(2024, 12, 31, tzinfo=timezone.utc),
        'market': 'CN-A',
        'asset_class': 'equity',
        'frequency': '1d',
        'universe_id': 'CSI300',
        'calendar_id': 'SSE',
        'symbology_id': 'INTERNAL_V1',
        'dataset_version': None,
        'session_id': None,
    }
    defaults.update(overrides)
    return RunContext(**defaults)


def adapter_context_factory(**overrides: object) -> 'AdapterContext':
    from di_effect_data.runtime import AdapterContext

    defaults = {
        'run_id': 'run_20260205_001',
        'task_id': 'task_001',
        'schedule_time': '2026-02-05T00:00:00Z',
        'attempt': 1,
        'upstream_tasks': (),
    }
    defaults.update(overrides)
    return AdapterContext(**defaults)


def step_spec_factory(
    *,
    name: str = 'step',
    fn: Optional[Callable[..., object]] = None,
    inputs: Optional[Sequence[str]] = None,
    outputs: Optional[Sequence[str]] = None,
    retries: int = 0,
    timeout_s: Optional[int] = None,
    tags: Optional[Sequence[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
    run_context: Optional['RunContext'] = None,
) -> 'StepSpec':
    from di_effect_data.pipeline.spec.core import StepSpec

    return StepSpec(
        name=name,
        fn=fn or _noop,
        inputs=tuple(inputs or ()),
        outputs=tuple(outputs or ()),
        retries=retries,
        timeout_s=timeout_s,
        tags=tuple(tags or ()),
        metadata=metadata,
        run_context=run_context,
    )


def pipeline_spec_factory(
    *,
    name: str = 'pipeline',
    steps: Optional[Sequence['StepSpec']] = None,
    edges: Optional[Sequence[Tuple[str, str]]] = None,
    metadata: Optional[Mapping[str, object]] = None,
    run_context: Optional['RunContext'] = None,
    schedule: Optional[str] = None,
    mode: str = 'batch',
    owner: Optional[str] = None,
    tags: Optional[Sequence[str]] = None,
) -> 'PipelineSpec':
    from di_effect_data.pipeline.spec.core import PipelineSpec

    if steps is None:
        steps = (step_spec_factory(),)
    return PipelineSpec(
        name=name,
        steps=tuple(steps),
        edges=tuple(edges or ()),
        metadata=metadata,
        run_context=run_context,
        schedule=schedule,
        mode=mode,
        owner=owner,
        tags=tuple(tags or ()),
    )

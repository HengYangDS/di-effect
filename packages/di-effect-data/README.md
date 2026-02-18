# di-effect-data

Pipeline DSL and metadata validation for di-effect.

Optional extras:
- `croniter`: schedule parsing helpers
- `memmap`: NumPy memmap IO helpers

Includes:
- `StepSpec` / `PipelineSpec` with deterministic ordering
- `step` decorator and fluent `pipeline` builder
- `validate_spec`, `run_pipeline_locally`, and `export_mermaid`
- `AdapterContext` and `unwrap_result` runtime helpers for adapter execution
- Policy registry (SSOT) in `di_effect_data/policy/registry.toml` with optional profiles
- `ALLOW_ALL_METADATA_REGISTRY` escape hatch for custom metadata
- Optional `croniter` extra enables cron schedule granularity inference (baseline 2020-01-01 UTC)
- Registry parsing is fail-fast: wrong shapes raise TypeError; content issues raise ValueError
- Checkpoint stores: file + memory built-in; redis (protocol-compatible, e.g., Dragonfly)/postgres via injected clients or factories
- Streaming helpers: `di_effect_data.streaming.register_kafka_io` + `read_kafka_source` for micro-batch Kafka ingestion

## Orchestration contract example

```python
from typing import Mapping
from typing import Optional

from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_data.runtime import AdapterContext


@step(
    outputs=('orders',),
    metadata={
        'source.type': 'file',
        'source.path': '/data/orders.csv',
        'source.format': 'parquet',
    },
)
def extract() -> int:
    return 1


@step(
    inputs=('orders',),
    outputs=('report',),
    metadata={'quality.checks': ['row_count', 'schema']},
)
def transform(value: int) -> int:
    return value + 1


class DummyAdapter(object):
    def validate(self, spec: PipelineSpec, strict: bool = False, profile: str = 'base') -> list:
        return spec.validate(registry=DEFAULT_METADATA_REGISTRY, strict=strict, profile=profile)

    def export(
        self,
        spec: PipelineSpec,
        context: Optional[AdapterContext] = None,
    ) -> Mapping[str, object]:
        return {
            'name': spec.name,
            'order': spec.ordered_step_names(),
            'edges': spec.deterministic_edges(),
        }


spec = (
    pipeline('etl')
    .metadata({'audit.sink': 'openlineage', 'ownership.team': 'data-platform'})
    .steps(extract, transform)
    .build()
)
adapter = DummyAdapter()
adapter.validate(spec)
payload = adapter.export(spec, AdapterContext(run_id='demo'))
```

Full example: `examples/orchestration/orchestration_minimal.py`.

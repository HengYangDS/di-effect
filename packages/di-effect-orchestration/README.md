# di-effect-orchestration

Orchestration adapter contract for di-effect (ADR-035).
Consumes `di-effect-data` PipelineSpec and exports to orchestrators.

Optional extras:
- `airflow`: apache-airflow adapter dependencies (python >= 3.8)
- `dagster`: dagster adapter dependencies (python >= 3.9)
- `prefect`: prefect adapter dependencies (python >= 3.10)
- `dolphinscheduler`: DolphinScheduler adapter dependencies (python >= 3.9)
- `all`: all orchestration extras

## Example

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

---

## Minimal Airflow adapter

```
from di_effect_orchestration.airflow import AirflowAdapter

adapter = AirflowAdapter(export_format='dict')
export = adapter.export(spec, AdapterContext(run_id='demo'), strict=True, profile='base')
```

---

## Minimal Dagster adapter

```
from di_effect_orchestration.dagster import DagsterAdapter

adapter = DagsterAdapter(export_format='dict')
export = adapter.export(spec, AdapterContext(run_id='demo'), strict=True, profile='base')
```

---

## Minimal Prefect adapter

```
from di_effect_orchestration.prefect import PrefectAdapter

adapter = PrefectAdapter(export_format='dict')
export = adapter.export(spec, AdapterContext(run_id='demo'), strict=True, profile='base')
```

---

## Minimal DolphinScheduler adapter

```
from di_effect_orchestration.dolphinscheduler import DolphinSchedulerAdapter

adapter = DolphinSchedulerAdapter(
    export_format='payload',
    base_url='https://dolphin.example.com/api',
    project_code='demo',
)
export = adapter.export(spec, AdapterContext(run_id='demo'), strict=True, profile='base')
```

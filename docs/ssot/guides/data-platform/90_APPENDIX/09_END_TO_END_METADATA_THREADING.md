# End-to-End Metadata Threading

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Show how metadata is passed from DSL to adapters.

Key takeaways:

- Metadata is defined in DSL and preserved in export.
- Adapters map policies during build, not in core.

```python
from typing import Dict, List, Any

from di_effect_data.pipeline.steps import pipeline, step
from di_effect_core.injector.core import Injector


class AppConfig:
    pass


Rows = List[Dict[str, object]]


class AirflowAdapter:
    def __init__(self, injector: Injector) -> None:
        self.injector = injector

    def build(self, spec: Any) -> Any:
        return {"dag": spec}


injector = Injector()

pipeline_meta = {
    "audit.sink": "openlineage",
    "ownership.team": "data-platform",
}

step_meta = {
    "resource.cpu": 2,
    "resource.memory_mb": 4096,
}


@step(metadata=step_meta)
def extract(configuration: AppConfig) -> Rows:
    _ = configuration
    return [{"order_id": 1, "amount": 10.0}]


etl = (
    pipeline("orders_etl", metadata=pipeline_meta).steps(extract).schedule("0 2 * * *")
)
dag = AirflowAdapter(injector).build(etl)
```

Notes:

- `pipeline_meta` and `step_meta` follow Metadata Example - Full ETL.
- Adapters map policies during build or export.

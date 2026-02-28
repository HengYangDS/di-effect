# Appendix E: Metadata Example - Full ETL

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Provide a complete metadata example for enterprise ETL.

Note: Canonical PipelineSpec and AdapterContext templates live in Appendix L; this appendix is an
extended metadata example.

Key takeaways:

- One metadata set works across adapters.
- Fields cover governance, quality, and runtime policy.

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

- The same metadata works across adapters.
- Adapters map fields into native constructs or external services.
- DolphinDB fields can live in the same step metadata or a separate `ddb_step_meta`.

---

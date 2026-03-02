# Canonical Examples

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Provide a single-source set of DSL and adapter examples.

Reader guide: Use these as the canonical reference for contract examples; other snippets are
illustrative only.

## PipelineSpec + StepSpec - Minimal

```python
from typing import Dict, List

from di_effect_data.pipeline.steps import pipeline, step


class Config:
    def __init__(self, source: str = "orders.csv") -> None:
        self.source = source


Rows = List[Dict[str, object]]


@step(metadata={"resource.concurrency": 2})
def extract(configuration: Config) -> Rows:
    return [{"order_id": 1, "source": configuration.source}]


etl = (
    pipeline("orders_etl", metadata={"resource.concurrency": 8})
    .steps(extract)
    .schedule("0 2 * * *")
)
```

### AdapterContext - Minimal

```python
from di_effect_data.runtime import AdapterContext

ctx = AdapterContext(
    run_id="run-2026-01-27T00:00:00Z",
    task_id="extract",
    schedule_time="2026-01-27T00:00:00Z",
    attempt=1,
    upstream_tasks=("seed",),
)
```

### Export Artifact - Minimal Shape

```python
export = {
    "pipeline": "orders_etl",
    "steps": ["extract"],
    "edges": [],
    "metadata": {"resource.concurrency": 8},
}
```

Notes:

- Precedence and conflict examples live in Policy Conflict Resolution.
- Runtime context normalization rules live in the Adapter contract (ADR-035).

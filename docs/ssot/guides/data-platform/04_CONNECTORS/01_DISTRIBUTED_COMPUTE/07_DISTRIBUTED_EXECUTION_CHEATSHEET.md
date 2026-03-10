# Distributed Execution Cheatsheet

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

> **Goal**: Quick lookup for runtime defaults and boundaries.

Reader guide: Use this to align carrier, retries, and resource keys.

| Runtime | Carrier                   | Retry default | Resource keys | Notes                  |
| ------- | ------------------------- | ------------- | ------------- | ---------------------- |
| Dask    | futures + dataset ids     | low           | `resource.*`  | prefer compute-to-data |
| Ray     | object refs + dataset ids | low           | `resource.*`  | use actors for state   |
| Polars  | DataFrame + dataset ids   | none          | `resource.*`  | local or single node   |
| Arrow   | Arrow Table               | none          | `schema.*`    | interop boundary       |

Notes:

- Use dataset ids for lineage and quality.
- Keep retries low when connectors already retry.

Boundary examples (minimal):

```python
from typing import Callable, Optional, Tuple

from di_effect_compat.attrs import frozen, field
from pyrsistent import pmap
from pyrsistent.typing import PMap


@frozen(slots=True)
class StepSpec:
    name: str
    fn: Callable[..., object]
    inputs: Tuple[str, ...] = ()
    outputs: Tuple[str, ...] = ()
    retries: int = 0
    timeout_s: Optional[int] = None
    tags: Tuple[str, ...] = ()
    metadata: PMap[str, object] = field(factory=pmap, converter=pmap)


@frozen(slots=True)
class PipelineSpec:
    name: str
    steps: Tuple[StepSpec, ...]
    edges: Tuple[Tuple[str, str], ...]
    schedule: Optional[str] = None
    mode: str = "batch"
    metadata: PMap[str, object] = field(factory=pmap, converter=pmap)
```

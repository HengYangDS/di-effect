---
subject: di-effect:decision:dr-0017:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0017-hkt-simulation.md
---

# DR-0017 Appendix

This page holds the boundary diagram and the Protocol sketch of
[DR-0017](../../decisions/dr-0017-hkt-simulation.md). They illustrate the decision and add nothing to it. The
code owns the real types: `Result` in
[`result/base.py`](../../../packages/di-effect-core/src/di_effect_core/result/base.py) and `Effect`
in [`effect/core.py`](../../../packages/di-effect-core/src/di_effect_core/effect/core.py).

## Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Types["TypeVar registry"]:::core
 Effect["Effect[R, E, T]"]:::core
 Result["Result[E, T]"]:::core
 Types --- Effect
 Types --- Result
 end
 subgraph Extension["Extension"]
 direction TB
 P1["SupportsMap"]:::boundary
 P2["SupportsFlatMap"]:::boundary
 end
 subgraph User["User layer"]
 direction TB
 U1["Custom HKT sim"]:::user
 end
 Core --> Extension --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

## Protocol sketch

Illustrative only. Protocols are local reuse tools and do not simulate higher-kinded types.

```python
from typing import Callable, Protocol, TypeVar

A = TypeVar("A")
B = TypeVar("B")


class SupportsMap(Protocol[A]):
    def map(self, f: Callable[[A], B]) -> "SupportsMap[B]":
        raise NotImplementedError("SupportsMap.map must be implemented")
```

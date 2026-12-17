---
subject: di-effect:decision:dr-0028:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0028-error-channel-policy.md
---

# DR-0028 Appendix

This page holds the selection tree, the boundary diagram and a usage example of
[DR-0028](../../decisions/dr-0028-error-channel-policy.md). They illustrate the decision and add nothing to it.
The code owns the real channels:
[`exceptions/base.py`](../../../packages/di-effect-core/src/di_effect_core/exceptions/base.py) and
[`result/base.py`](../../../packages/di-effect-core/src/di_effect_core/result/base.py).

## Selection tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Failure]) --> Q1{Framework failure?}
 Q1 -->|Yes| A1[Raise Error]
 Q1 -->|No| Q2{Business failure?}
 Q2 -->|Yes| A2[Return Result.fail]
 Q2 -->|No| A3[Re-evaluate]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2,A3 step
 class Q1,Q2 decision
 class Start terminal
```

## Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["di-effect-core"]
 direction TB
 Exc["Framework errs"]:::core
 Res["Result failures"]:::core
 end
 subgraph User["User layer"]
 direction TB
 Biz["Business errors"]:::user
 end
 Exc --> User
 Res --> Biz
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

## Usage example

Illustrative only. The injector call raises for a framework error and returns a Result failure for a
business error.

```python
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.injector.variants.core import Injector
from di_effect_core.result.base import Result


class UserService:
    pass


injector = Injector()

# Framework error -> exception
try:
    injector.resolve(UserService)
except DependencyNotFoundError:
    raise


# Business error -> Result
def price_handler() -> Result[Exception, int]:
    return Result.failure(ValueError("invalid price"))
```

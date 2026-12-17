---
subject: di-effect:decision:dr-0004:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0004-di-run-return.md
---

# DR-0004 Appendix

This page holds the boundary diagram and the usage examples of
[DR-0004](../../decisions/dr-0004-di-run-return.md). They illustrate the decision and add nothing to it. The code
owns the real signatures: `Injector.run` in
[`injector/variants/core.py`](../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py)
and `AsyncInjector.run` in
[`injector/variants/asyncio.py`](../../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Injector["Injector.run"]:::core
 Result["Result[E, T]"]:::core
 Error["Framework Error"]:::core
 Injector --> Result
 Injector --> Error
 end
 subgraph User["User layer"]
 direction TB
 Computation["Computation"]:::user
 Business["Business Error"]:::user
 Computation --> Injector
 Result --> Business
 end
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

## Error boundary examples

Illustrative only.

```python
from typing import Any
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.result.base import Result


def run_handler(injector: Any, computation: Any) -> Any:
    try:
        return injector.run(computation)
    except DependencyNotFoundError:
        # Framework error: misconfigured DI graph
        raise
    except ConfigError:
        # Framework error: invalid framework config
        raise


def domain_handler() -> Result[Exception, int]:
    # Business error stays in Result
    return Result.failure(ValueError("invalid price"))
```

Notes:

- Framework errors are raised, never wrapped as Failure.
- Business failures are encoded in Result and compose with Effect.

## Async parity sketch

Illustrative only.

```python
from typing import Any


async def run_with_async_injector(injector: Any, computation: Any) -> Any:
    result = await injector.run(computation)
    # Result boundary identical to sync path
    return result
```

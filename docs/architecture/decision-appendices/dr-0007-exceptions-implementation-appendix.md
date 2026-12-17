---
subject: di-effect:decision:dr-0007:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0007-exceptions-implementation.md
---

# DR-0007 Appendix

This page holds the decision tree, the boundary diagram and one usage example of
[DR-0007](../../decisions/dr-0007-exceptions-implementation.md). They illustrate the decision and add nothing to
it. The code owns the real types: `Error` in
[`exceptions/base.py`](../../../packages/di-effect-core/src/di_effect_core/exceptions/base.py).

## Decision tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Error condition]) --> Q1{Domain error?}
 Q1 -->|Yes| A1["Use Result DR-0023"]
 Q1 -->|No| Q2{Framework failure?}
 Q2 -->|Yes| A2[Raise Error]
 Q2 -->|No| A3[Re-evaluate]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2,A3 step
 class Q1,Q2 decision
 class Result,Start terminal
```

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Error["Error base"]:::core
 Catalog["Error subclasses"]:::core
 Hooks["Resolver error event"]:::core
 Error --> Catalog
 Error --> Hooks
 end
 subgraph User["User layer"]
 direction TB
 Domain["Domain errors"]:::user
 Result["Result failures"]:::user
 end
 Catalog --> Result
 Domain --> Result
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

The classes emit no event themselves; the resolvers emit `di.resolve.error` through `HookManager`
when a resolution fails.

## Base error example

Illustrative only.

```python
from di_effect_core.exceptions.configuration.config import ConfigError


def validate_config(config: dict) -> None:
    if "dsn" not in config:
        raise ConfigError("Missing dsn", code="CFG001").with_context(section="database")
```

Notes:

- Framework errors are exceptions; business errors stay in Result.
- Error context remains immutable and safe for structured logging.

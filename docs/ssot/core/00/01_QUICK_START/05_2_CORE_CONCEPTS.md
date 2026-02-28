# 2. Core Concepts

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_QUICK_START.md](../01_QUICK_START.md)

### 2.1 Five-Layer Architecture - ADR-002

> **Section Goal**: Understand the five-layer separation of responsibilities and the user-facing
> path.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 L0["Layer 0 Result"]
 L1["Layer 1 Effect"]
 L2["Layer 2 Comp"]
 L3["Layer 3 Reg/Scope"]
 L4["Layer 4 Injector"]
 L0 --> L1 --> L2 --> L3 --> L4
 classDef layer0 fill:#f8fafc,stroke:#94a3b8,stroke-width:2px,color:#0f172a
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class L0 layer0
 class L1 layer1
 class L2 layer2
 class L3 layer2
 class L4 layer3
```

**Explanation**: The five layers cleanly separate responsibilities. Layer 0 defines the
error/success boundary, Layer 1 provides pure composition semantics, Layer 2 is a policy wrapper
over Effect carrying dependencies and extension metadata, Layer 3 handles dependency management, and
Layer 4 orchestrates runtime resolution and execution.

| Layer   | Component              | Responsibility                              | Notes                               |
| ------- | ---------------------- | ------------------------------------------- | ----------------------------------- |
| Layer 0 | `Result[E, T]`         | Explicit error boundary                     | Variance rules in ADR-009           |
| Layer 1 | `Effect[R, E, T]`      | Pure composition (ctx + Result)             | Compose only, no execution          |
| Layer 2 | `Computation[R, E, T]` | Dependency declaration + extension metadata | Policy wrapper over Effect          |
| Layer 3 | Registry/Scope         | Registry/Scope/Provider                     | Dependency management and lifecycle |
| Layer 4 | `Injector`             | Resolution + execution orchestration        | Concurrency support                 |

```python
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


class Database:
    def __init__(self) -> None:
        self.last_saved = None

    def save(self, order: "Order") -> None:
        self.last_saved = order


class Order:
    def __init__(self, order_id: int) -> None:
        self.id = order_id


# Layer 1: pure Effect
effect = Effect.pure(10).map(lambda x: x * 2)
result = effect.run({})  # Result[Exception, int]
effect_message = result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)

# Layers 2-4: DI injection
injector = Injector()


@di.injectable
def handler(db: Inject[Database]) -> Result[Exception, str]:
    order = Order(order_id=1)
    db.save(order)
    return Result.success(f"Saved order {order.id}")


result = injector.run(handler)  # Resolve db automatically and execute
handler_message = result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)
```

**Note**: `unwrap()` raises `UnwrapError` on Failure (carrying the interrupted Result). Use it only
at boundaries or in tests. Business flows should prefer `fold` or combinators
(`map`/`flat_map`/`or_else`).

### 2.2 Key ADR Decisions

**ADR-002**: Five-layer architecture

- **Decision**: Decouple pure composition from runtime execution, with clear layers.
- **Reason**: Stable semantics, testable, evolvable.
- **Impact**: Composition layers do not depend on injector or executor.

**ADR-004**: `Injector.run()` returns Result

- **Decision**: `Injector.run() -> Result[E, T]`; framework errors still raise exceptions.
- **Reason**: Business errors are composable; framework errors fail fast.
- **Impact**: No nested Result, no exception swallowing.

**ADR-010 + ADR-012**: Three-tier concurrency model

- **Tier 1**: Injector (single-threaded, default)
- **Tier 2**: ThreadSafeInjector (multi-threaded, lock-free reads, locked Scope writes)
- **Tier 3**: AsyncInjector (async, `asyncio.gather` concurrency)

**ADR-007**: Exception taxonomy

- **Decision**: Framework errors inherit from `di_effect_core.exceptions.Error`.
- **Benefit**: Structured context and consistent observability; business errors stay in Result.

---

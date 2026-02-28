# 6. Enhanced error diagnostics

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_LIFECYCLE_DIAGNOSTICS.md](../02_LIFECYCLE_DIAGNOSTICS.md)

> **Section Goal**: Provide intelligent diagnostics including spell checks, dependency path tracing,
> and fix suggestions.

**B-6 decision**: spelling + full path + fix guidance

Diagnostics in v0.3.x are structured and composable:

- `DiagnosticsReport` carries a code/message/payload alongside errors and validation.
- `Injector.diagnostics()` emits a snapshot of graph, plan cache, config, and unresolved edges.
- `Injector.plan_cache_snapshot()` captures plan compatibility details for `doctor plan`.

### 6.1 Diagnostics flow

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph E1["E1"]
 direction TB
 D1["Resolve failure"]
 D2["Record dep path"]
 D3["Capture exception"]
 D1 --> D2 --> D3
 end
 subgraph E2["E2"]
 direction TB
 A1["Spell check"]
 A2["Similarity match"]
 A3["Generate tips"]
 A1 --> A2 --> A3
 end
 subgraph E3["Error report"]
 direction TB
 R1["Full path"]
 R2["Fix suggestions"]
 R3["Registry snapshot"]
 R1 --> R2 --> R3
 end
 E1 --> E2 --> E3
 classDef layer1 fill:#fff8e1,stroke:#ffa000,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 class D1,D2,D3 layer1
 class A1,A2,A3 layer2
 class R1,R2,R3 layer3
```

#### Diagram highlights (continued 4)

1. **Three-phase diagnostics**: detect -> analyze -> report.
2. **Path tracing**: record full dependency path for quick root cause.
3. **Smart suggestions**: spell + similarity recommendations reduce debug time.
4. **Registry snapshot**: show all registered types for troubleshooting.

**Key takeaway**: Intelligent diagnostics speed up root cause analysis.

### 6.2 Error message example

```python
# Example error
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.injector.core import Injector


class Database:
    pass


injector = Injector()

try:
    injector.resolve(Database)  # typo
except DependencyNotFoundError as e:
    error = e  # caller decides how to format/emit
```

**Output**:

```text
Cannot resolve dependency: Database

Dependency path: UserService -> OrderService -> Database

Did you mean one of these?
 Databasee
 DataCache

Registered types (5):
- Databasee
- Cache
- DataCache
- UserService
- OrderService

Fix suggestions:
 1. Register Databasee (if the type name is intentional):
 injector.register(Databasee, lambda: Databasee("postgres://"))

 2. Or fix typo -> Databasee
```

### 6.3 Diagnostic features

| Feature             | Description                           | Example                                                          |
| ------------------- | ------------------------------------- | ---------------------------------------------------------------- |
| Spell check         | similarity matching                   | `Database` -> `Databasee`                                        |
| Dependency path     | full call chain                       | `A -> B -> C`                                                    |
| Fix suggestions     | registration snippet                  | `injector.register(Databasee, lambda: Databasee("postgres://"))` |
| Cycle detection     | Mermaid diagram                       | visualize cycles                                                 |
| DiagnosticsReport   | structured payload attached to errors | `error.diagnostics.to_dict()`                                    |
| Plan cache snapshot | plan compatibility + cache stats      | `injector.plan_cache_snapshot()`                                 |

### 6.4 DiagnosticsReport payloads

`DiagnosticsReport` turns diagnostics into a first-class data object.

```python
from di_effect_core.diagnostics.core import DiagnosticsReport
from di_effect_core.exceptions.contract import ContractError

report = DiagnosticsReport(
    code="DI-COMP-DEP", message="Marker coverage", payload={"coverage": 0.75}
)
raise ContractError("Marker validation failed", diagnostics=report)
```

### 6.5 Injector diagnostics and plan cache snapshots

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector

injector = Injector(
    config=DIConfig(diagnostics_level="debug", plan_cache_auto_prune=True)
)
diagnostics = injector.diagnostics()
plan_snapshot = injector.plan_cache_snapshot()
```

- `diagnostics` includes graph stats, config, plan cache stats, unresolved edges.
- `plan_cache_snapshot()` includes plan compatibility and auto-prune results.
- `di-effect doctor plan --check` fails on incompatible plans; `--prune` applies the policy.

---

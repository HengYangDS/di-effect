---
Status: stable
Date: 2026-04-14
---

# Architecture Overview

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Architecture Layers and Concurrency](../architecture-layers.md)
- **Back**: [Architecture Layers and Concurrency](../architecture-layers.md)

## Architecture Overview

> **Section Goal**: Present the full layered architecture from user code down to dependencies.

### Overall Architecture Diagram

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Entry["User Entry"]
 direction TB
 subgraph UserCode["User Code"]
 direction TB
 UC1["Injectable"]
 UC2["Run"]
 end
 subgraph DSL["Public DSL"]
 direction TB
 DSL1["injectable"]
 DSL2["run"]
 DSL3["register"]
 end
 UC1 --> DSL1
 UC2 --> DSL2
 end
 subgraph CoreLayers["CoreLayers"]
 direction TB
 L0["Result[E, T]"]
 L1["Effect[R, E, T]"]
 L2["Computation[R,E,T]"]
 L3["Dep management"]
 L4["Injector"]
 L0 --> L1 --> L2 --> L3 --> L4
 end
 subgraph Concurrency["Concurrency"]
 direction TB
 T1["Injector"]
 T2["ThreadSafe Inj"]
 T3["Async Injector"]
 T1 --> T2 --> T3
 end
 subgraph Foundation["Foundation"]
 direction TB
 F1["pyrsistent"] --- F2["graphlib/networkx"] --- F3["cachetools"] --- F4["compat attrs"]
 end
 DSL1 --> L0
 DSL2 --> L0
 L4 --> T1
 T3 --> F2
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class UC1,UC2 layer1
 class DSL1,DSL2,DSL3 layer1
 class L0,L1,L2,L3,L4 layer2
 class T1,T2,T3 layer2
 class F1,F2,F3,F4 layer3
```

#### Diagram highlights

1. **Clear layering**: five-layer architecture from user code to dependencies with explicit
   boundaries
1. **Five-layer path**: Layer 0 error boundary -> Layer 1 pure composition -> Layer 2 extension
   carrier -> Layer 3 dependency management -> Layer 4 orchestration
1. **Optional concurrency modes**: single-threaded -> thread-safe -> async, choose per scenario
1. **Isolation**: each layer depends only on lower layers, avoiding cycles and tight coupling

**Key takeaway**: Layered responsibilities ensure maintainability.

**Layer overview**:

- **User Code** - application layer, declares dependencies with `@di.injectable`
- **DSL Layer** - user-friendly API, hides internals
- **Five layers** - Layer 0 Result -> Layer 1 Effect -> Layer 2 Computation -> Layer 3 Dependency
  management -> Layer 4 Injector
- **Concurrency** - single-threaded -> multi-threaded (lock-free reads, locked Scope writes) ->
  async (`asyncio.gather`)
- **Foundation** -
  pyrsistent/graphlib/[di-effect-compat](../../../packages/di-effect-compat/README.md) modules
  (networkx optional) and other base dependencies

#### Layer responsibilities

| Layer         | Component                              | Responsibility                                                        | ADR                                                             |
| ------------- | -------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------- |
| **User Code** | Application code                       | Business logic, dependency definitions                                | -                                                               |
| **DSL Layer** | di.\* API                              | User-facing API                                                       | -                                                               |
| **Layer 0**   | Result[E, T]                           | Explicit error boundary                                               | [ADR-023](../../adr/accepted/adr-023-result-type-definition.md) |
| **Layer 1**   | Effect[R, E, T]                        | Pure composition (ctx + Result)                                       | [ADR-002](../../adr/accepted/adr-002-effect-five-layer.md)      |
| **Layer 2**   | Computation[R, E, T]                   | Extension metadata and policy attachment (policy wrapper over Effect) | [ADR-002](../../adr/accepted/adr-002-effect-five-layer.md)      |
| **Layer 3**   | Dependency management (Registry/Scope) | Dependency management and lifecycle                                   | [ADR-005](../../adr/accepted/adr-005-scope-abstraction.md)      |
| **Layer 4**   | Injector                               | Runtime orchestration and execution                                   | [ADR-004](../../adr/accepted/adr-004-di-run-return.md)          |

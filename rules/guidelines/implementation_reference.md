# Layer 2: Implementation Reference

**Note:** Examples are illustrative only. Do not copy import paths or IDs from them. Use
[SSOT Reference Map](appendices/ssot_reference_map.md) for authoritative paths and policy IDs.

---

## Reference

### Structural Patterns (Protocol, ABC, Composition)

#### Protocol vs ABC (See [Decision Matrix (Summary)](decision_lookup.md#decision-matrix-summary) for decision criteria)

Rule: use Protocol for behavioral contracts; use ABC only when sharing implementation. Example
(project-flavored): see
[Project Example Snippets: Protocol vs ABC](appendices/project_example_snippets.md#protocol-vs-abc).

#### Composition Over Inheritance (Required when inheritance depth > 3)

Rule: inheritance depth > 3 is not allowed; refactor to composition with behaviors that stay within
class size thresholds
([Module Size Thresholds](context_rationale.md#module-size-thresholds-soft-hard)). Example
(project-flavored): see
[Project Example Snippets: Composition Over Inheritance](appendices/project_example_snippets.md#composition-over-inheritance).

#### Paradigm Selection Matrix

Rule: use classes when state mutates across calls; use pure functions when inputs fully determine
outputs.

```mermaid
%%{init: {"theme": "base", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Q1{"Mutable state"}
  Q1 -->|"Yes"| OOP["OOP class"]
  OOP --> Q2{"Complex rules"}
  Q2 -->|"Yes"| Domain["Domain object"]
  Q2 -->|"No"| Attrs["Attrs wrapper"]
  Q1 -->|"No"| FP["Pure functions"]
  FP --> Q3{"Data pipeline"}
  Q3 -->|"Yes"| Comp["Comprehensions"]
  Q3 -->|"No"| Util["Utility function"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
  class Q1,Q2,Q3 decision
  class OOP,Domain,Attrs,FP,Comp,Util step
```

### Behavioral Patterns (Strategy, Observer, Adapter)

#### Strategy - Multiple algorithms, runtime selection

Rule: use Strategy when multiple algorithms are selected at runtime; keep a stable algorithm
protocol. Example (project-flavored): see
[Project Example Snippets: Strategy Pattern](appendices/project_example_snippets.md#strategy-pattern).

#### Observer - Multiple components react to event

Rule: decouple publishers from subscribers using hooks/events; listeners must not depend on each
other. Example (project-flavored): see
[Project Example Snippets: Observer Pattern](appendices/project_example_snippets.md#observer-pattern).

#### Adapter - Interface compatibility

Rule: keep the external surface stable while mapping to modern domain types; isolate translation in
one adapter. Example (project-flavored): see
[Project Example Snippets: Adapter Pattern](appendices/project_example_snippets.md#adapter-pattern).

### Dependency Injection (3-Layer Model)

Rule: start with type-level contracts, add hooks for extensibility, then lazy-load optional deps.
Example (project-flavored): see
[Project Example Snippets: DI 3-Layer Model](appendices/project_example_snippets.md#di-3-layer-model).

### Dependency Markers and Parameter Semantics

Rule: mark every dependency parameter with Inject/Param/Value/ConfigKey; unmarked params are
runtime-only.

Example (project-flavored): see
[Project Example Snippets: Dependency Markers](appendices/project_example_snippets.md#dependency-markers).

### Lazy Dependencies and Cycle Breaks

Rule: cycles are errors unless explicitly broken with `Lazy`.

Example (project-flavored): see
[Project Example Snippets: Lazy Cycle Break](appendices/project_example_snippets.md#lazy-cycle-break).

### Core Runtime Contracts (Result, Effect, Computation, Injector)

Rule: Result and Effect are the core contracts; keep error channels explicit.

Example (project-flavored): see
[Project Example Snippets: Core Runtime Contracts](appendices/project_example_snippets.md#core-runtime-contracts).

Rules:

- Result type order is `Result[E, T]`; use `Result.success`/`Result.failure` only.
- `Effect.run` and `Injector.run` return Result; handlers must return Result (use
  `Computation.from_pure` for pure values).

- Framework failures raise `Error` subclasses; business failures are `Result.failure`; convert only
  at boundaries.

- Core returns data only; logging/metrics via hooks/plugins.

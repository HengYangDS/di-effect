# Implementation Reference

**Note:** Examples are illustrative only. Do not copy import paths or IDs from them. Use
[SSOT Reference Map](../reference/ssot-reference-map.md) for authoritative paths and policy IDs.

---

## Contract

| Field     | Resolution                                                                                                                        |
| --------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Development Guidelines](../../guidelines.md), [Context and Rationale](context-rationale.md), SSOT owners, and package contracts. |
| Trigger   | A code shape, pattern, DI boundary, Result/Effect contract, or dependency marker decision is needed.                              |
| Action    | Use the smallest pattern that preserves explicit contracts; keep examples illustrative and resolve real imports from owners.      |
| Evidence  | Focused tests, type/lint gates, module-layout check, and linked owner references for any project-specific path or symbol.         |
| Stop      | Copying example paths as authority, adding wrappers instead of owners, implicit DI markers, unclear error channel, or no tests.   |

---

## Structural Patterns (Protocol, ABC, Composition)

### Protocol vs ABC

Rule: use Protocol for behavioral contracts; use ABC only when sharing implementation. Example
(project-flavored): see [Project Example Snippets: Protocol vs ABC][example-protocol-abc].

### Composition Over Inheritance

Rule: inheritance depth > 3 is not allowed; refactor to composition with behaviors that stay within
class size thresholds
([Module Size Thresholds](context-rationale.md#module-size-thresholds-soft-hard)). Example
(project-flavored): see
[Project Example Snippets: Composition Over Inheritance][example-composition].

### Paradigm Selection Matrix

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

---

## Behavioral Patterns (Strategy, Observer, Adapter)

### Strategy

Rule: use Strategy when multiple algorithms are selected at runtime; keep a stable algorithm
protocol. Example (project-flavored): see
[Project Example Snippets: Strategy Pattern][example-strategy].

### Observer

Rule: decouple publishers from subscribers using hooks/events; listeners must not depend on each
other. Example (project-flavored): see
[Project Example Snippets: Observer Pattern][example-observer].

### Adapter

Rule: keep the external surface stable while mapping to modern domain types; isolate translation in
one adapter. Example (project-flavored): see
[Project Example Snippets: Adapter Pattern][example-adapter].

---

## Dependency Injection (3-Layer Model)

Rule: start with type-level contracts, add hooks for extensibility, then lazy-load optional deps.
Example (project-flavored): see [Project Example Snippets: DI 3-Layer Model][example-di-layer].

---

## Dependency Markers and Parameter Semantics

Rule: mark every dependency parameter with Inject/Param/Value/ConfigKey; unmarked params are
runtime-only.

Example (project-flavored): see
[Project Example Snippets: Dependency Markers][example-dependency-markers].

---

## Lazy Dependencies and Cycle Breaks

Rule: cycles are errors unless explicitly broken with `Lazy`.

Example (project-flavored): see [Project Example Snippets: Lazy Cycle Break][example-lazy-cycle].

---

## Core Runtime Contracts (Result, Effect, Computation, Injector)

Rule: Result and Effect are the core contracts; keep error channels explicit.

Example (project-flavored): see
[Project Example Snippets: Core Runtime Contracts][example-core-runtime].

Rules:

- Result type order is `Result[E, T]`; use `Result.success`/`Result.failure` only.
- `Effect.run` and `Injector.run` return Result; handlers must return Result (use
  `Computation.from_pure` for pure values).
- Framework failures raise `Error` subclasses; business failures are `Result.failure`; convert only
  at boundaries.
- Core returns data only; logging/metrics via hooks/plugins.

[example-adapter]: ../reference/project-example-snippets.md#adapter-pattern
[example-composition]: ../reference/project-example-snippets.md#composition-over-inheritance
[example-core-runtime]: ../reference/project-example-snippets.md#core-runtime-contracts
[example-dependency-markers]: ../reference/project-example-snippets.md#dependency-markers
[example-di-layer]: ../reference/project-example-snippets.md#di-3-layer-model
[example-lazy-cycle]: ../reference/project-example-snippets.md#lazy-cycle-break
[example-observer]: ../reference/project-example-snippets.md#observer-pattern
[example-protocol-abc]: ../reference/project-example-snippets.md#protocol-vs-abc
[example-strategy]: ../reference/project-example-snippets.md#strategy-pattern

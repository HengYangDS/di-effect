# Layer 2: Implementation Reference

**Note:** Examples are illustrative only. Do not copy import paths or IDs from them. Use Appendix D
for authoritative paths and policy IDs.

---

## Reference

### 2.1 Structural Patterns (Protocol, ABC, Composition)

#### Protocol vs ABC (See Section 1.1 for decision criteria)

Rule: use Protocol for behavioral contracts; use ABC only when sharing implementation. Example
(project-flavored): see Appendix E.1.

#### Composition Over Inheritance (Required when inheritance depth > 3)

Rule: inheritance depth > 3 is not allowed; refactor to composition with behaviors that stay within
class size thresholds (Section 3.3). Example (project-flavored): see Appendix E.2.

#### Paradigm Selection Matrix

Rule: use classes when state mutates across calls; use pure functions when inputs fully determine
outputs.

```text
Has mutable state over time?
|-- YES -> OOP (class with methods)
|   \-- Complex invariants? -> Rich domain object
|       Simple data? -> project attrs wrapper (Appendix D)
\-- NO -> FP (pure functions)
    \-- Data pipeline? -> Comprehensions/generators
        Single operation? -> Utility function
```

### 2.2 Behavioral Patterns (Strategy, Observer, Adapter)

#### Strategy - Multiple algorithms, runtime selection

Rule: use Strategy when multiple algorithms are selected at runtime; keep a stable algorithm
protocol. Example (project-flavored): see Appendix E.3.

#### Observer - Multiple components react to event

Rule: decouple publishers from subscribers using hooks/events; listeners must not depend on each
other. Example (project-flavored): see Appendix E.4.

#### Adapter - Interface compatibility

Rule: keep the external surface stable while mapping to modern domain types; isolate translation in
one adapter. Example (project-flavored): see Appendix E.5.

### 2.3 Dependency Injection (3-Layer Model)

Rule: start with type-level contracts, add hooks for extensibility, then lazy-load optional deps.
Example (project-flavored): see Appendix E.6.

### 2.4 Dependency Markers and Parameter Semantics

Rule: mark every dependency parameter with Inject/Param/Value/ConfigKey; unmarked params are
runtime-only.

Example (project-flavored): see Appendix E.7.

### 2.5 Lazy Dependencies and Cycle Breaks

Rule: cycles are errors unless explicitly broken with `Lazy`.

Example (project-flavored): see Appendix E.8.

### 2.6 Core Runtime Contracts (Result, Effect, Computation, Injector)

Rule: Result and Effect are the core contracts; keep error channels explicit.

Example (project-flavored): see Appendix E.9.

Rules:

- Result type order is `Result[E, T]`; use `Result.success`/`Result.failure` only.
- `Effect.run` and `Injector.run` return Result; handlers must return Result (use
  `Computation.from_pure` for pure values).
- Framework failures raise `Error` subclasses; business failures are `Result.failure`; convert only
  at boundaries.
- Core returns data only; logging/metrics via hooks/plugins.

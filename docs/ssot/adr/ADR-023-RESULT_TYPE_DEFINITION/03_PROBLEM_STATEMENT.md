# Problem Statement

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-023-RESULT_TYPE_DEFINITION.md](../ADR-023-RESULT_TYPE_DEFINITION.md)

**Core Question**: How do we define a Result type that is mathematically sound, logically
composable, and operationally safe while keeping exception boundaries explicit and performance
stable?

### First-Principles Requirements - Invariants

- **Semantic invariant**: Result is a disjoint, tagged sum type with exactly one active branch
  (success or failure).
- **Behavioral invariant**: Composition must not implicitly capture exceptions; failure must
  short-circuit deterministically.
- **Closure invariant**: Only Success and Failure are valid constructors; type-level unions do not
  define the algebra.

### Functional Requirements

- **Typed branches**: Success and Failure must be explicit and typed.
- **Composition laws**: map/flat_map/or_else must support Functor/Monad reasoning.
- **Explicit boundary**: exception capture is opt-in via a Safe API or attempt primitive.
- **Safe boundary semantics**: Safe API captures Exception by default; optional exception filters
  are explicit and narrow the error type only when requested.
- **Closed hierarchy**: Result is a closed hierarchy by design; external subclassing is not part of
  the contract.
- **Explicit constructors**: core construction uses Success/Failure and Result.success/failure; no
  short aliases in core.
- **No implicit truthiness**: Result does not define ****bool**** to avoid implicit control flow.

**Continued**:

- **Total elimination**: fold provides explicit deconstruction without implicit branching.
- **Observability**: tracing and audit metadata must persist immutably and merge predictably.
- **Safe logging**: structured logging must never throw, with redaction support.
- **Metadata limits**: metadata size and key counts are bounded to prevent unbounded growth.
- **Error chain**: capture cause/context for diagnostics with cycle and depth limits.
- **Partial extraction**: unwrap/expect are explicit boundary-only tools, not a default control
  flow.
- **Boundary exception type**: unwrap/expect raise UnwrapError that carries the halted Result for
  audit and diagnostics.

**Continued**:

- **Batch behavior**: sequence and traverse are fail-fast; accumulation is an extension.
- **Value semantics**: metadata participates in equality and hashing when components are hashable.

### Assumptions

- **Error domain**: operational errors are modeled as Exception subclasses.
- **Metadata shape**: metadata is shallow key/value context suitable for logs.
- **Encoding**: metadata values are JSON-safe or safe-encodable.

### Non-Goals

- **Async Result**: asynchronous variants are defined outside the core.
- **Error accumulation**: validated or collect-all semantics are separate extensions.
- **Wire protocols**: stable serialization formats are handled at the application boundary.
- **BaseException capture**: system-exit conditions remain outside the error channel.
- **Typing.Union as SSOT**: a Union alias is not a semantic definition of Result.
- **Convenience combinators**: map_or/map_or_else, apply, swap (only for Exception-valued Success),
  zip/zip_with, ensure live in `di_effect_core.result.combinators`, and
  inspect_success/inspect_failure live in `di_effect_core.result.inspectors` (see ADR-024).
- **Do-notation**: generator-based do-notation is out of scope; it requires type-checker plugin
  support.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets).
This ADR defines which budgets apply.

---

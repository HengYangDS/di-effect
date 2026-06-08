---
id: ADR-023-result-type-definition
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 4.9
decision_changed: 2026-02-28
record_reviewed: 2026-05-13
summary: Result Type Definition
supersedes:
superseded_by:
links:
---

# ADR-023: Result Type Definition

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 4.9
- **Decision Change Date**: 2026-02-28
- **Record Review Date**: 2026-05-13
- **Scope**: Core ([di-effect-core](../../../../packages/di-effect-core/README.md))
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR governs the Result algebra, explicit error boundaries, and
> observability semantics; user code and plugins are out of scope.
>
> **Ops Note**: Logging uses
> [`di_effect_core.serde.safe_encode`][implementation-core-implementation]
> ([ADR-026](adr-026-serialization-strategy.md)); if unavailable, fall back to safe string
> rendering.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Start from first-principles invariants; do not treat existing code as authority.

---

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Selection Guidance](#selection-guidance)
- [Architecture Boundary](#architecture-boundary)

**Continued**:

- [Impact Assessment](#impact-assessment)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

di-effect-core is a framework kernel that must keep failure semantics explicit, composable, and
auditable for enterprise use. Exceptions are not values and therefore do not compose; they are also
hard to analyze in static typing and hard to observe reliably in production.

A Result algebra turns failures into values, enabling deterministic composition, type-driven
reasoning, and structured observability. To preserve correctness, exception capture must be explicit
and separated from core composition.

---

## Problem Statement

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

#### Functional Requirements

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

#### Assumptions

- **Error domain**: operational errors are modeled as Exception subclasses.
- **Metadata shape**: metadata is shallow key/value context suitable for logs.
- **Encoding**: metadata values are JSON-safe or safe-encodable.

#### Non-Goals

- **Async Result**: asynchronous variants are defined outside the core.
- **Error accumulation**: validated or collect-all semantics are separate extensions.
- **Wire protocols**: stable serialization formats are handled at the application boundary.
- **BaseException capture**: system-exit conditions remain outside the error channel.
- **Typing.Union as authority**: a Union alias is not a semantic definition of Result.
- **Convenience combinators**: map_or/map_or_else, apply, swap (only for Exception-valued Success),
  zip/zip_with, ensure live in
  [`di_effect_core.result.combinators`][implementation-combinators-implementation], and
  inspect_success/inspect_failure live in
  [`di_effect_core.result.inspectors`][implementation-inspectors-implementation] (see
  [ADR-024](adr-024-result-extensions.md)).
- **Do-notation**: generator-based do-notation is out of scope; it requires type-checker plugin
  support.

#### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] with slots; no dataclasses; follow
  [Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate].
- **Error Type**: E is bound to Exception (not BaseException); Safe API catches Exception or an
  explicit subset only.
- **TypeVar Policy**: Must follow [ADR-009](adr-009-type-variable-management.md) TypeVar Registry
  and naming conventions.
- **Safe Encoder**: Safe encoding contract and adapters are defined in
  [ADR-026](adr-026-serialization-strategy.md); Result logging uses
  [`di_effect_core.serde.safe_encode`][implementation-core-implementation].
- **Result Representation**: Result is a closed hierarchy; typing.Union may be used locally for
  narrowing but is not the definition.

**Continued**:

- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../../pyproject.toml);
  avoid bespoke frameworks.
- **Dependency Versions**: Version ranges are owned by [pyproject.toml](../../../../pyproject.toml)
  and lock files.
- **Authority**: Python compatibility is defined in
  [Python portability authority][config-python-portability-authority-config]; dependency versions
  are defined in [pyproject.toml](../../../../pyproject.toml) and lock files;
  [tox.ini](../../../../tox.ini) is a matrix projection.

---

## Decision

**Selected Approach**: Result Core (Exact API) with explicit Safe API boundary and a safe log
encoder contract.

### Key Properties Coverage

| Invariant             | How the design guarantees it                  |
| --------------------- | --------------------------------------------- |
| Sum type semantics    | Two explicit branches with mutual exclusivity |
| Explicit boundary     | Core composition does not catch exceptions    |
| Deterministic failure | Failure short-circuits in O(1)                |
| Safe logging          | Safe encoder and redaction defaults           |

#### Key Object Mapping - Authority

| Component   | Data Structure                                                                                                                                                                                                                                                                 | Rationale                                       |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------- |
| Result Core | Closed hierarchy ([Result](../../../../packages/di-effect-core/src/di_effect_core/result/base.py), [Success](../../../../packages/di-effect-core/src/di_effect_core/result/outcomes.py), [Failure](../../../../packages/di-effect-core/src/di_effect_core/result/outcomes.py)) | Algebraic correctness and composability         |
| Exact API   | Core combinators (no capture)                                                                                                                                                                                                                                                  | Transparency, lawfulness, and minimal overhead  |
| Safe API    | [`di_effect_core.result.safe`](../../../../packages/di-effect-core/src/di_effect_core/result/safe.py)                                                                                                                                                                          | Opt-in exception capture without polluting core |
| Metadata    | Immutable tracing/audit context maps (MapBackend)                                                                                                                                                                                                                              | Observability with predictable merge semantics  |
| Error Chain | Cause/context traversal                                                                                                                                                                                                                                                        | Diagnostic fidelity with cycle guard            |
| Log Encoder | [`di_effect_core.serde.safe_encode`](../../../../packages/di-effect-core/src/di_effect_core/serde/core.py)                                                                                                                                                                     | Logging must never throw                        |

**Notes**:

- Metadata merge is shallow and right-biased across tracing and audit contexts.
- Metadata participates in equality and hashing when components are hashable; value-only comparisons
  are an explicit opt-in outside the core.
- Redaction applies to metadata only; value/error payloads are never redacted by the core.
- Safe encoder contract is defined in [ADR-026](adr-026-serialization-strategy.md); Result logging
  delegates to [`di_effect_core.serde.safe_encode`][implementation-core-implementation].
- Naming convention is T for current value, U/V for mapped values, E for error, F for mapped error.
  A/B are reserved for theoretical laws only.
- typing.Union is a convenience for local type narrowing, not a semantic definition.
- Core naming avoids short aliases (ok/err); explicit constructors are required for auditability.

**Continued**:

- Error channel policy is defined in [ADR-028](adr-028-error-channel-policy.md); framework errors
  only enter Result via explicit boundary APIs.

#### Core API Surface - Authority

- **Constructors**: `Result.success(value, *, tracing=None, audit=None)`,
  `Result.failure(error, *, tracing=None, audit=None)`, `Success(...)`, `Failure(...)`.
- **Predicates**: `is_success()`, `is_failure()`.
- **Exact combinators**: `map`, `flat_map`, `map_error`, `or_else`, `fold` (exact combinators never
  capture exceptions).
- **Batch combinators**: `sequence(results)`, `traverse(items, f)` (fail-fast; accumulation is not
  part of core).
- **Diagnostics and observability**: `error_chain`, `with_tracing`, `with_audit`.

#### Boundary APIs - Authority

- **Exception capture**: `attempt(...)` and `safe(exceptions=...)` in
  [`di_effect_core.result.safe`][implementation-safe-implementation].
- **Safe combinators**: `map_safe(result, f, exceptions=...)` and
  `flat_map_safe(result, f, exceptions=...)` in
  [`di_effect_core.result.safe`][implementation-safe-implementation].
- **Explicit extraction**: `unwrap()` and `expect(message)` are boundary-only and must not be used
  for control flow.
- **Boundary exception**: UnwrapError includes the halted Result instance for audit and debugging.
- **Safe logging**: `to_log_dict(...)` in
  [`di_effect_core.result.logging`][implementation-logging-implementation], delegating to
  [`di_effect_core.serde.safe_encode`][implementation-core-implementation]
  ([ADR-026](adr-026-serialization-strategy.md)).

#### Metadata Merge Rules - Authority

- `map` / `map_error`: preserve tracing and audit metadata unchanged.
- `flat_map` / `or_else`: merge caller metadata with returned Result metadata (right-biased).
- `sequence` / `traverse`: merge metadata in iteration order (right-biased).
- `with_tracing` / `with_audit`: merge provided keys into existing metadata (right-biased).

---

## Rationale

### Exceptions Only

- **Strengths**: Minimal API surface.
- **Constraints**: Not composable, not type-directed, hard to audit and test.

#### Implicit Exception Capture in map/flat_map

- **Strengths**: Convenience for callers.
- **Constraints**: Breaks algebraic transparency and hides error boundaries.

#### Schema-Driven Serialization - pydantic/marshmallow

- **Strengths**: Strong validation and rich ecosystems.
- **Constraints**: Heavy dependency footprint and not aligned with lightweight log safety; Pydantic
  remains an optional validation concern rather than the Result core definition.

#### Typing.Union as Result Definition

- **Strengths**: Short annotations and convenient narrowing.
- **Constraints**: Lacks constructor control and disjoint-tag semantics; cannot serve as the
  algebraic definition.

#### Short Aliases - ok/err

- **Strengths**: Concise call sites.
- **Constraints**: Implicit semantics in enterprise code review; reduced searchability and higher
  onboarding cost.

#### Explicit Result Core + Safe API + Safe Encoder - Selected

- **Strengths**: Clear boundaries, composability, safe observability, and stable enterprise audit
  paths.
- **Constraints**: Requires explicit opt-in when capturing exceptions; schema validation stays at
  the boundary.
- **Serde module**: Safe encoder contract lives in [ADR-026](adr-026-serialization-strategy.md) and
  is used by Result logging.

---

## Selection Guidance

### Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Use Result]) --> Capture{Capture errors?}
 Capture -->|Yes| Safe[Use Safe API]
 Capture -->|No| Exact[Exact combinators]
 Safe --> Log{Need logs?}
 Exact --> Log
 Log --> Encoder[Use safe encoder]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class Encoder,Exact,Safe step
 class Capture,Log decision
 class Start terminal
```

#### Derivation Steps - From Invariants to Design

1. Sum type invariant -> explicit Success and Failure branches only.
1. Explicit boundary invariant -> no implicit capture in core combinators.
1. Observability requirement -> immutable metadata and safe log encoding.
1. Closure invariant -> closed hierarchy with explicit constructors.
1. Enterprise safety -> metadata-aware equality and audit-safe logging defaults.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Result Core"]
 direction TB
 C1["Success/Failure"]:::core
 C2["Core Combinators"]:::core
 C1 --- C2
 end
 subgraph Boundary["Boundary Layer"]
 direction TB
 B1["Safe API"]:::boundary
 B2["Safe Log Encoder"]:::boundary
 B1 --- B2
 end
 subgraph User["User Layer"]
 direction TB
 U1["Domain Errors"]:::user
 U2["App Protocols"]:::user
 U1 --- U2
 end
 Core --> Boundary --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
 style Core fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
 style Boundary fill:#f5f3ff,stroke:#e9d5ff,stroke-width:1px,color:#0f172a
 style User fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
```

**Isolation Mechanism**: Core composition remains exception-transparent; Safe API is the only
capture boundary.

---

## Impact Assessment

### Advantages

- **Composability**: Algebraic laws are preserved in core operations.
- **Transparency**: Exception capture is explicit and reviewable.
- **Operational safety**: Logging is safe by default and supports redaction.

#### Risks and Mitigations

| Risk               | Impact                          | Level  | Mitigation                                   |
| ------------------ | ------------------------------- | ------ | -------------------------------------------- |
| Misuse of Safe API | Boundary becomes implicit       | Medium | Document boundary rules and review checklist |
| Metadata misuse    | Overloaded or sensitive context | Medium | Redaction policy and size limits             |
| Error chain noise  | Overly large diagnostics        | Low    | Depth limit and cycle guard                  |

#### Performance Conclusion

No performance checks yet. Targets are defined in "Performance and Stability Targets" and enforced
at implementation stage.

**Acceptance**: Implementation stage only.

1. Benchmarks for map/flat_map/fold/sequence and safe.attempt meet targets on CI baselines.
1. Safe log encoding never raises and preserves redaction behavior.
1. Metadata merge rules are verified with property tests across Success/Failure mixes.
1. Functor/Monad law checks pass for core combinators.

---

## Alternatives

| Option            | Assessment                    | Conclusion  |
| ----------------- | ----------------------------- | ----------- |
| Exceptions only   | Not composable, not typed     | Not adopted |
| Implicit capture  | Breaks algebraic transparency | Not adopted |
| Heavy schema libs | Excessive dependency cost     | Not adopted |

---

## References

- **[ADR-001](adr-001-immutability.md)**: Immutability for core data structures
- **[ADR-009](adr-009-type-variable-management.md)**: TypeVar governance and naming policy
- **[ADR-024](adr-024-result-extensions.md)**: Result extensions and optional combinators
- **[ADR-026](adr-026-serialization-strategy.md)**: Serde safe encoding contract
- **[ADR-028](adr-028-error-channel-policy.md)**: Error channel policy
- Rust Result and Haskell Either (conceptual references)
- PEP 484: Type Hints

---

## Appendix

Appendix content is retained in this ADR; no external appendix file is required.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 4.9     | 2026-02-28 | Amended      | Doc maintenance: update Result import paths.    | Changes active ruling while preserving the decision identity.      | [References](#references) + [Decision](#decision)                       |
| 4.8     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC | Changes active ruling while preserving the decision identity.      | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-21 | Accepted     | Initial Result concept                          | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-combinators-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/result/combinators.py
[implementation-core-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/serde/core.py
[implementation-inspectors-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/result/inspectors.py
[implementation-logging-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/result/logging.py
[implementation-safe-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/result/safe.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate

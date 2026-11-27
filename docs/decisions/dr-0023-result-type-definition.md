---
subject: di-effect:decision:dr-0023
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/result/base.py
    - ../../packages/di-effect-core/src/di_effect_core/result/outcomes.py
    - ../../packages/di-effect-core/src/di_effect_core/result/safe.py
decision_id: DR-0023
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-02-28
record_reviewed: 2026-11-15
---

# DR-0023: Result Type Definition

## Context

di-effect-core is a framework kernel that keeps failure semantics explicit, composable and
auditable. An exception is not a value, so it does not compose; it is also hard to analyze in static
typing and hard to observe reliably in production. A Result algebra turns a failure into a value,
which gives deterministic composition, type-driven reasoning and structured observability. To keep
that sound, the capture of an exception must be explicit and separate from core composition.

The question is how to define a Result that is mathematically sound, composable and operationally
safe while the exception boundary stays explicit and the performance stays stable.

Three invariants shape the answer:

- Semantic invariant: Result is a disjoint, tagged sum type with exactly one active branch, success
  or failure.
- Behavioral invariant: composition does not capture an exception implicitly, and a failure
  short-circuits deterministically.
- Closure invariant: only Success and Failure are valid constructors, and a type-level union does
  not define the algebra.

The record also requires these properties:

- Typed branches: Success and Failure are explicit and typed.
- Composition laws: map, flat_map and or_else support functor and monad reasoning.
- Explicit boundary: exception capture is opt-in through a safe API or an attempt primitive.
- Safe boundary semantics: the safe API captures `Exception` by default, and an optional filter
  narrows the error type only on request.
- Closed hierarchy: Result is closed, and external subclassing is outside the contract.
- Explicit constructors: the core builds through Success, Failure and the two class methods, with no
  short alias.
- No implicit truthiness: Result defines no boolean, which would allow implicit control flow.
- Total elimination: fold deconstructs explicitly without implicit branching.
- Observability: tracing and audit metadata persist immutably and merge predictably.
- Safe logging: structured logging never throws and supports redaction.
- Metadata limits: the size and the key count of metadata are bounded.
- Error chain: the cause and context are captured with a cycle guard and a depth limit.
- Partial extraction: unwrap and expect are boundary-only tools and not a default control flow.
- Boundary exception type: unwrap and expect raise an error that carries the halted Result.
- Batch behavior: sequence and traverse fail fast, and accumulation is an extension.
- Value semantics: metadata takes part in equality and hashing when its components are hashable.

It rests on three assumptions: an operational error is modeled as an `Exception` subclass; metadata
is a shallow key and value context fit for a log; and a metadata value is JSON-safe or
safe-encodable.

It sets these non-goals:

- No asynchronous Result in the core.
- No error accumulation or collect-all semantics, which stay extensions.
- No wire protocol, because a stable serialization format belongs to the application boundary.
- No capture of a base exception, because a system-exit condition stays outside the error channel.
- No typing union as the definition of Result.
- The convenience combinators live in other owners: `map_or`, `map_or_else`, `apply`, `swap`,
  `zip`, `zip_with` and `ensure` in `di_effect_core.result.combinators`, and `inspect_success` and
  `inspect_failure` in `di_effect_core.result.inspectors`
  ([DR-0024](dr-0024-result-extensions.md)).
- No generator-based do-notation, which needs support from a type-checker plugin.

The record refers to other owners for its constraints:

- Python 3.12 is the runtime floor, and the code also runs on 3.13 and 3.14. Each package manifest
  declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on
  the three interpreters.
- Typing names come from the standard library, and runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)).
- Value objects are `attrs` classes with `attrs.frozen`, and no package imports `dataclasses`.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds that rule.
- The error type `E` is bound to `Exception` and not to a base exception, and the safe API catches
  `Exception` or an explicit subset only.
- Type variables follow [DR-0009](dr-0009-type-variable-management.md).
- The safe encoding contract belongs to [DR-0026](dr-0026-serialization-strategy.md), and Result
  logging uses `di_effect_core.serde.safe_encode`.
- Dependency ranges live in each package manifest and are pinned by `uv.lock`.

## Decision

The core provides a Result core with the exact API, an explicit safe API at the boundary, and a
safe encoder contract for logs.

Each invariant maps to one property of the design:

| Invariant             | How the design guarantees it                 |
| --------------------- | -------------------------------------------- |
| Sum type semantics    | Two explicit branches with mutual exclusion  |
| Explicit boundary     | Core composition does not catch an exception |
| Deterministic failure | A failure short-circuits at once             |
| Safe logging          | A safe encoder with redaction defaults       |

Each component has one owner, and the reason behind the choice is named with it:

| Component   | Owner                                                                          |
| ----------- | ------------------------------------------------------------------------------ |
| Result core | `Result`, `Success` and `Failure` in `result/base.py` and `result/outcomes.py` |
| Exact API   | The core combinators, which never capture an exception                         |
| Safe API    | `result/safe.py`, which captures only where the caller asks                    |
| Metadata    | Immutable tracing and audit context maps                                       |
| Error chain | Cause and context traversal with a cycle guard                                 |
| Log encoder | `serde/core.py`, so that logging never throws                                  |

The owners serve four reasons. The closed hierarchy gives algebraic correctness and composability.
The exact API gives transparency, lawfulness and minimal overhead. The safe API gives an opt-in
capture that does not pollute the core. The metadata, the error chain and the log encoder give
observability, diagnostic fidelity and a logging path that never throws.

These are the what; the reasons are the why.

Eight notes fix the details:

- The metadata merge is shallow and right-biased across the tracing and audit contexts.
- Metadata takes part in equality and hashing when its components are hashable. A value-only
  comparison is an explicit opt-in outside the core.
- Redaction applies to metadata only. The core never redacts a value or an error payload.
- The safe encoder contract belongs to [DR-0026](dr-0026-serialization-strategy.md), and Result
  logging delegates to `di_effect_core.serde.safe_encode`.
- The naming convention is T for the current value, U and V for mapped values, E for the error and F
  for a mapped error. A and B are reserved for the theoretical laws.
- A typing union is a convenience for local narrowing, not the definition of Result.
- The core avoids a short alias such as ok or err; an explicit constructor is required for
  auditability.
- The error channel policy belongs to [DR-0028](dr-0028-error-channel-policy.md), and a framework
  error enters Result only through an explicit boundary API.

The core API surface:

- Constructors: the class methods `success` and `failure`, each taking a value or an error and
  optional tracing and audit mappings, and the `Success` and `Failure` classes.
- Predicates: `is_success` and `is_failure`.
- Exact combinators: `map`, `flat_map`, `map_error`, `or_else` and `fold`, which never capture an
  exception.
- Batch combinators: `Result.sequence` and `Result.traverse`, which fail fast and live on `Result`
  in `result/base.py`.
- Diagnostics and observability: `error_chain`, `with_tracing` and `with_audit`.

The boundary API:

- Exception capture: `attempt` and the `safe` decorator in `di_effect_core.result.safe`.
- Safe combinators: `map_safe` and `flat_map_safe` in the same module.
- Explicit extraction: `unwrap` and `expect`, which are boundary-only and not a control flow.
- Boundary exception: `UnwrapError` carries the halted Result instance.
- Safe logging: `to_log_dict` in `di_effect_core.result.logging`, which delegates to the safe
  encoder.

The metadata merge rules:

- `map` and `map_error` preserve the tracing and audit metadata unchanged.
- `flat_map` and `or_else` merge the metadata of the caller with the metadata of the returned
  Result, the returned one winning on a shared key.
- `sequence` and `traverse` merge the metadata in iteration order, the later one winning.
- `with_tracing` and `with_audit` merge the provided keys into the existing metadata, the provided
  one winning.

The design derives from the invariants in five steps. The sum type invariant gives the explicit
branches alone. The explicit boundary invariant keeps capture out of the core combinators. The
observability requirement gives immutable metadata and safe log encoding. The closure invariant
gives a closed hierarchy with explicit constructors. Enterprise safety gives metadata-aware equality
and audit-safe logging defaults.

The [appendix](dr-0023-result-type-definition/appendix.md) holds the selection tree and the boundary
diagram. The core composition stays exception-transparent, and the safe API is the only capture
boundary.

## Alternatives Rejected

The record weighed three alternatives and adopted none.

| Option            | Assessment                    | Conclusion  |
| ----------------- | ----------------------------- | ----------- |
| Exceptions only   | Not composable, not typed     | Not adopted |
| Implicit capture  | Breaks algebraic transparency | Not adopted |
| Heavy schema libs | Excessive dependency cost     | Not adopted |

The record gives one reason for each table row: an exception-only design has a minimal API but is not
composable, not type-directed, and hard to audit and to test; an implicit capture is convenient but
breaks algebraic transparency and hides the error boundary; and a heavy schema library brings
validation strength at an excessive dependency cost.

Beyond the table it rejects two further options with their reasons:

- A typing union as the definition of Result: short annotations and convenient narrowing, but no
  constructor control and no disjoint-tag semantics, so it cannot serve as the algebraic definition.
- A short alias such as ok or err: concise call sites, but an implicit meaning in review, less
  searchability and a higher onboarding cost.

The selected form is the explicit Result core with the safe API and the safe encoder. It gives clear
boundaries, composability, safe observability and stable audit paths. It requires an explicit opt-in
to capture an exception, and schema validation stays at the boundary.

## Consequences and Boundary

The decision has three advantages:

- Composability: the algebraic laws hold in the core operations.
- Transparency: exception capture is explicit and reviewable.
- Operational safety: logging is safe by default and supports redaction.

It carries three risks:

| Risk               | Impact                          | Level  | Mitigation                             |
| ------------------ | ------------------------------- | ------ | -------------------------------------- |
| Misuse of Safe API | Boundary becomes implicit       | Medium | Document the boundary rules and review |
| Metadata misuse    | Overloaded or sensitive context | Medium | A redaction policy and size limits     |
| Error chain noise  | Overly large diagnostics        | Low    | A depth limit and a cycle guard        |

The record sets four acceptance conditions for the implementation:

1. Benchmarks for map, flat_map, fold, sequence and the attempt primitive meet the CI baseline.
2. Safe log encoding never raises and preserves the redaction behavior.
3. Property tests verify the metadata merge rules over Success and Failure mixes.
4. The functor and monad law checks pass for the core combinators.

The boundary of the record: it governs the Result algebra, the explicit error boundaries and the
observability semantics of [di-effect-core](../../packages/di-effect-core/README.md). User code and
plugins are outside it.

It sets no performance budget of its own. Targets are centralized in the
[benchmark guide](../guides/perf/benchmarks.md), and that guide does not name this record.

## Evidence and Revisit

The code owns the type:
[`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py) holds `Result`
with its combinators and `UnwrapError`, and
[`result/outcomes.py`](../../packages/di-effect-core/src/di_effect_core/result/outcomes.py) holds
`Success` and `Failure`. The safe boundary is
[`result/safe.py`](../../packages/di-effect-core/src/di_effect_core/result/safe.py), the log encoder
is [`serde/core.py`](../../packages/di-effect-core/src/di_effect_core/serde/core.py), and the log
projection is
[`result/logging.py`](../../packages/di-effect-core/src/di_effect_core/result/logging.py). The
convenience combinators and the inspectors named in the non-goals exist in
[`result/combinators.py`](../../packages/di-effect-core/src/di_effect_core/result/combinators.py) and
[`result/inspectors.py`](../../packages/di-effect-core/src/di_effect_core/result/inspectors.py).

The code stands against the decision as follows:

- The closed hierarchy holds at run time. A subclass created after the seal raises `TypeError`, and
  a bare `Result` raises `TypeError` as abstract.
- The core combinators do not capture. A probe mapped a raising function and the exception escaped.
- The metadata merge is right-biased. A `flat_map` whose returned Result carried a shared key kept
  the returned value, and an `or_else` did the same. Two Results that differ only in metadata differ
  in equality, and a `Result` hashes.
- `fold`, `unwrap` and `expect` behave as the record states: `unwrap` raises `UnwrapError`, which
  carries the halted Result.
- `error_chain` walks the cause chain with a cycle guard; a two-level chain reported both errors.
- The safe API captures by default and honors a filter. A probe decorated a division with a single
  exception type: it returned a `Failure` for the listed type and let an unlisted `TypeError` escape.
  `attempt`, `map_safe` and `flat_map_safe` behave the same way.
- The default capture set is not `Exception`. Checked on 2026-11-15,
  `DEFAULT_SAFE_EXCEPTIONS` in `result/safe.py` holds eight types: `ArithmeticError`,
  `AttributeError`, `KeyError`, `LookupError`, `OSError`, `RuntimeError`, `TypeError` and
  `ValueError`. An exception outside them, such as a bare `Exception` subclass, escapes unless the
  caller widens the filter.
- The error type is not bound at run time. `Result.failure` accepts a value that is not an
  `Exception` (probed with a string), and the generic parameter declares no bound. The rule that
  `E` is an `Exception` rests on [DR-0009](dr-0009-type-variable-management.md) and review.
- The capture boundary is wider than the safe API. `IO.from_callable` in `computation/io.py` and
  `BatchExecutor.execute_one` in `concurrency/asyncio.py` each capture the same default set and
  return a `Failure`. `HookEventBus.publish` in `events/bus/hooks.py` captures any `Exception` from
  the hook manager and returns a `Failure`, so a framework error can enter Result through that
  path.
- `sequence` fails fast: a Failure in the middle of three results returns that Failure.
- `to_log_dict` never raises. A probe gave it a failure whose error object raises on its own
  representation, and the call returned a dictionary.
- Result defines no boolean method, and the core defines no short alias.
- The four acceptance conditions are partly checked: the law tests exist, and CI runs no benchmark.
  `tests/benchmarks/` holds benchmarks for the cache, compilation, graph and resolution, none for
  map, flat_map, fold, sequence or the attempt primitive.

Related records: [DR-0001](dr-0001-immutability.md) for immutability,
[DR-0009](dr-0009-type-variable-management.md) for type variables,
[DR-0024](dr-0024-result-extensions.md) for the optional combinators,
[DR-0026](dr-0026-serialization-strategy.md) for the safe encoder and
[DR-0028](dr-0028-error-channel-policy.md) for the error channel. Rust Result and Haskell Either
are conceptual references, as is PEP 484.

Revisit if the exact Result API and the safe API cannot express a required error conversion without
implicit capture, a nested Result value, or a log encoder that raises.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record changed
as follows:

| Version | Date       | Class    | Change                                          |
| ------- | ---------- | -------- | ----------------------------------------------- |
| 4.9     | 2026-02-28 | Amended  | Doc maintenance: update Result import paths     |
| 4.8     | 2026-01-26 | Amended  | Centralize ADR budget targets in BENCHMARK_SPEC |
| 1.0     | 2026-01-21 | Accepted | Initial Result concept                          |

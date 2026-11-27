---
subject: di-effect:decision:dr-0033
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/exceptions/resolution/cycle.py
    - ../../packages/di-effect-core/src/di_effect_core/graph/core.py
decision_id: DR-0033
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-01-26
record_reviewed: 2026-11-15
---

# DR-0033: Dependency Cycle Policy

## Context

A dependency cycle creates a non-terminating resolution path and an unpredictable initialization
order. In an enterprise dependency-injection system, cycle handling must be deterministic, explicit
and observable.

An explicit lazy dependency can break a cycle safely when the dependency is truly optional at
construction time. The framework must distinguish a strong edge from a lazy edge to keep this
correct.

The record defines how a dependency cycle is detected and handled. It does not change the graph
export format. An error payload follows [DR-0007](dr-0007-exceptions-implementation.md) and
[DR-0028](dr-0028-error-channel-policy.md), and `DepKey` identity is defined in
[DR-0030](dr-0030-dependency-key-policy.md). A cycle is a framework error unless an explicit `Lazy`
edge breaks it.

The core question is how di-effect-core detects and handles a dependency cycle while allowing an
explicit lazy break.

Two invariants hold:

- Determinism: detection results are stable across runs.
- Explicit breaks: a cycle is allowed only when it is marked lazy.

The functional requirements are these:

- Detect a cycle during plan compilation or graph validation.
- Raise a framework error that carries the cycle path and the key metadata.
- Provide a `Lazy` dependency wrapper that breaks a cycle explicitly.
- Keep a guard against re-entrant lazy resolution.
- Emit observability hooks with cycle diagnostics.

Three assumptions hold: the dependency graph uses `DepKey` identity, the standard-library `graphlib`
provides deterministic cycle detection, and a lazy dependency is declared explicitly in a provider
signature or in a registration.

Three things are non-goals: automatic cycle resolution or a silent fallback, heuristic detection
based on runtime exceptions, and cycle handling that differs between synchronous and asynchronous
resolution.

The record sets no performance budget of its own. Targets are centralized in the
[benchmark guide](../guides/perf/benchmarks.md), and this record names which budgets apply.

The constraints are these:

- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. Every package
  manifest declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs
  the tests on the three interpreters.
- The graph uses the standard-library `graphlib`, with no backport wrapper.
- Dependency identity is a `DepKey` ([DR-0030](dr-0030-dependency-key-policy.md)), and a dependency
  cycle is a framework error ([DR-0028](dr-0028-error-channel-policy.md)).
- Cycle errors use the core exception types ([DR-0007](dr-0007-exceptions-implementation.md)), and
  graph structures are immutable ([DR-0001](dr-0001-immutability.md)).
- Simple value objects use `attrs.frozen`, never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the convention.
- Standard-library graph algorithms come first. `lazy-object-proxy` is the proxy behind `Lazy`, and
  no bespoke graph algorithm is written.
- The package manifest owns the dependency ranges and versions.

## Decision

A cycle over strong edges is an error. An explicit lazy edge may break a cycle, and the lazy path
carries a runtime guard.

The design guarantees the invariants as follows:

| Invariant       | How the design guarantees it                      |
| --------------- | ------------------------------------------------- |
| Determinism     | Detection through `graphlib` with stable ordering |
| Explicit breaks | Only a lazy edge may break a cycle                |

Each component maps to one structure:

| Component    | Data structure                                                   | Reason                     |
| ------------ | ---------------------------------------------------------------- | -------------------------- |
| Strong edge  | one `DepKey` depends on another `DepKey`                         | Required dependency        |
| Lazy edge    | a `DepKey` resolves through a `Lazy` wrapper (`runtime/lazy.py`) | Explicit cycle break       |
| Cycle error  | `DependencyCycleError` (`exceptions/resolution/cycle.py`)        | Structured diagnostics     |
| Cycle report | an ordered `DepKey` sequence                                     | Stable, ordered cycle path |

The rules for detection:

- Detection runs on the strong-edge graph only.
- A lazy edge is left out of cycle detection and is guarded at run time instead.
- If resolving a `Lazy` target re-enters a key that is already resolving, the code raises
  `DependencyCycleError` with the lazy marker set.

The guidance for a provider:

- A dependency needed at construction time stays a strong edge.
- A dependency needed only after construction is wrapped in `Lazy`.
- Any strong-edge cycle is a framework error.

The derivation is direct: determinism leads to detection over `graphlib`, and explicit breaks
lead to lazy edges only.

Cycle detection is core-only, and users opt into a lazy edge explicitly. That is the isolation
mechanism of the design.

## Alternatives Rejected

The record rejects two alternatives:

| Option                  | Assessment                 | Outcome     |
| ----------------------- | -------------------------- | ----------- |
| Allow cycles by default | Non-deterministic runtime  | Not adopted |
| Reject all cycles       | Blocks valid lazy patterns | Not adopted |

The rationale gives each reason. Allowing cycles by default is flexible for some patterns and
produces a non-deterministic initialization and hard-to-debug failures. Rejecting every cycle is
simple and safe and blocks the valid lazy patterns. Explicit lazy breaks give deterministic
behavior with an explicit opt-in, at the cost of the explicit declaration and the guard.

## Consequences and Boundary

The decision has two advantages:

- Deterministic failure: a cycle is detected early and reported with stable diagnostics.
- Explicit flexibility: a lazy edge allows a valid deferred dependency.

It carries two risks:

| Risk                  | Impact                | Level  | Mitigation                              |
| --------------------- | --------------------- | ------ | --------------------------------------- |
| Overuse of Lazy       | Hidden runtime cycles | Medium | The guard and documentation             |
| Cycle false positives | Blocked resolution    | Low    | Stable ordering and explicit lazy edges |

The record sets acceptance conditions for the implementation stage:

1. Cycle detection rejects a strong-edge cycle with stable path output.
1. The lazy guard detects a re-entrant resolution and raises `DependencyCycleError`.
1. Cycle diagnostics include the `DepKey` metadata and the entrypoint key.

The boundary of the record:

- It covers detection and handling, and it does not alter the graph export format.
- Detection is core-only, and users opt into a lazy edge.
- Automatic resolution and a silent fallback stay out. Both the synchronous and the asynchronous
  path raise `DependencyCycleError` for a strong cycle.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the targets.

## Evidence and Revisit

The code owns detection and the error. `DependencyGraph` in
[`graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py) projects the
strong edges only, calls `TopologicalSorter` from `graphlib` through the kernel in
`graph/kernel/graph.py`, and raises `DependencyCycleError` with the extracted cycle.
`DependencyCycleError` in
[`exceptions/resolution/cycle.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/resolution/cycle.py)
is an `Error` with the default code `DI-GRAPH-001` and a context carrying the cycle, the entrypoint,
the path, the registry version, the scope and the lazy flag. `Lazy` in
[`runtime/lazy.py`](../../packages/di-effect-core/src/di_effect_core/runtime/lazy.py) resolves on
first access, and the resolvers in `injector/resolution.py`,
`injector/resolve_ops/resolve.py` and `injector/services/asyncio/resolver.py` keep the resolution
stack and set that abort a re-entry.

Checked on 2026-11-15, the code stands against the decision as follows:

- A probe over a two-node cycle raises `DependencyCycleError` with the code `DI-GRAPH-001` and the
  message that names the path A, B, A, so the path and the ordered keys are there.
- A graph built only from lazy edges reports no cycle and sorts topologically, so lazy edges are out
  of detection as the record requires.
- An injector cycle built from two resolvers that each resolve the other raises
  `DependencyCycleError`.
- A lazy reference resolves, and when the target is already resolving the access raises
  `DependencyCycleError` whose message names a lazy cycle, so the lazy marker is set. A strong
  resolve that re-enters the same key raises the error too.
- Determinism comes from the sorted predecessor map in `graph/kernel/graph.py` and the
  `TopologicalSorter` order; the same graph yields the same cycle path on every run.
- The requirement to emit observability hooks with cycle diagnostics holds on the asynchronous path
  and not on the synchronous one. `DependencyCycleError` is in the async resolver's error tuple, so
  an async resolve of a cycle emits `di.resolve.error` whose payload carries the cycle text, the
  error type `DependencyCycleError` and the code `DI-GRAPH-001`. It is absent from the sync
  resolver's hook exception tuple, so the synchronous path emits no `di.resolve.error` for the same
  cycle, only its start events. Separately, the attribution differs: the async resolver raises on
  the requested key and its message lists the whole path A, B, A, while the sync resolver raises on
  the re-entered key after the stack push and a self re-entry lists A, A. Both raise
  `DependencyCycleError`; the record states the asymmetry as a difference between the ruling and
  the code.
- The acceptance items are covered in part. `tests/unit/di_effect_core/test_graph.py`,
  `tests/unit/di_effect_core/test_injector.py` and
  `tests/unit/di_effect_core/injector/test_asyncio.py` assert the error type for a strong cycle, the
  lazy resolution and the lazy guard. No test in those files reads the cycle context, the entrypoint
  or the `DepKey` metadata, so items 1 (stable path output) and 3 (diagnostics include the key
  metadata and the entrypoint key) are unproved as tests; the path is stable in a probe under four
  hash seeds, which is evidence but not a test.
  The record's original appendix held a `detect_cycles` prototype over `graphlib` that filtered lazy
  edges and returned a closed cycle list. That algorithm shape matches the kept kernel, but the code
  differs in names and location: projection happens in `DependencyGraph._strong_dependencies` and
  `graph/kernel/graph.py`, and the error is the typed `DependencyCycleError`. The prototype was
  dropped as a copy of the algorithm the kernel owns, and the diagrams moved to the
  [appendix](dr-0033-dependency-cycle-policy/appendix.md).

Related records: [DR-0001](dr-0001-immutability.md) for immutability,
[DR-0007](dr-0007-exceptions-implementation.md) for exceptions,
[DR-0008](dr-0008-backports-integration.md) for the retired runtime-backport boundary,
[DR-0028](dr-0028-error-channel-policy.md) for the error channel and
[DR-0030](dr-0030-dependency-key-policy.md) for dependency keys.

Revisit if a strong-edge cycle is admitted, if a lazy re-entry escapes its runtime guard, or if an
error loses the marked cycle path.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record changed
as follows:

| Version | Date       | Class    | Change          |
| ------- | ---------- | -------- | --------------- |
| 1.0     | 2026-01-26 | Accepted | Initial version |

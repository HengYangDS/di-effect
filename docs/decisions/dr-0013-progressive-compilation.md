---
subject: di-effect:decision:dr-0013
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/compiler/core.py
    - ../../packages/di-effect-core/src/di_effect_core/injector/plan_cache/core.py
decision_id: DR-0013
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-01-31
record_reviewed: 2026-11-15
---

# DR-0013: Progressive Execution Plan Compilation

## Context

Rebuilding execution plans for every request is costly. A progressive approach reuses stable
structures and rebuilds a plan only when registry or graph versions change.

The core question is how execution plans are updated incrementally while consistency holds. Two
invariants shape the answer:

- Consistency: a plan reflects the exact registry and graph version it was compiled from.
- Recoverability: an old plan can be retained and discarded safely.

The record requires seven properties: fast change detection; stable cache keys; low overhead on
high-frequency execution; cached signature and dependency analysis, to avoid repeated reflection;
deterministic plan normalization for unordered inputs; retention-aware invalidation aligned with
the scope version binding; and a stable topological order from the standard-library `graphlib`.

The record rests on three assumptions: registry and graph versions only increase; execution plans
are reused across many runs; and canonicalization yields hashable, stable tokens. It excludes three
things: just-in-time compilation, so no bytecode generation; a cross-process plan cache, because
caching is process-local; and heuristic invalidation by timestamp or probability. It sets no
performance budget of its own; the [benchmark guide](../guides/perf/benchmarks.md) holds the
targets.

The owners of the surrounding constraints are:

- Immutability and the plan canonicalization contract, including the canonical tokens of an
  execution plan: [DR-0001](dr-0001-immutability.md).
- Scope binding and its version alignment: [DR-0005](dr-0005-scope-abstraction.md).
- The optional global cache: [DR-0016](dr-0016-global-cache.md).
- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
  Typing comes from the standard library, and a backport needs
  [DR-0032](dr-0032-python-portability-boundary.md).
- Graph runtime: use the standard-library `graphlib`, and add no graphlib backport wrapper.
- Version ranges belong to the package manifests, and simple value objects use attrs, never
  dataclasses. [CONTRIBUTING.md](../../CONTRIBUTING.md) states the conventions.
- Dependency reuse: prefer the standard-library graph algorithms, and write no custom graph
  algorithm. Compatibility and dependency policy are referenced here, not duplicated.

## Decision

Versioned registry and graph identifiers drive incremental compilation and cache reuse. Six rules
follow:

- The compiler canonicalizes unordered inputs, such as maps and sets, into stable tokens before
  hashing.
- The dependency tokens of an `ExecutionPlan` are stable across backends and Python versions.
- Plan cache keys are process-local and the cache is not persisted. Cross-process stability is a
  non-goal.
- Signature and dependency analysis are cached per callable, and compilation reuses the cached
  metadata.
- The plan cache is per injector by default. A shared plan cache within one process is allowed
  when it is explicitly enabled, and sharing requires one maxsize across all injectors.
- An `ExecutionPlan` pre-splits its dependencies into `precompiled`, `lazy` and `dynamic` lists.
  Precompiled entries store the dependency keys and registrations, which avoids registry lookups on
  hot paths.

| Invariant      | How the design guarantees it                   |
| -------------- | ---------------------------------------------- |
| Consistency    | The plan stores its source version identifiers |
| Recoverability | Immutable versions allow safe rollback         |

Three rules guide selection: increment the version on any registry or graph change; reuse a plan
only when the versions match exactly; and use a shared plan cache only when the computation
definitions are stable across injectors, meaning the same callable. The derivation runs from the
invariants to the design: consistency ties plans to the registry and graph versions, and
performance reuses a cached plan when the versions match.

Only the compiler constructs plans, and user code consumes them through injector APIs. The
[appendix](dr-0013-progressive-compilation/appendix.md) holds the boundary diagram and three sketches.

## Alternatives Rejected

The record weighed two other forms and adopted neither:

| Option                 | In whose favor                         | Why it was rejected                             |
| ---------------------- | -------------------------------------- | ----------------------------------------------- |
| Content hashing        | Precise detection                      | Accurate but costly, with complex hashing rules |
| Timestamp-based checks | The record states nothing in its favor | Non-deterministic                               |

The selected form has low overhead and simple invalidation logic, and it requires disciplined
version increments.

## Consequences and Boundary

The decision has two advantages: it avoids unnecessary plan rebuilds, and its version checks are
deterministic. It carries two risks:

| Risk                     | Impact       | Level  | Mitigation                                |
| ------------------------ | ------------ | ------ | ----------------------------------------- |
| Frequent version changes | Cache misses | Medium | Document expected usage patterns          |
| Non-deterministic tokens | Cache churn  | Medium | Canonicalization rules and property tests |

The record sets three acceptance conditions, at the implementation stage: plan lookup, incremental
compile and full compile meet the targets on CI baselines; property tests verify deterministic token
generation; and the standard-library `TopologicalSorter` path is exercised.

The boundary of the record:

- It defines the incremental update rules for execution plans and does not alter execution
  semantics. It applies to [di-effect-core](../../packages/di-effect-core/README.md).
- Plan caching is process-local, and the cache is not persisted.
- Heuristic invalidation stays out; only version identity decides.

## Evidence and Revisit

The kept owners of these facts are:

- The compiler:
  [`compiler/core.py`](../../packages/di-effect-core/src/di_effect_core/compiler/core.py), which
  defines `ExecutionPlan` and `compile_execution_plan`.
- The plan cache:
  [`injector/plan_cache/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/plan_cache/core.py),
  an LRU cache keyed by a stable computation key.
- The cache key:
  [`injector/plan_ops/cache.py`](../../packages/di-effect-core/src/di_effect_core/injector/plan_ops/cache.py),
  which combines the callable, the registry and graph identity, and both versions.
- The topological order:
  [`graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py), which uses
  `graphlib.TopologicalSorter`.

Checked on 2026-11-15 against the lane source with Python 3.12.16, the code stands against the
decision as follows:

- Two compiles of one computation at one version give one plan id. A registration moves the version
  and the plan id changes with it.
- A plan carries the `precompiled`, `lazy` and `dynamic` tuples, and each precompiled entry holds
  the name, the resolved key and the registration.
- The plan cache is per injector by default. A shared cache refuses a second maxsize with
  `ContractError`, and the same maxsize returns the same cache.
- Signature analysis goes through `get_type_hints_cached` in
  [`typing/type_hints.py`](../../packages/di-effect-core/src/di_effect_core/typing/type_hints.py),
  which caches type hints per callable.
- `compile_execution_plan` sorts the computation's dependency items once per compile, and the plan
  fingerprint is a digest of a JSON payload with sorted keys.

Tests: [`test_compiler_core.py`](../../tests/unit/di_effect_core/compiler/test_compiler_core.py),
[`test_plan_cache_core.py`](../../tests/unit/di_effect_core/test_plan_cache_core.py) and
[`test_injector_plan_cache.py`](../../tests/unit/di_effect_core/test_injector_plan_cache.py).

Related records: [DR-0001](dr-0001-immutability.md) for immutability,
[DR-0016](dr-0016-global-cache.md) for the optional global cache and
[DR-0008](dr-0008-backports-integration.md) for the retired backport boundary.

Revisit if a registry or graph change reuses a stale plan, equivalent dependency sets hash
differently, or enabled shared caches require incompatible process-wide maxsize values.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record
changed as follows:

| Version | Date       | Class     | Change                                                       |
| ------- | ---------- | --------- | ------------------------------------------------------------ |
| 2.4     | 2026-01-31 | Clarified | Clarify plan cache key is process-local and not persisted    |
| 2.3     | 2026-01-31 | Amended   | Pre-split ExecutionPlan dependencies for hot-path resolution |
| 2.2     | 2026-01-27 | Amended   | Allow precomputed dependency keys and registrations in plans |
| 1.0     | 2026-01-21 | Accepted  | Initial versioned plan strategy                              |

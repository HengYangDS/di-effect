---
subject: di-effect:decision:dr-0010
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py
    - ../../packages/di-effect-core/src/di_effect_core/injector/services/asyncio/resolver.py
decision_id: DR-0010
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0010: Async Injector Architecture

## Context

I/O-bound workloads benefit from async resolution and execution. The framework must provide an
async path while preserving the synchronous API and its semantics.

The question is how the framework can support async dependency resolution and execution without
breaking synchronous semantics. Two invariants shape the answer:

- Semantic parity: the async and sync paths produce equivalent results.
- Explicit opt-in: async behavior must not be implicit in the sync path.

The record sets six functional requirements:

- Support async resolution and execution.
- Provide a compatibility path for sync dependencies.
- Avoid third-party event loop dependencies.
- Preserve a deterministic ordering of dependency resolution results.
- Let exceptions propagate unchanged unless an explicit Result-safe API captures them.
- Preserve the Result boundary rules when async functions return raw values.

It rests on three assumptions:

- Async is opt-in: users select `AsyncInjector` explicitly for async workloads.
- Asyncio baseline: the default asyncio event loop is available on the supported runtimes.
- Mixed providers: `AsyncInjector` can handle sync and async providers, the sync ones through
  `asyncio.to_thread`.

It excludes three things:

- Alternative event loops: no uvloop and no third-party loop dependency in the core.
- CPU-bound parallelism: `AsyncInjector` is not a CPU parallelism tool.
- Implicit async: the sync `Injector` does not auto-detect and does not switch to async.

The record sets no performance budget of its own; the
[benchmark guide](../guides/perf/benchmarks.md) holds the targets.

Other owners set the constraints:

- Runtime: asyncio only, with no alternative event loop.
- Sync offload: the standard library's `asyncio.to_thread` carries sync work inside async flows.
- Async context managers come from the standard-library `contextlib.asynccontextmanager`.
- Request scope uses the standard-library `contextvars`.
- Core type variables follow [DR-0009](dr-0009-type-variable-management.md).
- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Project standard: simple value objects use
  [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- Dependency versions: the package manifest owns the ranges.
- Dependency reuse: prefer the standard library and repo-owned helpers, and avoid custom event loop
  wrappers.
- Compatibility and dependency policy are referenced here, not duplicated.

## Decision

The framework provides `AsyncInjector` in
[`injector/variants/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py)
with gather-based concurrency. Sync dependencies run in a worker thread through the standard
library's `asyncio.to_thread`.

| Invariant       | How the design guarantees it                         |
| --------------- | ---------------------------------------------------- |
| Semantic parity | The async path mirrors the sync resolution semantics |
| Explicit opt-in | A separate `AsyncInjector` API                       |

Two rules guide the choice of path: use `AsyncInjector` for I/O-bound workloads, and use the sync
`Injector` for CPU-bound work or existing code.

The design follows from the invariants in two steps. Semantic parity has `AsyncInjector` mirror the
sync behavior. Compatibility uses asyncio, with `asyncio.to_thread` where sync providers need a
thread.

The selected form gains I/O parallelism without altering the sync semantics. It requires users to
integrate it with async-aware code. The async path is opt-in, and the sync path remains the
default. `AsyncInjector` is the only async entry point, and the sync `Injector` stays unchanged.

## Alternatives Rejected

The record weighed two other forms and adopted neither:

| Option                   | In its favor                           | Why it was rejected                  |
| ------------------------ | -------------------------------------- | ------------------------------------ |
| Sync only                | Simplicity                             | Insufficient for I/O-heavy workloads |
| A third-party event loop | The record states nothing in its favor | Added dependency and complexity      |

Sync-only work has poor I/O throughput on async workloads. The selected `AsyncInjector` gains I/O
parallelism without altering sync semantics, and its cost is that users must integrate it with
async-aware code.

## Consequences and Boundary

The decision has two advantages: async resolution improves the throughput of I/O-heavy paths, and
the sync path stays stable. It carries three risks:

| Risk                       | Impact                                | Level  | Mitigation                                         |
| -------------------------- | ------------------------------------- | ------ | -------------------------------------------------- |
| Context switching overhead | Lower gains for CPU work              | Medium | Document the suitable scenarios                    |
| Sync bridging drift        | Sync providers diverge in async flows | Medium | The canonical helper, plus parity tests            |
| Ordering ambiguity         | Non-deterministic resolution          | Medium | Preserve the gather order and stable plan ordering |

The boundary of the record:

- It defines the async execution path without changing synchronous semantics, and it applies to
  [di-effect-core](../../packages/di-effect-core/README.md).
- The sync injector remains the primary API, and the async path is optional and explicit.
- `AsyncInjector` is the only async entry point, and the sync injector does not auto-detect and
  does not switch to async.
- Where a sync provider runs inside an async flow, the repo-owned executor-backed helper bridges
  it.

## Evidence and Revisit

The code owns the types: `AsyncInjector` in
[`injector/variants/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py),
and `resolve_all` in
[`services/asyncio/resolver.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/asyncio/resolver.py).
Checked on 2026-11-15 with Python 3.12, and for the order, the cancellation and the sync bridge on
2026-12-01, the code stands against the decision as follows:

- `resolve_all` builds one task per dependency, in the one resolution order of
  `dependency_items`, sorted by parameter name, and maps the results back by position; a name that
  the caller overrides is not resolved and comes at the end of the result. The order does not
  depend on the hash seed.
- At the first failure `_gather` cancels the sibling tasks, waits for them, and raises the failure.
- A sync provider or class given to `register`, and a sync factory of `register_cached`, run in a
  worker thread through `asyncio.to_thread`, so a blocking sync provider does not block the loop.
- An async computation returns its Result. An exception raised inside it reaches the caller
  unchanged.
- A computation that returns a raw value raises `ContractError` on both paths, whether the
  callable is async or sync. The one exception is a `Computation` assembled by hand with an effect
  that returns a raw value: the sync path returns that value unchecked, and the async path raises
  `ContractError`.
- The async path wraps nothing and converts no exception: a Result built inside the coroutine
  passes through to the caller.
- `AsyncInjector` enters its scopes through `contextlib.asynccontextmanager` in
  [`services/asyncio/scopes.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/asyncio/scopes.py).
- No core module imports uvloop. uvloop reaches the lockfile through the airflow and the prefect
  extras of the orchestration package, through `apache-airflow-core` and `prefect`, through
  `fastapi` and its `fastapi-cli`, and through `uvicorn` with the `standard` extra, which lists
  uvloop. No package manifest declares a core dependency on it.
- Result-safe helpers exist in
  [`result/safe.py`](../../packages/di-effect-core/src/di_effect_core/result/safe.py), where
  `attempt` and `safe` capture an exception into a Result.

The original record's appendix carried a sketch that declared its own registry and converted a raw
return value into `Result.success`. The kept code does neither, so the sketch was dropped.
[DR-0008](dr-0008-backports-integration.md) remains historical context for the retired runtime
backport paths.

Tests exercise both paths: [`test_asyncio.py`](../../tests/unit/di_effect_core/injector/test_asyncio.py),
[`test_async_flow.py`](../../tests/integration/di_effect_core/test_async_flow.py) and
[`test_scope_asyncio.py`](../../tests/unit/di_effect_core/test_scope_asyncio.py).

Related records: [DR-0008](dr-0008-backports-integration.md) for the retired runtime-backport
boundary, [DR-0012](dr-0012-thread-safety.md) for the thread safety strategy and
[DR-0013](dr-0013-progressive-compilation.md) for progressive compilation.

Revisit if the synchronous-provider bridge blocks the event loop or async resolution loses
deterministic gather ordering, cancellation, or Scope-version parity.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record
changed as follows:

| Version | Date       | Class    | Change                                                                     |
| ------- | ---------- | -------- | -------------------------------------------------------------------------- |
| 2.4     | 2026-12-01 | Amended  | `asyncio.to_thread` bridges sync providers; exceptions propagate unchanged |
| 2.3     | 2026-02-28 | Amended  | Doc maintenance: update Result import paths                                |
| 2.2     | 2026-01-26 | Amended  | Rename the dependency node ids to providers in the diagram                 |
| 1.0     | 2026-01-21 | Accepted | Initial async direction                                                    |

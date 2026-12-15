---
Status: stable
Date: 2026-05-14
subject: di-effect:architecture:lifecycle-and-diagnostics
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Lifecycle and Diagnostics

This page follows an injector from configuration to shutdown and names the module that owns each
stage and each diagnostic signal. All paths are under `packages/di-effect-core/src/di_effect_core`
unless a package is named.

The decision records behind these stages are [DR-0005](../decisions/dr-0005-scope-abstraction.md)
for scopes, [DR-0010](../decisions/dr-0010-async-processing.md) for the async injector,
[DR-0012](../decisions/dr-0012-thread-safety.md) for thread safety,
[DR-0013](../decisions/dr-0013-progressive-compilation.md) for plan compilation,
[DR-0016](../decisions/dr-0016-global-cache.md) for the global cache,
[DR-0027](../decisions/dr-0027-hook-contracts.md) for hooks and events,
[DR-0011](../decisions/dr-0011-observability-strategy.md) and
[DR-0015](../decisions/dr-0015-opentelemetry.md) for observability, and
[DR-0036](../decisions/dr-0036-resource-limits-placement.md) for resource limits.

## Runtime Lifecycle

| Stage     | Owner                                                                                                                                                                                                                                                                                                                                                                                 | Notes                                                                                                                                                |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Configure | [`injector/config.py`](../../packages/di-effect-core/src/di_effect_core/injector/config.py)                                                                                                                                                                                                                                                                                           | `DIConfig`: compilation and plan-cache settings, the global cache switch, the map-backend mode and `ResourceLimits`                                  |
| Register  | [`injector/services/sync/registration.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/sync/registration.py), [`injector/services/asyncio/registration.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/asyncio/registration.py)                                                                                                        | Stores a factory under a key with a scope, moves the registry version and adds the graph edges read from the factory's parameters                    |
| Compile   | [`compiler/core.py`](../../packages/di-effect-core/src/di_effect_core/compiler/core.py), [`injector/plan_ops/compile.py`](../../packages/di-effect-core/src/di_effect_core/injector/plan_ops/compile.py)                                                                                                                                                                              | Builds an `ExecutionPlan` that records the registry and graph versions, and emits `di.plan.compile`                                                  |
| Resolve   | [`injector/resolve_ops/resolve.py`](../../packages/di-effect-core/src/di_effect_core/injector/resolve_ops/resolve.py), [`injector/services/sync/resolver.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/sync/resolver.py), [`injector/services/asyncio/resolver.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/asyncio/resolver.py) | Resolves a key through its scope; a `Lazy` dependency resolves on first access                                                                       |
| Execute   | [`injector/plan_ops/execute.py`](../../packages/di-effect-core/src/di_effect_core/injector/plan_ops/execute.py), [`injector/plan_ops/run.py`](../../packages/di-effect-core/src/di_effect_core/injector/plan_ops/run.py)                                                                                                                                                              | Runs the computation with its resolved context and returns its `Result`                                                                              |
| Scope     | [`scope/manager.py`](../../packages/di-effect-core/src/di_effect_core/scope/manager.py), [`scope/context.py`](../../packages/di-effect-core/src/di_effect_core/scope/context.py), [`injector/scopes.py`](../../packages/di-effect-core/src/di_effect_core/injector/scopes.py)                                                                                                         | Singleton cache, request and session contexts, and disposal when a request or session scope exits                                                    |
| Shutdown  | [`injector/services/sync/scopes.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/sync/scopes.py)                                                                                                                                                                                                                                                               | `shutdown()` calls `__pre_destroy__` on each singleton instance that has it, then releases the scope manager; a later resolve raises `ContractError` |

## Compilation Optimization And Caching

- `Injector.compile_spec(computation)` returns an `ExecutionPlan`, and `Injector.run_plan(plan)`
  executes one.
- `ExecutionPlan.is_compatible()` and `ExecutionPlan.compatibility_report()` compare the versions a
  plan was compiled under with the current registry and graph versions.
- The plan cache lives in
  [`injector/plan_cache/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/plan_cache/core.py),
  and it is per injector unless `DIConfig(share_plan_cache=True)`.

`Injector` has these methods for the plan cache and for diagnostics:

| Method                         | Returns                                                                                                                                   |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `plan_cache_stats()`           | A `PlanCacheStats` object: hits, misses, evictions, size and maximum size                                                                 |
| `plan_cache_entries()`         | A list with one dictionary per cached plan                                                                                                |
| `plan_cache_snapshot()`        | A dictionary with the policy, the auto-prune flag, the statistics and the plans                                                           |
| `plan_cache_prune(strict=...)` | A dictionary with the number of plans removed and remaining, the mode and the plan ids                                                    |
| `plan_cache_clear()`           | Nothing; the cache is empty afterwards                                                                                                    |
| `diagnostics()`                | A dictionary with the configuration, the graph and its edges, both versions, the registered keys, the unresolved edges and the plan cache |

`AsyncInjector` has `plan_cache_prune`, `plan_cache_snapshot` and `diagnostics` of these, and no
`compile_spec` or `run_plan`.

## Scope Model

[`registry/scope.py`](../../packages/di-effect-core/src/di_effect_core/registry/scope.py) declares
the scopes and
[`scope/manager.py`](../../packages/di-effect-core/src/di_effect_core/scope/manager.py) applies
them.

| Scope             | Meaning                                                                                            |
| ----------------- | -------------------------------------------------------------------------------------------------- |
| `Scope.SINGLETON` | One instance per injector; the default of `register`                                               |
| `Scope.TRANSIENT` | A new instance for every resolution                                                                |
| `Scope.REQUEST`   | One instance inside one `injector.scope()` block; a resolve outside one raises `InvalidScopeError` |
| `Scope.SESSION`   | One instance inside one `injector.session_scope()` block                                           |
| `Scope.TENANT`    | An alias of `Scope.SESSION`                                                                        |

A provider declares a teardown by its form: a generator function, or a function decorated with
`contextlib.contextmanager`, yields the instance, and its code after `yield` is the teardown. A
request or session scope runs the teardowns of the instances created in it when it ends, and the
singleton cache when `shutdown` releases it or the registry version changes: each once, the last
created first
([`scope/runtime/teardown.py`](../../packages/di-effect-core/src/di_effect_core/scope/runtime/teardown.py)).
A failing teardown does not stop the others; one failure is raised as itself and several as one
`ExceptionGroup`. A `BaseException` that a teardown raises, such as `KeyboardInterrupt`, leaves as
itself once the others have run, and the other exceptions follow it in its context chain, which ends
at the exception the caller was handling, left as it was. A version change closes the scopes it
retired by the same rule, when its outermost transition ends. A scope never closes a value bound to
it or an instance whose provider declares no teardown, and a transient provider cannot declare one.

`ThreadSafeInjector.session_scope()` yields a token, and a worker thread joins that session with
`ThreadSafeInjector.bind_session(token)`
([`injector/variants/threading.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py)).
`AsyncInjector.scope()` and `session_scope()` are async context managers
([`injector/variants/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py)).

## Diagnostics Routing

| Signal             | Source                                                                                                                                                                                                                |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Framework errors   | [`exceptions/base.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/base.py) and the modules under `exceptions/`                                                                                       |
| Validation reports | [`diagnostics/validation.py`](../../packages/di-effect-core/src/di_effect_core/diagnostics/validation.py) and [`diagnostics/checks.py`](../../packages/di-effect-core/src/di_effect_core/diagnostics/checks.py)       |
| Event envelopes    | [`events/envelope.py`](../../packages/di-effect-core/src/di_effect_core/events/envelope.py) and [`events/payloads.py`](../../packages/di-effect-core/src/di_effect_core/events/payloads.py)                           |
| Hook dispatch      | [`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py)                                                                                                                                     |
| Resolution metrics | [`injector/resolution_metrics.py`](../../packages/di-effect-core/src/di_effect_core/injector/resolution_metrics.py) and [`injector/metrics.py`](../../packages/di-effect-core/src/di_effect_core/injector/metrics.py) |
| Structured logging | [`di_effect_observability/plugins/logging.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/logging.py)                                                                                 |
| Metrics            | [`di_effect_observability/plugins/metrics.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/metrics.py)                                                                                 |
| OpenTelemetry      | [`di_effect_observability/plugins/opentelemetry.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py)                                                                     |

The three plugins are in the `di-effect-observability` package and receive the events through the
hook manager.

## Event Bus and Clock

`di-effect-core` states event publication and time as two protocols that a caller can inject.

| Name           | Module                                                                                                    | What it does                                                                                                                 |
| -------------- | --------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `EventBus`     | [`events/bus/protocol.py`](../../packages/di-effect-core/src/di_effect_core/events/bus/protocol.py)       | The protocol: `publish(event)` takes an `EventEnvelope` and returns it, or the exception, in a `Result`                      |
| `NoopEventBus` | [`events/bus/noop.py`](../../packages/di-effect-core/src/di_effect_core/events/bus/noop.py)               | Returns the envelope as a success and passes it on to nothing                                                                |
| `HookEventBus` | [`events/bus/hooks.py`](../../packages/di-effect-core/src/di_effect_core/events/bus/hooks.py)             | Passes the envelope to `HookManager.emit_event`, which contains what a handler raises, and returns the envelope as a success |
| `Clock`        | [`runtime/clock/protocol.py`](../../packages/di-effect-core/src/di_effect_core/runtime/clock/protocol.py) | The protocol: `timestamp()`, `monotonic()` and `utc_now()`                                                                   |
| `SystemClock`  | [`runtime/clock/system.py`](../../packages/di-effect-core/src/di_effect_core/runtime/clock/system.py)     | Reads the time of the process; `system_clock()` returns the one shared instance                                              |
| `FrozenClock`  | [`runtime/clock/frozen.py`](../../packages/di-effect-core/src/di_effect_core/runtime/clock/frozen.py)     | Returns the wall time and the monotonic time it was built with, so that a test gets stable timestamps                        |

The bus is the boundary inside one process at which code states that an event happened. What is made
of the event afterwards (a log line, a metric, a trace, a lineage record) is the work of whatever
receives the envelope. The three bus modules hold the `publish` method and its failure channel and
nothing else: no queue, no stored event, no retention or retry rule, no telemetry export and no
lineage payload. They decide nothing about an event either: `publish` takes every envelope it is
given. Telemetry export is in the plugins named above, and the OpenLineage events are built in
`di-effect-governance`.

Both protocols are extension points, not the path the packages use. The injector emits its events
through the hook manager, and no package module imports `events/bus`; its only importer is
`tests/unit/di_effect_core/test_event_bus.py`. Two package modules outside `runtime/clock` use the
clock: `build_event` in `events/envelope.py` takes the timestamp of an envelope from
`system_clock()` unless the caller passes one, and `run_registry` in `di-effect-cli` accepts a
`Clock`. The other modules that need the time read it from the standard library.

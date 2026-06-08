---
Status: stable
Date: 2026-05-14
---

# Lifecycle and Diagnostics

- **Last Updated**: 2026-05-14
- **Status**: Active
- **Reference map**: [Architecture](README.md)

This document maps runtime lifecycle and diagnostic ownership. It is a current-state guide over the
source, not a historical performance plan.

## Authority Trace

This lifecycle map is derived from [ADR-010](../decisions/adr/accepted/adr-010-async-processing.md),
[ADR-011](../decisions/adr/accepted/adr-011-observability-strategy.md),
[ADR-012](../decisions/adr/accepted/adr-012-thread-safety.md),
[ADR-013](../decisions/adr/accepted/adr-013-progressive-compilation.md),
[ADR-015](../decisions/adr/accepted/adr-015-opentelemetry.md),
[ADR-016](../decisions/adr/accepted/adr-016-global-cache.md),
[ADR-027](../decisions/adr/accepted/adr-027-hook-contracts.md),
[ADR-036](../decisions/adr/accepted/adr-036-resource-limits-placement.md), and the injector, scope,
diagnostics, hooks, and observability source modules linked below.

## Runtime Lifecycle

| Stage     | Owner                                                                                                                                                                                                                                                                          | Notes                                                                                                                |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------- |
| Configure | [`injector/config.py`](../../packages/di-effect-core/src/di_effect_core/injector/config.py)                                                                                                                                                                                    | Resource limits, cache settings, map-backend mode, and plan-cache policy                                             |
| Register  | [`injector/services/sync/registration.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/sync/registration.py), [`injector/services/asyncio/registration.py`](../../packages/di-effect-core/src/di_effect_core/injector/services/asyncio/registration.py) | Registers factories and aliases with scopes; records registration metadata and inferred or explicit dependency edges |
| Compile   | [`compiler/core.py`](../../packages/di-effect-core/src/di_effect_core/compiler/core.py), [`injector/plan_ops/compile.py`](../../packages/di-effect-core/src/di_effect_core/injector/plan_ops/compile.py)                                                                       | Builds `ExecutionPlan` values with registry and graph snapshots                                                      |
| Resolve   | [`injector/resolve_ops/`](../../packages/di-effect-core/src/di_effect_core/injector/resolve_ops), [`injector/services/*/resolver.py`](../../packages/di-effect-core/src/di_effect_core/injector/services)                                                                      | Resolves concrete, lazy, scoped, cached, and overridden dependencies                                                 |
| Execute   | [`injector/plan_ops/execute.py`](../../packages/di-effect-core/src/di_effect_core/injector/plan_ops/execute.py), [`injector/plan_ops/run.py`](../../packages/di-effect-core/src/di_effect_core/injector/plan_ops/run.py)                                                       | Runs computations and returns `Result`                                                                               |
| Scope     | [`scope/`](../../packages/di-effect-core/src/di_effect_core/scope), [`injector/scopes.py`](../../packages/di-effect-core/src/di_effect_core/injector/scopes.py)                                                                                                                | Owns request/session contexts, singleton handling, cleanup, and scope stats                                          |
| Shutdown  | [`injector/variants/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py), [`scope/runtime/cleanup.py`](../../packages/di-effect-core/src/di_effect_core/scope/runtime/cleanup.py)                                                             | Invokes cleanup for managed scope instances and singleton lifecycle hooks                                            |

## Compilation Optimization And Caching

Compilation is owned by the compiler and injector plan operations:

- `Injector.compile_spec()` delegates to the executor compile path.
- `Injector.run_plan()` executes a compiled `ExecutionPlan`.
- `ExecutionPlan.is_compatible()` and `ExecutionPlan.compatibility_report()` compare plan snapshots
  against current registry and graph versions.
- Plan-cache behavior lives under [`injector/plan_cache/`][implementation-plan-cache].

Current diagnostic surfaces on `Injector`:

| Method                         | Meaning                                  |
| ------------------------------ | ---------------------------------------- |
| `plan_cache_stats()`           | Plan-cache counters and capacity details |
| `plan_cache_entries()`         | Current cache entries                    |
| `plan_cache_snapshot()`        | JSON-safe cache snapshot                 |
| `plan_cache_prune(strict=...)` | Cache pruning according to policy        |
| `plan_cache_clear()`           | Cache reset                              |
| `diagnostics()`                | Combined plan-cache diagnostic snapshot  |

Do not describe speedup targets in this file unless the benchmark guide and implementation evidence
are updated first.

## Scope Model

| Scope             | Owner                                                                                                                                                                              | Meaning                                         |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| `Scope.SINGLETON` | [`registry/scope.py`](../../packages/di-effect-core/src/di_effect_core/registry/scope.py), [`scope/manager.py`](../../packages/di-effect-core/src/di_effect_core/scope/manager.py) | Reused instance under injector scope management |
| `Scope.TRANSIENT` | Same                                                                                                                                                                               | New instance per resolution                     |
| `Scope.REQUEST`   | Same                                                                                                                                                                               | Request-context-bound instance                  |
| `Scope.SESSION`   | Same                                                                                                                                                                               | Session-context-bound instance                  |
| `Scope.TENANT`    | Same                                                                                                                                                                               | Alias of `SESSION` in the current enum          |

Threaded session sharing belongs to
[`ThreadSafeInjector.bind_session()`][implementation-threading-implementation]. Async scope behavior
belongs to [`AsyncInjector`][implementation-asyncio-implementation].

## Diagnostics Routing

| Signal             | Source                                                                                                                                                                                                          |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Framework errors   | [`exceptions/`](../../packages/di-effect-core/src/di_effect_core/exceptions)                                                                                                                                    |
| Validation reports | [`diagnostics/validation.py`](../../packages/di-effect-core/src/di_effect_core/diagnostics/validation.py) and [`diagnostics/checks.py`](../../packages/di-effect-core/src/di_effect_core/diagnostics/checks.py) |
| Event envelopes    | [`events/envelope.py`](../../packages/di-effect-core/src/di_effect_core/events/envelope.py) and [`events/payloads.py`](../../packages/di-effect-core/src/di_effect_core/events/payloads.py)                     |
| Hook dispatch      | [`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py)                                                                                                                               |
| Structured logging | [`di_effect_observability/plugins/logging.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/logging.py)                                                                           |
| Metrics            | [`di_effect_observability/plugins/metrics.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/metrics.py)                                                                           |
| OpenTelemetry      | [`di_effect_observability/plugins/opentelemetry.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py)                                                               |

Hook handlers are plugin/adapter boundaries. They should enrich diagnostics without turning
extension plugins into alternate runtime authorities.

## Checks

Use focused checks when changing this corpus:

```sh
./di-effect docs check fast docs/architecture
./di-effect repo check governance agent-directives
```

Use package, benchmark, or integration checks only when the implementation itself changes.

[implementation-asyncio-implementation]: ../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py
[implementation-plan-cache]: ../../packages/di-effect-core/src/di_effect_core/injector/plan_cache
[implementation-threading-implementation]: ../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py

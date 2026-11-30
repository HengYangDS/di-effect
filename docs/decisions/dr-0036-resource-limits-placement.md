---
subject: di-effect:decision:dr-0036
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/constants.py
    - ../../packages/di-effect-core/src/di_effect_core/injector/config.py
decision_id: DR-0036
decision_status: accepted
owner: architecture-committee
date: 2026-02-19
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0036: Resource Limits and Safety Boundaries Placement

## Context

When the record was written the ecosystem followed a five-tier architecture
([DR-0020](dr-0020-enterprise-architecture.md), which has selected a layout by host roles since
2026-05-22):
the runtime boundary with the Python 3.12 standard library and the backend selection, the core as
the dependency injection kernel, the stdlib with optional config, serde and logging utilities, the
extensions with the specialized packages, and the ecosystem with third-party plugins. For the
extensions the record named perf, observability, data and orchestration.

Enterprise enhancement work raised the question of whether resource limits and safety boundaries
belong in the core or in an extension package. Two views are legitimate:

- Core safety: basic resource limits, such as a maximum resolution depth and timeouts, prevent
  denial of service and belong in the core.
- Extension pattern: resilience patterns, such as a circuit breaker, retry and a bulkhead, are
  operational concerns and belong in an extension.

The question the record answers is which safety mechanism belongs in
[`di-effect-core`](../../packages/di-effect-core/README.md), in the optional runtime extension
surfaces ([`di-effect-stdlib`](../../packages/di-effect-stdlib/README.md) and
[`di-effect-adapters`](../../packages/di-effect-adapters/README.md)), or in
[`di-effect-observability`](../../packages/di-effect-observability/README.md) for monitoring. The
record settles the placement for good.

Four invariants bound the answer:

- Core independence: the core operates without a mandatory extension dependency
  ([DR-0020](dr-0020-enterprise-architecture.md)).
- Defense in depth: the core protects itself against pathological input, such as unbounded recursion
  or memory exhaustion.
- Extension autonomy: an extension evolves on its own semantics; every package ships on one
  release train.
- No duplication: each capability has exactly one canonical implementation.

Each tier has a required content:

- The core package must include denial-of-service prevention (depth limits and graph size limits),
  contract validation (version checks and type safety), and the resource exceptions for a limit
  violation.
- The optional runtime surfaces must include provider-specific or opt-in runtime helpers, such as a
  Redis-backed cache and joblib-backed parallelism, the integration with the optional runtime
  libraries joblib and redis, and the deployment-specific performance layers that do not belong in
  the core kernel.
- The observability package must include metrics collection through Prometheus and OpenTelemetry,
  structured logging through structlog, and resource monitoring through psutil.

It rests on three assumptions:

- The core depends on `attrs`, `packaging`, `pyrsistent`, `pluggy`, `lazy-object-proxy` and
  `cachetools`.
- The packages depend downward only: the import contract `product-layers` in
  [`import-linter.toml`](../../.config/checks/import-linter/import-linter.toml) orders them in
  layers, and a package imports only the layers below it.
- A user installs the optional runtime extras explicitly, for example the `parallel` extra of stdlib
  and the `redis` extra of adapters.

Four non-goals follow: no reintroduction of a standalone performance package, no move of a
provider-specific cache into the core, no new abstraction for a unified safety layer, and no
deprecation or removal of an existing extension feature.

Other owners set the constraints, and this record refers to them without restating them:

- Core independence: the core carries no mandatory extension
  ([DR-0020](dr-0020-enterprise-architecture.md)).
- Dependency policy: the core may carry curated dependencies, and zero dependencies is not a goal
  ([DR-0020](dr-0020-enterprise-architecture.md)).
- Hook-based extensibility: an extension integrates through hooks
  ([DR-0011](dr-0011-observability-strategy.md), [DR-0027](dr-0027-hook-contracts.md)).
- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Single source of truth: the current package boundaries belong to
  [`packages/README.md`](../../packages/README.md) and the package manifests. This record keeps the
  rationale for where the resource limits sit.

## Decision

The record selects this approach: resource limits and contract validation stay in the core. The
core holds no resilience pattern, such as a retry, a timeout wrapper, a circuit breaker or a
bulkhead, until a consumer needs one. A pattern joins the package of its first consumer, as the HTTP
source of `di-effect-data` keeps its own retry; one that a second package needs is placed by its own
design, under the placement criteria below.

The record's responsibility matrix names one owner per tier for each category:

| Category                     | Core                                                                                                                                                   | Optional runtime extensions (stdlib, adapters)                                                         | Observability                                                     |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------- |
| Denial-of-service prevention | Yes: the depth limit in `injector/`, the graph size limit in `graph/`, the singleton bound in `scope/`                                                 | No                                                                                                     | Monitoring only                                                   |
| Contract validation          | Yes: version checks, type validation, cycle detection                                                                                                  | No                                                                                                     | No                                                                |
| Resource limits              | Yes: the three limits of `constants.py`, configured in `injector/config.py`                                                                            | Yes: Redis cache activation policy in `cache/redis.py`, joblib backend limits in `runtime/parallel.py` | Yes: resource monitoring through psutil in `runtime/resources.py` |
| Resilience patterns          | No: a pattern joins the package of its first consumer                                                                                                  | None today; a shared pattern is placed by its own design                                               | No                                                                |
| Performance                  | Yes: in-process caching, lazy evaluation, effect fusion                                                                                                | Yes: Redis caching, hybrid cache, parallel execution                                                   | No                                                                |
| Metrics and tracing          | Yes: basic hooks ([DR-0027](dr-0027-hook-contracts.md)), audit metadata on [`Result`](../../packages/di-effect-core/src/di_effect_core/result/base.py) | No                                                                                                     | Yes: Prometheus metrics, OpenTelemetry spans, structured logging  |
| Exceptions                   | Yes: `ContractError`; the resolution errors of `exceptions/resolution/`; `ResourceLimitError` and its three limit errors in `exceptions/runtime/`      | No canonical extension-only exception hierarchy                                                        | No                                                                |

The core holds three limit constants in
[`constants.py`](../../packages/di-effect-core/src/di_effect_core/constants.py):

| Constant                    | Value  | Reason and enforcement                                                                  |
| --------------------------- | ------ | --------------------------------------------------------------------------------------- |
| `MAX_RESOLUTION_DEPTH`      | 100    | Prevents unbounded recursion in dependency resolution                                   |
| `MAX_DEPENDENCY_GRAPH_SIZE` | 10_000 | Prevents memory exhaustion from a pathological graph                                    |
| `MAX_SINGLETON_CACHE_SIZE`  | 10_000 | Enforced by the singleton check of the scope operations, against unbounded cache growth |

Each limit is checked in one place:
[`injector/resolution.py`](../../packages/di-effect-core/src/di_effect_core/injector/resolution.py)
for the depth, [`graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py)
for the graph size, and
[`scope/sync_ops.py`](../../packages/di-effect-core/src/di_effect_core/scope/sync_ops.py) for the
singleton cache, whose check the asynchronous scope operations call as well.

A limit is configurable per injector. `DIConfig.limits` holds a `ResourceLimits` object with
`max_resolution_depth`, `max_graph_size` and `max_singletons`. Setting a limit to `None` disables
its enforcement, and a limit that is not overridden keeps the constant above. The core holds no
timeout limit: a caller who needs a deadline uses `asyncio.timeout`, and a resolve deadline joins
with the consumer that needs it. The object lives in
[`injector/config.py`](../../packages/di-effect-core/src/di_effect_core/injector/config.py).

The resource exceptions live in `exceptions/runtime/`. The public `ResourceLimitError`, in
[`exceptions/runtime/limit.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/runtime/limit.py),
is their base and derives from `Error`. `ResolutionDepthExceededError` reports a depth over
`MAX_RESOLUTION_DEPTH`, `GraphSizeExceededError` a graph over `MAX_DEPENDENCY_GRAPH_SIZE`, and
`CacheSizeExceededError` a singleton cache over `MAX_SINGLETON_CACHE_SIZE`.

The core holds the in-process cache helpers in
[`runtime/cache.py`](../../packages/di-effect-core/src/di_effect_core/runtime/cache.py) and the
event-loop resources in
[`concurrency/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py),
and no resilience pattern. The optional surfaces are
[`di_effect_stdlib/runtime/parallel.py`](../../packages/di-effect-stdlib/src/di_effect_stdlib/runtime/parallel.py)
for joblib-backed parallel helpers and
[`di_effect_adapters/cache/redis.py`](../../packages/di-effect-adapters/src/di_effect_adapters/cache/redis.py)
for the Redis cache, the hybrid cache and the snapshot helpers.

The observability entry points are
[`plugins/metrics.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/metrics.py)
for Prometheus metrics,
[`plugins/opentelemetry.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py)
for OpenTelemetry tracing,
[`plugins/logging.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/logging.py)
for structured logging through structlog, and
[`runtime/resources.py`](../../packages/di-effect-observability/src/di_effect_observability/runtime/resources.py)
for psutil resource monitoring.

The record gave four reasons for keeping the resource limits in the core:

- Defense in depth: the core must protect itself against denial of service without requiring an
  extension.
- Fail-safe defaults: the limits are enforced by default, and an injector opts out explicitly by
  setting a limit to `None` in `DIConfig.limits`.
- Zero coordination: the limits prevent pathological behavior on their own, with no extension
  installed.
- Exception taxonomy: a resource-limit exception is a framework `Error` of its own family,
  `ResourceLimitError`, not an operational failure.

Three reasons keep resilience patterns out of the core:

- Operational concerns: circuit breakers and retry policies are deployment-specific, not
  framework-level.
- External dependencies: resilience often integrates with an external system, such as Redis or
  monitoring.
- User choice: not every deployment needs a circuit breaker, so the patterns are optional by design.

It gave three reasons for keeping observability separate:

- Different stakeholders: metrics and tracing serve an operations team, not framework internals.
- Heavy dependencies: Prometheus, OpenTelemetry and structlog are large dependencies.
- Hook-based integration: observability consumes the core hooks and changes no core behavior.

Four lists of criteria place a new feature. The record does not say whether one criterion of a
list suffices or all are needed.

Add a feature to [`di-effect-core`](../../packages/di-effect-core/README.md) when the feature:

- Prevents denial of service or pathological input.
- Validates a framework contract: types, versions or cycles.
- Has no operational dependency, that is, no external service.
- Must work in every deployment by default.

The record's examples are `MAX_RESOLUTION_DEPTH`, which prevents a stack overflow, cycle
detection, which validates graph invariants, and type validation, which enforces contracts.

Between the core and an optional runtime extension, add a feature to the core when the feature:

- Is provider-neutral and semantically part of runtime safety.
- Can stay dependency-light and broadly useful.
- Must take part directly in an injector or runtime guarantee.

Add it to [`di-effect-stdlib`](../../packages/di-effect-stdlib/README.md) or
[`di-effect-adapters`](../../packages/di-effect-adapters/README.md) when the feature:

- Handles an operational failure, such as a network timeout or a degraded service.
- Requires an external dependency, such as Redis or joblib.
- Is deployment-specific, so that not every user needs it.
- Focuses on performance optimization.

The record's examples are a circuit breaker, which handles a remote service failure, a retry with
backoff, for operational resilience, and Redis caching, a performance optimization.

Add a feature to [`di-effect-observability`](../../packages/di-effect-observability/README.md) when
the feature:

- Collects metrics or traces for monitoring.
- Integrates with an external observability stack.
- Consumes the core hooks without modifying behavior.

The record's examples are Prometheus metrics for monitoring, OpenTelemetry spans for distributed
tracing, and resource monitoring through psutil.

The record derives each placement from the invariants. Core independence with denial-of-service
prevention puts the resource limits in the core, operational concerns put a resilience pattern with
its first consumer, and hook-based extensibility with monitoring keeps observability separate.

The core enforces basic safety without depending on an extension, and observability adds
monitoring through hooks.

## Alternatives Rejected

The record weighed four options:

| Option                                         | Assessment                                         | Conclusion  |
| ---------------------------------------------- | -------------------------------------------------- | ----------- |
| Move all safety to core                        | Heavy dependencies, violates core independence     | Not adopted |
| Move all safety to optional runtime extensions | Core vulnerable to DoS attacks                     | Not adopted |
| Create unified safety package                  | Unnecessary abstraction, complicates versioning    | Not adopted |
| Status quo with clarification                  | Preserves existing boundaries, documents rationale | Adopted     |

The assessment column is the whole reason the record gives for the three rejected options.

## Consequences and Boundary

The record names four advantages:

- Clear boundaries: each package has well-defined responsibilities.
- No duplication: the resource limits sit in the core, a resilience pattern with its consumer and
  monitoring in observability.
- Defense in depth: the core protects itself even when no extension is installed.
- Extension autonomy: observability evolves on its own semantics, on the one release train.

It carries three risks:

| Risk                            | Impact             | Level  | Mitigation                                |
| ------------------------------- | ------------------ | ------ | ----------------------------------------- |
| Core limits too conservative    | Performance impact | Low    | Document tuning guidance in the record    |
| Users expect resilience in core | Confusion          | Medium | Clear documentation of package boundaries |
| Duplicate implementations       | Maintenance burden | High   | This record prevents future duplication   |

The record sets one acceptance step at documentation stage: verify that no package defines a
resilience pattern that another package defines too.

The record's compatibility strategy has six points:

- The existing resource limits in
  [`constants.py`](../../packages/di-effect-core/src/di_effect_core/constants.py) remain in the
  core, unchanged.
- The existing resource exceptions remain in the core, unchanged.
- `DIConfig.limits` allows a per-injector override, and the defaults remain the constants.
- The runtime resilience patterns of the core left it with 0.5.0, because nothing used them;
  `di_effect_stdlib.runtime.parallel` and `di_effect_adapters.cache.redis` keep their helpers.
- The existing monitoring of `di-effect-observability` remains, unchanged.
- One change is breaking: the global resource limit helpers are removed in favor of the
  per-injector `DIConfig.limits`.

The boundary of the record:

- It defines where resource limits, resilience patterns and safety mechanisms belong in the
  ecosystem, and it applies to the package boundaries of
  [di-effect-core](../../packages/di-effect-core/README.md).
- A reader decides with the criteria above whether a safety feature belongs in the core, in
  `di-effect-stdlib` or `di-effect-adapters`, in the package of its first consumer, or in
  observability.
- The four non-goals of the Context bound it.
- The record sets no performance budget of its own. The
  [benchmark guide](../guides/perf/benchmarks.md) holds the targets that apply to each package tier.

## Evidence and Revisit

The code owns these facts:

- The limits and the `ResourceLimits` object:
  [`constants.py`](../../packages/di-effect-core/src/di_effect_core/constants.py) and
  [`injector/config.py`](../../packages/di-effect-core/src/di_effect_core/injector/config.py).
- The resource exceptions:
  [`exceptions/runtime/depth.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/runtime/depth.py),
  [`exceptions/runtime/capacity.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/runtime/capacity.py)
  and their base in
  [`exceptions/runtime/limit.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/runtime/limit.py).
- The cache and loop helpers:
  [`runtime/cache.py`](../../packages/di-effect-core/src/di_effect_core/runtime/cache.py) and
  [`concurrency/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py).
- The observability plugins:
  [`plugins/metrics.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/metrics.py)
  and its siblings in the same directory.

Checked on 2026-11-15, these parts of the decision hold in the code:

- The limit constants are in `constants.py` with the values the table gives. `DIConfig.limits` is
  a `ResourceLimits` object whose fields default to those constants, and each field accepts
  `None`.
- A probe set each of the three enforced limits on an injector. A chain of six dependencies under
  a depth limit of 3 raised `ResolutionDepthExceededError`, four graph nodes under a size limit of
  2 raised `GraphSizeExceededError`, and a second singleton under a limit of 1 raised
  `CacheSizeExceededError`, and each case passed with the limit set to `None`.
- The optional surfaces hold their subjects. `di_effect_stdlib/runtime/parallel.py` has
  `parallel_map`, `parallel_call` and `parallel_chunks`, and `di_effect_adapters/cache/redis.py`
  has `RedisCache`, `HybridCache` and `read_redis_snapshot`. The observability package has
  `plugins/metrics.py`, `plugins/opentelemetry.py`, `plugins/logging.py` and `runtime/resources.py`.
  These surfaces were read and not run: the probe interpreter has no Redis client or service, and
  the joblib, psutil, Prometheus and OpenTelemetry paths were not exercised.

The review of 2026-11-15 found six differences. By 2026-11-30 the code was repaired or the
decision above was amended, and these facts hold now:

- No perf package exists: `di-effect-perf` was removed on 2026-04-14 (`def127f50`). The nine
  resilience patterns of the core, with its `resilience` extra, left it because no package or
  example used them. The HTTP source of `di-effect-data` in
  `io/connectors/network/api/source.py` keeps its own retry loop, which stops on HTTP status codes.
- No package declares `tenacity`. `joblib` is the `parallel` extra of stdlib and `redis` the
  `redis` extra of adapters.
- By the manifests, data depends on adapters and stdlib, orchestration on adapters, data and
  stdlib, and adapters, governance and the CLI on stdlib, all downward in `product-layers`.
- The matrix names the exception classes that exist. `ResourceLimitError` derives from `Error`,
  and the three limit errors derive from it. The two timeout limits and their two errors left.
- The singleton limit is checked once, in `check_singleton_limit` of `scope/sync_ops.py`, which
  `scope/async_ops.py` calls; the depth limit is checked once, in `injector/resolution.py`.
- [`lifecycle-and-diagnostics.md`](../architecture/lifecycle-and-diagnostics.md) links this
  record. `docs/ARCHITECTURE.md` does not exist, and no guide copies the responsibility matrix.

The original record carried four code blocks and three sketches. The blocks copied the constants,
the exception classes and two directory listings, and the paths above replace them. The
depth-check sketch showed a function `_validate_resolution_depth`, which does not exist. The circuit
breaker sketch copied a class that has left the core. The metrics plugin sketch showed a hook that
the kept `MetricsPlugin` does not implement; it implements `on_event`. All three sketches were
dropped. The boundary diagram, which drew the removed perf package, was dropped with its appendix.

Related records: [DR-0011](dr-0011-observability-strategy.md) for observability,
[DR-0020](dr-0020-enterprise-architecture.md) for the ecosystem layout,
[DR-0025](dr-0025-optional-dependencies.md) for optional dependencies,
[DR-0027](dr-0027-hook-contracts.md) for hook contracts and
[DR-0028](dr-0028-error-channel-policy.md) for the error channel.

Revisit if a core depth, graph or singleton limit is not enforced at its declared owner, or if an
operational resilience pattern is proposed as a new core obligation.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record changed
as follows:

| Version | Date       | Class      | Change                                                                                                     |
| ------- | ---------- | ---------- | ---------------------------------------------------------------------------------------------------------- |
| 1.6     | 2026-12-01 | Amended    | No resilience pattern in the core; three limits; one release train; steps 1-2 struck                       |
| 1.5     | 2026-10-14 | Amended    | Align current package-boundary authority with package metadata; retain resource-limit placement rationale. |
| 1.4     | 2026-02-20 | Amended    | Shorten diagram labels; refresh metadata                                                                   |
| 1.3     | 2026-02-19 | Mechanized | Clarify opt-out behavior and config-based enforcement example                                              |
| 1.2     | 2026-02-19 | Amended    | Note breaking change for global resource limit helpers                                                     |
| 1.1     | 2026-02-19 | Clarified  | Document configurable limits and align exception names                                                     |
| 1.0     | 2026-02-19 | Accepted   | Initial version defining resource limits placement                                                         |

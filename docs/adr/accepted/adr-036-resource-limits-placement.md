---
Status: stable
Date: 2026-04-14
---

# ADR-036: Resource Limits and Safety Boundaries Placement

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Last Updated**: 2026-03-01
- **Decision Date**: 2026-02-19
- **Updated**: 2026-02-20
- **Latest Version**: 1.4
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Architecture / package boundaries
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines where resource limits, resilience patterns, and safety
> mechanisms belong in the di-effect ecosystem architecture.
>
> **Release Gate**: Implementation stage; see "Acceptance" in
> [Impact Assessment](#impact-assessment)
>
> **Usage**: Use this ADR to determine whether a safety feature belongs in core, perf, or
> observability packages.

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
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Version History](#version-history)

---

## Background

The di-effect ecosystem follows a five-tier architecture
([ADR-020](adr-020-enterprise-architecture.md)):

1. **Compat**: Runtime backports and backends
1. **Core**: Pure dependency injection kernel
1. **Stdlib**: Optional utilities (config/serde/logging)
1. **Extensions**: Specialized packages (perf, observability, data, orchestration)
1. **Ecosystem**: Third-party plugins

Recent enterprise enhancement work raised a critical question: **Should resource limits and safety
boundaries live in core or extension packages?**

Two legitimate perspectives exist:

- **Core safety view**: Basic resource limits (MAX_RESOLUTION_DEPTH, timeouts) prevent
  denial-of-service and should be in core
- **Extension pattern view**: Resilience patterns (circuit breakers, retry, bulkhead) are
  operational concerns and belong in extensions

This ADR resolves the placement question definitively.

---

## Problem Statement

**Core Question**: Which safety mechanisms belong in
[`di-effect-core`](../../../packages/di-effect-core/README.md) versus
[`di-effect-core (dissolved)`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/__init__.py) (resilience) or
[`di-effect-observability`](../../../packages/di-effect-adapters/src/di_effect_adapters/observability/__init__.py) (monitoring)?

### First-Principles Requirements - Invariants

- **Core independence**: Core must operate without mandatory extension dependencies
  ([ADR-020](adr-020-enterprise-architecture.md))
- **Defense in depth**: Core must protect against pathological inputs (unbounded recursion, memory
  exhaustion)
- **Extension autonomy**: Extensions evolve independently with semantic versioning
- **No duplication**: Each capability has exactly one canonical implementation

### Functional Requirements

1. **Core package** must include:

   - Denial-of-service prevention (depth limits, graph size limits)
   - Contract validation (version checks, type safety)
   - Resource exceptions for limit violations

1. **Perf package** must include:

   - Operational resilience patterns (circuit breaker, retry, timeout, bulkhead)
   - Performance optimization (caching, batching, parallel execution)
   - Integration with external resilience libraries (tenacity)

1. **Observability package** must include:

   - Metrics collection (Prometheus, OpenTelemetry)
   - Structured logging integration (structlog)
   - Resource monitoring (psutil)

### Assumptions

- Core depends on: compat, typing-extensions, packaging, pyrsistent, pluggy, lazy-object-proxy,
  cachetools
- Extensions depend on core but not on each other
- Users install extensions explicitly via extras (e.g., `pip install di-effect-core (dissolved)[all]`)

### Non-Goals

- Moving existing resilience implementations from perf to core
- Creating new abstractions for unified safety layers
- Deprecating or removing existing extension features

### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply to each package tier.

---

## Constraints

- **Core independence**: No mandatory extensions ([ADR-020](adr-020-enterprise-architecture.md))
- **Dependency policy**: Core may include curated dependencies; zero-dependency is not a goal
  ([ADR-020](adr-020-enterprise-architecture.md))
- **Hook-based extensibility**: Extensions integrate through hooks
  ([ADR-011](adr-011-observability-strategy.md), [ADR-027](adr-027-hook-contracts.md))
- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist`
- **SSOT**: Package boundaries are defined here, not duplicated elsewhere

---

## Decision

**Selected Approach**: Resource limits and contract validation stay in core; operational resilience
patterns stay in perf.

### Package Responsibility Matrix - SSOT

| Category                | Core ([`di-effect-core`](../../../packages/di-effect-core/README.md))                                                                                     | Perf ([`di-effect-core (dissolved)`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/__init__.py)) | Observability ([`di-effect-observability`](../../../packages/di-effect-adapters/src/di_effect_adapters/observability/__init__.py)) |
| ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| **DoS Prevention**      | Yes: MAX_RESOLUTION_DEPTH; MAX_DEPENDENCY_GRAPH_SIZE; stack overflow guards                                                                               | No                                                                                                                        | Monitoring only                                                                                                                    |
| **Contract Validation** | Yes: version checks; type validation; cycle detection                                                                                                     | No                                                                                                                        | No                                                                                                                                 |
| **Resource Limits**     | Yes: graph size caps; resolution depth limits; singleton cache bounds                                                                                     | Yes: timeout policies; concurrency limits (bulkhead)                                                                      | Yes: resource monitoring (psutil)                                                                                                  |
| **Resilience Patterns** | No                                                                                                                                                        | Yes: circuit breaker; retry with backoff; timeout wrapper; bulkhead isolation                                             | No                                                                                                                                 |
| **Performance**         | Yes: basic caching (cachetools); lazy evaluation                                                                                                          | Yes: advanced caching (Redis); batching; parallel execution; query fusion                                                 | No                                                                                                                                 |
| **Metrics/Tracing**     | Yes: basic hooks ([ADR-027](adr-027-hook-contracts.md)); audit metadata on [`Result`](../../../packages/di-effect-core/src/di_effect_core/result/base.py) | No                                                                                                                        | Yes: Prometheus metrics; OpenTelemetry spans; structured logging                                                                   |
| **Exceptions**          | Yes: DependencyError; ResolutionError; InvalidScopeError; ContractError; ResourceLimitError                                                               | Yes: CircuitBreakerOpenError; TimeoutError (wrapper); BulkheadFullError                                                   | No                                                                                                                                 |

### Core Resource Limits (Existing in [constants.py](../../../packages/di-effect-core/src/di_effect_core/constants.py))

```python
# packages/di-effect-core/src/di_effect_core/constants.py
MAX_RESOLUTION_DEPTH: Final[int] = 100  # Prevent stack overflow
MAX_DEPENDENCY_GRAPH_SIZE: Final[int] = 10_000  # Prevent memory exhaustion
DEFAULT_RESOLUTION_TIMEOUT_MS: Final[int] = (
    30_000  # NOT enforced in core; guidance only
)
MAX_FACTORY_EXECUTION_TIME_MS: Final[int] = 5_000  # NOT enforced in core; guidance only
MAX_SINGLETON_CACHE_SIZE: Final[int] = 10_000  # Enforced in ScopeManager
```

**Rationale for each limit**:

- `MAX_RESOLUTION_DEPTH`: Prevents unbounded recursion in dependency resolution (enforced in
  [`injector/resolve_ops/resolve.py`](../../../packages/di-effect-core/src/di_effect_core/injector/resolve_ops/resolve.py))
- `MAX_DEPENDENCY_GRAPH_SIZE`: Prevents memory exhaustion from pathological graphs (enforced in
  [`graph/core.py`](../../../packages/di-effect-core/src/di_effect_core/graph/__init__.py))
- `DEFAULT_RESOLUTION_TIMEOUT_MS`: Guidance constant; actual timeout enforcement is in
  [`timeout.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/timeout.py)
- `MAX_FACTORY_EXECUTION_TIME_MS`: Guidance constant; actual enforcement is in
  [`di-effect-core (dissolved)`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/__init__.py) or user code
- `MAX_SINGLETON_CACHE_SIZE`: Enforced in
  [`scope/manager.py`](../../../packages/di-effect-core/src/di_effect_core/scope/manager.py) to
  prevent unbounded cache growth

### Configuration and Overrides

- Resource limits are configurable via
  [`DIConfig.limits`](../../../packages/di-effect-core/src/di_effect_core/injector/config.py) (a
  `ResourceLimits` object with `max_resolution_depth`, `max_graph_size`, `max_singletons`, and
  timeout guidance fields).
- Setting any limit in `DIConfig.limits` to `None` disables enforcement for that limit.
- Defaults remain the constants above when limits are not overridden.

### Core Resource Exceptions (Existing in [exceptions/resource.py](../../../packages/di-effect-core/src/di_effect_core/exceptions/resource.py))

```python
# packages/di-effect-core/src/di_effect_core/exceptions/resource.py
class ResourceLimitError(ContractError):
    """Base for resource limit violations."""


class ResolutionDepthExceededError(ResourceLimitError):
    """Raised when dependency resolution exceeds MAX_RESOLUTION_DEPTH."""


class GraphSizeExceededError(ResourceLimitError):
    """Raised when graph size exceeds MAX_DEPENDENCY_GRAPH_SIZE."""


class CacheSizeExceededError(ResourceLimitError):
    """Raised when singleton cache exceeds MAX_SINGLETON_CACHE_SIZE."""
```

### Perf Package Resilience Patterns (Existing)

Key resilience entrypoints:

- [`circuit_breaker/core.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/circuit_breaker/__init__.py)
- [`retry.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/retry.py)
- [`timeout.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/timeout.py)
- [`bulkhead.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/bulkhead.py)
- [`guard.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/guard.py)

```text
# packages/di-effect-core (dissolved)/src/di_effect_perf/resilience/
circuit_breaker/     # Three-state circuit breaker (CLOSED/OPEN/HALF_OPEN)
retry.py             # Retry with exponential backoff (tenacity integration)
timeout.py           # Timeout wrapper for sync/async functions
bulkhead.py          # Concurrency limit pattern
guard.py             # Combined resilience guards
```

### Observability Package (Existing)

Key observability entrypoints:

- [`metrics.py`](../../../packages/di-effect-adapters/src/di_effect_adapters/observability/metrics.py)
- [`plugins/opentelemetry.py`](../../../packages/di-effect-adapters/src/di_effect_adapters/observability/plugins/opentelemetry.py)
- [`logging.py`](../../../packages/di-effect-adapters/src/di_effect_adapters/observability/logging.py)
- [`resources.py`](../../../packages/di-effect-adapters/src/di_effect_adapters/observability/resources.py)

```text
# packages/di-effect-observability/src/di_effect_adapters.observability/
metrics.py           # Prometheus metrics integration
plugins/opentelemetry.py  # OpenTelemetry tracing
logging.py           # Structured logging (structlog)
resources.py         # psutil resource monitoring
```

---

## Rationale

### Why Resource Limits Stay in Core

1. **Defense in depth**: Core must protect itself from denial-of-service without requiring
   extensions
1. **Fail-safe defaults**: Limits are enforced by default; explicit opt-out is allowed per injector
   via `DIConfig.limits` (set a limit to `None`)
1. **Zero coordination**: These limits prevent pathological behavior even when perf package is not
   installed
1. **Exception taxonomy**: ResourceLimitError is a contract violation, not an operational failure

### Why Resilience Patterns Stay in Perf

1. **Operational concerns**: Circuit breakers and retry policies are deployment-specific, not
   framework-level
1. **External dependencies**: Resilience often integrates with external systems (Redis, monitoring)
1. **Versioning independence**: Perf package evolves independently from core DI semantics
1. **User choice**: Not all deployments need circuit breakers; they're optional by design

### Why Observability Stays Separate

1. **Different stakeholders**: Metrics and tracing serve operations teams, not framework internals
1. **Heavy dependencies**: Prometheus, OpenTelemetry, structlog are large dependencies
1. **Hook-based integration**: Observability consumes core hooks without modifying core behavior

---

## Selection Guidance

### When to Add Features to Core

Add to [`di-effect-core`](../../../packages/di-effect-core/README.md) when the feature:

- Prevents denial-of-service or pathological inputs
- Validates framework contracts (types, versions, cycles)
- Has zero operational dependencies (no external services)
- Must work in all deployments by default

Examples:

- MAX_RESOLUTION_DEPTH (prevents stack overflow)
- Cycle detection (validates graph invariants)
- Type validation (enforces contracts)

### When to Add Features to Perf

Add to [`di-effect-core (dissolved)`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/__init__.py) when the feature:

- Handles operational failures (network timeouts, service degradation)
- Requires external dependencies (Redis, tenacity)
- Is deployment-specific (not all users need it)
- Focuses on performance optimization

Examples:

- Circuit breaker (handles remote service failures)
- Retry with backoff (operational resilience)
- Redis caching (performance optimization)

### When to Add Features to Observability

Add to [`di-effect-observability`](../../../packages/di-effect-adapters/src/di_effect_adapters/observability/__init__.py) when the
feature:

- Collects metrics or traces for monitoring
- Integrates with external observability stacks
- Consumes core hooks without modifying behavior

Examples:

- Prometheus metrics (monitoring)
- OpenTelemetry spans (distributed tracing)
- Resource monitoring (psutil)

### Derivation Steps - From Invariants to Design

1. Core independence + DoS prevention -> Resource limits in core
1. Extension autonomy + operational concerns -> Resilience in perf
1. Hook-based extensibility + monitoring -> Observability separate

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 56.0, "padding": 12.0, "rankSpacing": 68.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
 subgraph Core["Core Package"]
   direction TB
   CoreLimits["Resource Limits"]
   CoreExceptions["Resource Errors"]
   CoreValidation["Contract Checks"]
 end
 subgraph Perf["Perf Package"]
   direction TB
   PerfResilience["Resilience"]
   PerfOptimization["Performance"]
 end
 subgraph Obs["Observability"]
   direction TB
   ObsMetrics["Metrics"]
   ObsLogging["Logging"]
   ObsResources["Resource Mon"]
 end
 Core --> Perf
 Core --> Obs
 Perf -.-> Obs
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef extension fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class Core core
 class Perf,Obs extension
```

**Isolation Mechanism**: Core enforces basic safety without depending on extensions; extensions add
operational resilience and monitoring via hooks.

---

## Impact Assessment

### Advantages

- **Clear boundaries**: Each package has well-defined responsibilities
- **No duplication**: Resource limits in core; resilience in perf; monitoring in observability
- **Defense in depth**: Core protects itself even when extensions are not installed
- **Extension autonomy**: Perf and observability evolve independently

### Risks and Mitigations

| Risk                            | Impact             | Level  | Mitigation                                |
| ------------------------------- | ------------------ | ------ | ----------------------------------------- |
| Core limits too conservative    | Performance impact | Low    | Document tuning guidance in ADR           |
| Users expect resilience in core | Confusion          | Medium | Clear documentation of package boundaries |
| Duplicate implementations       | Maintenance burden | High   | This ADR prevents future duplication      |

**Acceptance**: Documentation stage.

1. Update `docs/ARCHITECTURE.md` to reference this ADR
1. Add package responsibility matrix to [Enterprise
   Positioning](../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot)
1. Verify no duplicate resilience implementations exist in core

---

## Compatibility Strategy

- Existing [`constants.py`](../../../packages/di-effect-core/src/di_effect_core/constants.py)
  resource limits remain in core (unchanged)
- Existing [`exceptions/resource.py`](../../../packages/di-effect-core/src/di_effect_core/exceptions/resource.py)
  exceptions remain in core (unchanged)
- [`DIConfig.limits`](../../../packages/di-effect-core/src/di_effect_core/injector/config.py)
  allows per-injector overrides; defaults remain the constants
- Existing [`di-effect-core (dissolved)`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/__init__.py) resilience patterns remain
  (unchanged)
- Existing [`di-effect-observability`](../../../packages/di-effect-adapters/src/di_effect_adapters/observability/__init__.py)
  monitoring remains (unchanged)
- Breaking change: remove global resource limit helpers in favor of per-injector
  [`DIConfig.limits`](../../../packages/di-effect-core/src/di_effect_core/injector/config.py)

---

## Alternatives

| Option                            | Assessment                                         | Conclusion  |
| --------------------------------- | -------------------------------------------------- | ----------- |
| Move all safety to core           | Heavy dependencies, violates core independence     | Not adopted |
| Move all safety to perf           | Core vulnerable to DoS attacks                     | Not adopted |
| Create unified safety package     | Unnecessary abstraction, complicates versioning    | Not adopted |
| **Status quo with clarification** | Preserves existing boundaries, documents rationale | **Adopted** |

---

## References

- [ADR-020](adr-020-enterprise-architecture.md): Enterprise Architecture and Ecosystem Layout
- [ADR-025](adr-025-optional-dependencies.md): Optional Dependency Resolution Policy
- [ADR-011](adr-011-observability-strategy.md): Observability Strategy
- [ADR-027](adr-027-hook-contracts.md): Hook Contracts and Event Taxonomy
- [ADR-028](adr-028-error-channel-policy.md): Error Channel Policy

---

## Appendix

### Design Prototypes - Representative Examples

#### Core Resource Limit Enforcement

```python
# packages/di-effect-core/src/di_effect_core/injector/resolve_ops/resolve.py
from typing import List, Optional

from di_effect_core.exceptions.resource import ResolutionDepthExceededError


def _validate_resolution_depth(
    current_depth: int,
    resolution_path: List[str],
    max_depth: Optional[int],
) -> None:
    """Validate resolution depth does not exceed maximum."""
    if max_depth is not None and current_depth > max_depth:
        raise ResolutionDepthExceededError(
            depth=current_depth,
            limit=max_depth,
            resolution_path=resolution_path,
        )
```

#### Perf Package Resilience Pattern

```python
# packages/di-effect-core (dissolved)/src/di_effect_perf/resilience/circuit_breaker/core.py
class CircuitBreaker:
    """Circuit breaker pattern for operational resilience."""

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Type[Exception] = Exception,
    ):
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        # ...
```

#### Observability Package Integration

```python
# packages/di-effect-observability/src/di_effect_adapters.observability/metrics.py
from di_effect_core.hooks import hookimpl


class MetricsPlugin:
    """Prometheus metrics integration."""

    @hookimpl
    def di_resolution_complete(self, dep_key, instance, duration_ms):
        """Record resolution metrics."""
        self.resolution_counter.labels(key=str(dep_key)).inc()
        self.resolution_duration.labels(key=str(dep_key)).observe(duration_ms / 1000.0)
```

---

## Version History

| Version | Date       | Change                                                        |
| ------- | ---------- | ------------------------------------------------------------- |
| 1.4     | 2026-02-20 | Shorten diagram labels; refresh metadata                      |
| 1.3     | 2026-02-19 | Clarify opt-out behavior and config-based enforcement example |
| 1.2     | 2026-02-19 | Note breaking change for global resource limit helpers        |
| 1.1     | 2026-02-19 | Document configurable limits and align exception names        |
| 1.0     | 2026-02-19 | Initial version defining resource limits placement            |

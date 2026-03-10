# 05 Implementation Details

- **Status**: Active
- **Last Updated**: 2026-03-02
- **Reference map**: [Phase 4: Production Ready Implementation - 5 Days](../05_PHASE4_PRODUCTION.md)

## Day 1-2: OpenTelemetry Integration (ADR-015, extension-only)

**Purpose**: Provide production observability through OpenTelemetry integration.

**Important**: This is an **extension-only** feature, implemented in `di-effect-observability`
package, not in core.

```python
# extension-only: di-effect-observability
from typing import Any
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import hookimpl


class OpenTelemetryPlugin:
    """OpenTelemetry integration plugin for di-effect."""

    def __init__(self, tracer_provider=None, meter_provider=None):
        self.tracer_provider = tracer_provider
        self.meter_provider = meter_provider

    @hookimpl
    def on_event(self, event: EventEnvelope) -> Any:
        """Hook into framework events for tracing."""
        if event.name == "di.resolve.start":
            self._start_span(event)
        elif event.name == "di.resolve.end":
            self._end_span(event)

    def _start_span(self, event: EventEnvelope) -> None:
        """Start tracing span for dependency resolution."""
        with self.tracer.start_span("di.resolve") as span:
            span.set_attribute("dep_type", str(event.data.get("dep_type")))
            span.set_attribute("scope", event.data.get("scope", "unknown"))

    def _end_span(self, event: EventEnvelope) -> None:
        """End tracing span and record metrics."""
        duration_ms = event.data.get("duration_ms", 0)
        self.meter.record_value("di.resolve.duration", duration_ms)
```

**Key features**:

- **Hook-based**: Uses framework event hooks (ADR-027) for non-invasive instrumentation
- **Extension-only**: Lives in separate package, not in core
- **Standard observability**: Uses OpenTelemetry standard for vendor-neutral monitoring
- **Minimal overhead**: Only active when plugin is registered

**Acceptance criteria**:

- [OK] Plugin integrates via hooks without core changes
- [OK] Traces capture full resolution tree
- [OK] Metrics recorded for all resolution operations
- [OK] Works with standard OpenTelemetry exporters

### Day 3-4: Complete Documentation

**Purpose**: Provide comprehensive documentation for users and contributors.

#### Documentation Structure

| Document Type     | Content                                | Audience   |
| ----------------- | -------------------------------------- | ---------- |
| API Reference     | All public APIs with examples          | Developers |
| User Guide        | Getting started + common patterns      | Users      |
| Architecture      | Five-layer design + ADR decisions      | Advanced   |
| Performance Guide | Performance checks + optimization tips | Advanced   |
| Troubleshooting   | Common issues + solutions              | Support    |

#### Example Documentation

**API Reference** (auto-generated from docstrings):

```python
def resolve(self, dep_type: type[T]) -> T:
    """
    Resolve a dependency by type.

    Args:
        dep_type: The type of dependency to resolve

    Returns:
        Instance of the requested dependency

    Raises:
        DependencyNotFoundError: If dependency not registered
        DependencyCycleError: If circular dependency detected

    Example:
        >>> injector = Injector()
        >>> injector.register(Database, lambda: Database())
        >>> db = injector.resolve(Database)
    """
```

**User Guide** (examples/core/):

```python
# examples/core/01_basic_usage.py
"""Basic dependency injection usage."""

import logging
from di_effect_core.injector.core import Injector

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)


# Define services
class Database:
    def query(self, sql: str) -> str:
        return f"Result: {sql}"


class UserService:
    def __init__(self, db: Database):
        self.db = db


# Setup DI container
injector = Injector()
injector.register(Database, lambda: Database())
injector.register(UserService, lambda: UserService(injector.resolve(Database)))

# Use services
service = injector.resolve(UserService)
logger.info(service.db.query("SELECT * FROM users"))
```

**Acceptance criteria**:

- [OK] API reference covers all public APIs
- [OK] 10+ working examples in examples/ directory
- [OK] Architecture guide documents five-layer design
- [OK] Performance guide includes profiling results
- [OK] Troubleshooting guide covers common issues

### Day 5: Performance Tuning

**Purpose**: Final profiling and optimization for production-grade performance.

#### Profiling Workflow

```bash
# Run profiler on a representative test run
python -m cProfile -o profile.stats -m pytest tests/unit/di_effect_core

# Analyze results
python -m pstats profile.stats
```

Example output:

```text
>>> sort cumtime
>>> stats 20
```

Checklist for analysis:

- Look for hot paths in resolution.
- Check for unnecessary allocations.
- Verify cache hit rates.

Optimization targets:

- Add memoization where appropriate.
- Reduce object creation in hot paths.
- Optimize cache lookup algorithms.

#### Common Optimizations

**1. Cache compiled plans aggressively**:

```python
# Before: Compile on every N calls
if self._call_counts[comp_key] >= 10:
    self._compile(comp)

# After: Compile on first call if registry stable
if self._registry.is_stable and comp_key not in self._plan_cache:
    self._compile(comp)
```

**2. Reduce allocation in hot paths**:

```python
# Before: Create new dict every resolution
def resolve(self, dep_type):
    context = {"dep_type": dep_type, "timestamp": time.time()}
    return self._resolve_with_context(context)


# After: Reuse context object
def resolve(self, dep_type):
    self._context.dep_type = dep_type
    self._context.timestamp = time.time()
    return self._resolve_with_context(self._context)
```

**3. Optimize dependency graph traversal**:

```python
# Use cached topological sort instead of recomputing
@cached_property
def sorted_nodes(self):
    return self._topological_sort()
```

**Acceptance criteria**:

- [OK] Profiling identifies no obvious bottlenecks
- [OK] Performance checks meet target budgets
- [OK] Memory usage stable under load
- [OK] No performance regressions vs Phase 3

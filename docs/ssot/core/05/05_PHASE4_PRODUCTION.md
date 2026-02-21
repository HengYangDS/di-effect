# 05 - Phase 4: Production Ready Implementation - 5 Days

- **Version**: 6.3 Final
- **Last Updated**: 2026-02-20
- **Status**: Extracted from Implementation Guide
- **Parent**: [01_IMPLEMENTATION_GUIDE.md](./01_IMPLEMENTATION_GUIDE.md)
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md)

______________________________________________________________________

## Navigation

- **Previous**: [04_PHASE3_ADVANCED.md](./04_PHASE3_ADVANCED.md)
- **Parent**: [01_IMPLEMENTATION_GUIDE.md](./01_IMPLEMENTATION_GUIDE.md)
- **Related**:
  - [ADR-015](../../adr/ADR-015-OPENTELEMETRY.md) - Observability integration
  - [ADR-011](../../adr/ADR-011-OBSERVABILITY_STRATEGY.md) - Data-only output pattern
  - [ADR-009](../../adr/ADR-009-TYPE_VARIABLE_MANAGEMENT.md) - Type variable management
  - [../../guides/reference/05_RUNBOOK_REGISTRY.md](../../guides/reference/05_RUNBOOK_REGISTRY.md) - Runbook commands

______________________________________________________________________

## Document Purpose

This document details the **Phase 4 Production Ready implementation**, covering monitoring integration, complete documentation, performance tuning, and milestone checkpoints. This phase takes 5 days and prepares the framework for production deployment.

______________________________________________________________________

## Section Goal

> Complete monitoring integration, documentation, and performance tuning to production-grade standards

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 M["Monitoring 2d"] --> D["Docs 2d"]
 D --> P["Perf Tuning 1d"]
 classDef prod fill:#fff8e1,stroke:#ffa000,stroke-width:2px,color:#212121
 class M,D,P prod
```

### Diagram Key Points

1. **Production triad**: Monitoring integration -> Complete documentation -> Performance tuning
1. **Monitoring first**: OpenTelemetry integration provides observability for production (extension-only)
1. **Documentation completeness**: API reference, examples, guides ensure usability
1. **Performance wrap-up**: Profiling analysis + final optimization for production-grade performance

**Key insight**: Monitoring, documentation, and performance are three pillars

______________________________________________________________________

## 1. Tasks

| Task                           | Effort | Content                  |
| ------------------------------ | ------ | ------------------------ |
| OpenTelemetry (extension-only) | 2 days | Plugin + tracing         |
| Complete documentation         | 2 days | API + examples + guides  |
| Performance tuning             | 1 day  | Profiling + optimization |

______________________________________________________________________

## 2. Implementation Details

### Day 1-2: OpenTelemetry Integration (ADR-015, extension-only)

**Purpose**: Provide production observability through OpenTelemetry integration.

**Important**: This is an **extension-only** feature, implemented in `di-effect-observability` package, not in core.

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
        if event.name == 'di.resolve.start':
            self._start_span(event)
        elif event.name == 'di.resolve.end':
            self._end_span(event)

    def _start_span(self, event: EventEnvelope) -> None:
        """Start tracing span for dependency resolution."""
        with self.tracer.start_span('di.resolve') as span:
            span.set_attribute('dep_type', str(event.data.get('dep_type')))
            span.set_attribute('scope', event.data.get('scope', 'unknown'))

    def _end_span(self, event: EventEnvelope) -> None:
        """End tracing span and record metrics."""
        duration_ms = event.data.get('duration_ms', 0)
        self.meter.record_value('di.resolve.duration', duration_ms)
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
from di_effect_core.injector.core import Injector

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
print(service.db.query("SELECT * FROM users"))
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
# 1. Run profiler on a representative test run
python -m cProfile -o profile.stats -m pytest tests/unit/di_effect_core

# 2. Analyze results
python -m pstats profile.stats
>>> sort cumtime
>>> stats 20

# 3. Identify bottlenecks
# - Look for hot paths in resolution
# - Check for unnecessary allocations
# - Verify cache hit rates

# 4. Optimize identified bottlenecks
# - Add memoization where appropriate
# - Reduce object creation in hot paths
# - Optimize cache lookup algorithms

```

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
    context = {'dep_type': dep_type, 'timestamp': time.time()}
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

______________________________________________________________________

## 3. Milestone Checkpoints

### Phase Checklists

**Phase 1 (MVP)**:

Status note (2026-01-28): [OK] items verified in monorepo; remaining items are validation/release tasks.

- [OK] All core modules implemented
- [OK] Test coverage >=95%
- [OK] MVP demo successful
- [OK] Code review passed

**Phase 2 (Core Features)**:

- [OK] Five-layer architecture complete
- [OK] Concurrency tests 100% pass
- [ ] Performance checks met
- [OK] Documentation updated

**Phase 3 (Advanced Features)**:

- [ ] Compilation speedup meets performance targets
- [OK] All advanced features available
- [ ] Example code complete
- [ ] User feedback collected

**Phase 4 (Production Ready)**:

- [OK] Monitoring integration complete
- [OK] Documentation 100% complete
- [ ] Performance tuning complete
- [ ] Release ready

### Quality Gates

Each phase completion must satisfy:

**1. Code quality**:

```bash
RUN-90  # Type checking with mypy
RUN-91  # Linting with ruff
RUN-92  # Format checking with ruff
```

**2. Test coverage**:

```bash
RUN-94  # Coverage report
# Required: Line >=95%, Branch >=90%
```

**3. Performance checks**:

- Required: No performance regression

**4. Documentation check**:

- RUN-01 for SSOT doc gates (or targeted SSOT-01..SSOT-19)

### Risks and Mitigations

| Risk                                | Probability | Mitigation                              |
| ----------------------------------- | ----------- | --------------------------------------- |
| Concurrency bugs hard to reproduce  | Medium      | Increase test iterations, race detector |
| Performance targets not met         | Low         | Reserve buffer, phased optimization     |
| ADR decision changes                | Low         | Version management, quick rollback      |
| Dependency package breaking upgrade | Medium      | Lock versions, periodic testing         |

______________________________________________________________________

## 4. Implementation Summary

### Timeline Overview

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 P1["P1 MVP 10d"] --> P2["P2 Core 15d"]
 P2 --> P3["P3 Adv 8d"]
 P3 --> P4["P4 Prod 5d"]
 classDef p1 fill:#e3f2fd,stroke:#1976d2,stroke-width:2px,color:#212121
 classDef p2 fill:#e8f5e9,stroke:#388e3c,stroke-width:2px,color:#212121
 classDef p3 fill:#fff3e0,stroke:#f57c00,stroke-width:2px,color:#212121
 classDef p4 fill:#fce4ec,stroke:#c2185b,stroke-width:2px,color:#212121
 class P1 p1
 class P2 p2
 class P3 p3
 class P4 p4
```

### Diagram Key Points

1. **Code track 38 days**: MVP(10) + Core(15) + Advanced(8) + Production(5)
1. **Progressive delivery**: Each phase produces working, demonstrable functionality
1. **Quality gates**: Each phase requires passing all quality checks before proceeding
1. **Risk controlled**: Phased approach allows early problem detection and course correction
1. **Documentation track**: 27-33 days in parallel to preserve doc alignment and auditability

**Key insight**: Phased delivery ensures quality and reduces risk

### Complete Implementation Timeline

| Phase                        | Duration       | Key Deliverables              |
| ---------------------------- | -------------- | ----------------------------- |
| Phase 1: MVP                 | 10 days        | Basic DI, Result monad, graph |
| Phase 2: Core                | 15 days        | Five-layer, async, threading  |
| Phase 3: Advanced            | 8 days         | Compilation, Lazy, lifecycle  |
| Phase 4: Production          | 5 days         | Monitoring, docs, tuning      |
| **Code total**               | **38 days**    | Core implementation track     |
| **Documentation (parallel)** | **27-33 days** | API + examples + guides       |
| **Total effort**             | **65-71 days** | Code + documentation          |

### Success Criteria

1. **Functional**: All ADR decisions implemented
1. **Quality**: Coverage >=95%, all tests pass
1. **Performance**: Compilation targets and thread-safe overhead within performance targets
1. **Documentation**: API reference, examples, guides complete
1. **Production**: Monitoring integrated, release ready

______________________________________________________________________

## Appendix A: Observability Implementation Guide - ADR-011

### A.1 Core Principles

**Data-only output**: Framework core returns structured data objects; callers handle formatting and output.

```text
+-----------------+ +------------------+ +-----------------+
| Framework Core | --> | Data Objects | --> | Caller Code |
| (no print) | | (dict/attrs)     | | (print/log) |
+-----------------+ +------------------+ +-----------------+
```

**Key principle**: Core never prints; core returns data.

### A.2 Implementation Patterns

#### Pattern 1: Development/Debug - Simple Formatting

```python
from di_effect_core.injector.core import Injector

def format_statistics_text(stats) -> str:
    return (
        "Dependency Graph Statistics:\n"
        f"Nodes: {stats.node_count}\n"
        f"Edges: {stats.edge_count}\n"
        f"DAG: {stats.is_dag}"
    )

injector = Injector()
graph = injector.dependency_graph
stats = graph.get_statistics()
formatted = format_statistics_text(stats)
```

#### Pattern 2: Production - Structured Logging

```python
import structlog
from di_effect_core.injector.core import Injector

logger = structlog.get_logger()
injector = Injector()
graph = injector.dependency_graph
stats = graph.get_statistics()
logger.info('graph_statistics', **stats.to_dict())
```

#### Pattern 3: Monitoring/APM Integration - extension-only

```python
# extension-only: di-effect-observability
from opentelemetry import metrics
from di_effect_core.injector.core import Injector

meter = metrics.get_meter('di_effect')
node_gauge = meter.create_gauge('di.graph.nodes')

injector = Injector()
graph = injector.dependency_graph
stats = graph.get_statistics()
node_gauge.set(stats.node_count)
```

### A.3 Data Class Definitions

```python
from di_effect_compat.attrs import frozen
from typing import Dict, Mapping, Optional, Tuple

@frozen
class GraphStatistics:
    """Dependency graph statistics."""
    node_count: int
    edge_count: int
    scope_distribution: Dict[str, int]
    is_dag: bool
    avg_dependencies: float
    max_dependencies: Optional[Tuple[str, str, int]]

    @property
    def has_cycles(self) -> bool:
        return not self.is_dag

    def to_dict(self) -> Mapping[str, object]:
        max_dep = self.max_dependencies
        return {
            'node_count': self.node_count,
            'edge_count': self.edge_count,
            'scope_distribution': self.scope_distribution,
            'is_dag': self.is_dag,
            'avg_dependencies': self.avg_dependencies,
            'max_dependencies': (
                {
                    'id': max_dep[0],
                    'name': max_dep[1],
                    'count': max_dep[2],
                } if max_dep else None
            ),
        }

@frozen
class ResolutionMetrics:
    """Dependency resolution metrics."""
    resolution_time_ms: float
    cache_hits: int
    cache_misses: int
    dependencies_resolved: int
    compilation_time_ms: float
    max_stack_depth: int = 0
    graph_size: int = 0
    cache_pressure: float = 0.0
    singleton_count: int = 0
    max_singletons: Optional[int] = None

    def to_dict(self) -> Mapping[str, object]:
        total = self.cache_hits + self.cache_misses
        hit_rate = (self.cache_hits / total) if total else 0.0
        return {
            'resolution_time_ms': self.resolution_time_ms,
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'dependencies_resolved': self.dependencies_resolved,
            'compilation_time_ms': self.compilation_time_ms,
            'cache_hit_rate': hit_rate,
            'max_stack_depth': self.max_stack_depth,
            'graph_size': self.graph_size,
            'cache_pressure': self.cache_pressure,
            'singleton_count': self.singleton_count,
            'max_singletons': self.max_singletons,
        }
```

### A.4 Testing Strategy

```python
from typing import Any
import io
import sys

from di_effect_core.graph.models import GraphStatistics
from di_effect_core.injector.core import Injector

class Database:
    pass

def test_no_stdout_pollution() -> Any:
    """Ensure core operations produce no stdout output."""
    captured = io.StringIO()
    sys.stdout = captured

    try:
        injector = Injector()
        injector.register(Database, lambda: Database())
        injector.resolve(Database)
        graph = injector.dependency_graph
        stats = graph.get_statistics()
    finally:
        sys.stdout = sys.__stdout__

    assert captured.getvalue() == '', 'Core should not print to stdout'
    assert stats.node_count >= 0
```

______________________________________________________________________

## Appendix B: Type System Implementation Guide

### B.1 Overview

This guide covers the implementation of centralized type variable management (ADR-009).

**Goals**:

- Centralize all TypeVar definitions in `types.py`
- Eliminate scattered local TypeVar definitions
- Ensure type consistency across modules
- Enable automated lint checks

### B.2 Creating types.py Core File

```python
# src/di_effect_core/types.py
"""
Centralized type variable definitions for di-effect-core.

This module is the SSOT for all TypeVars used in the framework.
Do not define TypeVars elsewhere; import from here.

ADR Reference: ADR-009 Type Variable Management
"""
from typing import TypeVar, Callable

# ============================================================
# Core Type Variables
# ============================================================

# Result type parameters
T = TypeVar('T')  # Success value type
T_co = TypeVar('T_co', covariant=True)  # Covariant success type
E = TypeVar('E', bound=Exception)  # Error type (bound to Exception)
E_co = TypeVar('E_co', bound=Exception, covariant=True)  # Covariant error type

# Effect type parameters
R = TypeVar('R')  # dependency/context type
R_contra = TypeVar('R_contra', contravariant=True)  # Contravariant environment

# DI type parameters
D = TypeVar('D')  # Dependency type
D_co = TypeVar('D_co', covariant=True)  # Covariant dependency type

# Generic utility types
K = TypeVar('K')  # Key type
V = TypeVar('V')  # Value type
V_co = TypeVar('V_co', covariant=True)  # Covariant value type

# Callable type parameters
P = TypeVar('P')  # Parameter type
U = TypeVar('U')  # Return/output type

# ============================================================
# Type Aliases (for complex signatures)
# ============================================================

# Factory function type
Factory = Callable[[], T]

# ============================================================
# Export list (explicit public API)
# ============================================================

__all__ = [
    # Core types
    'T', 'T_co', 'E', 'E_co',
    # Effect types
    'R', 'R_contra',
    # DI types
    'D', 'D_co',
    # Utility types
    'K', 'V', 'V_co',
    # Callable types
    'P', 'U',
    # Aliases
    'Factory',
]
```

### B.3 Implementation Checklist

Status note (2026-01-28): core TypeVar registry is implemented; tooling tasks are optional and may be added later.

- [OK] Create `src/di_effect_core/types.py` with canonical TypeVars (R/E/T/K/etc)
- [OK] Add `__all__` export list
- [OK] Migrate canonical TypeVar definitions into `types.py`
- [OK] Update imports in core modules to use canonical TypeVars
- [OK] Add pre-commit hook
- [OK] Add CI check
- [ ] Run RUN-90 and fix any issues
- [OK] Update documentation

### B.4 FAQ

**Q: Why centralize TypeVars?**
A: Scattered definitions lead to inconsistency (e.g., `T` with different bounds in different modules), naming conflicts, and harder refactoring. Centralization ensures SSOT.

**Q: What about third-party TypeVars?**
A: Only centralize framework-defined TypeVars. Third-party types (e.g., from typing_extensions) are imported as-is.

**Q: Can I add new TypeVars?**
A: Yes, add them to `types.py` with documentation. Follow the naming convention and update `__all__`.

______________________________________________________________________

## Summary

Phase 4 completes the production readiness with:

- **Observability**: OpenTelemetry integration for production monitoring (extension-only)
- **Documentation**: Comprehensive API reference, examples, and guides
- **Performance**: Final profiling and optimization
- **Quality gates**: All phases validated against acceptance criteria
- **Release ready**: Framework ready for production deployment

This phase ensures the framework meets production-grade standards in 5 days.

**End of Phase 4 Implementation Guide**

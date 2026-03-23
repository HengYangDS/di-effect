# Implementation Roadmap and Optimization

- **Last Updated**: 2026-03-23
- **Status**: Active

Phased implementation plan (MVP through production), optimization strategy, and policy engine.

---

## 05 Implementation Guide

- **Version**: 7.0 (Refactored for clarity)

---

## Overview

This guide provides a **phased implementation roadmap** for the DI+Effect framework, breaking down
65-71 days of effort into four manageable phases.

**Total Effort Estimate**:

- Code implementation: 38 days
- Documentation work: 27-33 days
- **Total**: 65-71 days

---
## Implementation Principles

### Progressive Delivery

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  P1["Phase 1<br/>MVP"] --> P2["Phase 2<br/>Core"]
  P2 --> P3["Phase 3<br/>Adv"]
  P3 --> P4["Phase 4<br/>Prod"]
  classDef phase fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
  class P1,P2,P3,P4 phase
```

**Key Principles**:

1. **Incremental Delivery**: Each phase produces working functionality
1. **Test-First**: TDD with ≥95% line coverage, ≥90% branch coverage
1. **Documentation Alignment**: Update docs after each phase

**Risk Mitigation**: Phased approach enables early validation and course correction.

---
## Phase Roadmap

| Phase       | Duration | Focus                     | Document                                                                      |
| ----------- | -------- | ------------------------- | ----------------------------------------------------------------------------- |
| **Phase 1** | 10 days  | MVP - Basic DI            | [Phase 1: MVP Implementation - 10 Days](#05-phase-1-mvp-implementation---10-days)                     |
| **Phase 2** | 15 days  | Core Features - DI+Effect | [Phase 2: Core Features Implementation - 15 Days](#05-phase-2-core-features-implementation---15-days) |
| **Phase 3** | 8 days   | Advanced Features         | [Phase 3: Advanced Features Implementation - 8 Days](#05-phase-3-advanced-features-implementation---8-days)   |
| **Phase 4** | 5 days   | Production Ready          | [Phase 4: Production Ready Implementation - 5 Days](#05-phase-4-production-ready-implementation---5-days)  |

**Total**: 38 days code implementation

**Navigation**:

- [Phase 1: MVP Implementation - 10 Days](#05-phase-1-mvp-implementation---10-days)
- [Phase 2: Core Features Implementation - 15 Days](#05-phase-2-core-features-implementation---15-days)
- [Phase 3: Advanced Features Implementation - 8 Days](#05-phase-3-advanced-features-implementation---8-days)
- [Phase 4: Production Ready Implementation - 5 Days](#05-phase-4-production-ready-implementation---5-days)

---
## Quick Navigation

### By Goal

**"I want to start implementation"**: → Begin with [Phase 1: MVP](#05-phase-1-mvp-implementation---10-days) (Basic DI
container)

**"I need to understand the architecture"**: → Read
[Phase 2: Core Features](#05-phase-2-core-features-implementation---15-days) (Five-Layer Architecture)

**"I need optimization guidance"**: → See [Phase 3: Advanced Features](#05-phase-3-advanced-features-implementation---8-days)
(Compilation cache, diagnostics)

**"I need production checklist"**: → Check [Phase 4: Production Ready](#05-phase-4-production-ready-implementation---5-days)
(Observability, resilience)

### By Role

**New Implementer**:

- Start: Phase 1 scope + implementation tasks
- Time: 2 hours to understand, 10 days to implement

**Technical Lead**:

- Review: All phase scopes + deliverables
- Time: 1 hour overview, reference as needed

**Architect**:

- Focus: Phase 2 (architecture) + Phase 3 (optimization)
- Time: 3 hours deep dive

---
## Coverage Standards

All phases must meet these quality gates
([Guidelines: Context + Rationale (Docs
Mirror)](../../../rules/guidelines/context_rationale.md#quality)):

| Metric                    | Target | Description                    |
| ------------------------- | ------ | ------------------------------ |
| **Line Coverage**         | ≥95%   | Business logic must be covered |
| **Branch Coverage**       | ≥90%   | All if/else paths tested       |
| **Mutation Score**        | ≥80%   | Tests catch real bugs          |
| **Cyclomatic Complexity** | ≤10    | Keep functions simple          |

**Validation**: Run `RUN-10` (test gate) after each phase.

---
## Milestone Checkpoints

### Phase 1 Complete (Day 10)

- ✅ Basic DI container working
- ✅ Singleton + factory resolution
- ✅ Tests: 95% line, 90% branch
- ✅ Documentation: Core API docstrings

### Phase 2 Complete (Day 25)

- ✅ Five-layer architecture implemented
- ✅ Effect composition working
- ✅ Concurrency support complete
- ✅ Documentation: Architecture guide

### Phase 3 Complete (Day 33)

- ✅ Compilation cache optimized
- ✅ Lifecycle diagnostics enabled
- ✅ Advanced types supported
- ✅ Documentation: Optimization guide

### Phase 4 Complete (Day 38)

- ✅ Observability hooks integrated
- ✅ Resilience patterns tested
- ✅ Production runbooks written
- ✅ Documentation: Operations guide

**Final Validation**: All 24 SSOT policy checks passing (`RUN-01`).

---
## Related Documents

### Core Design

- [Layers & DSL](01_ARCHITECTURE_LAYERS.md) - Five-layer architecture overview
- [Core Types](02_TYPE_SYSTEM.md) - Type system specification
- [DI System](03_IMPLEMENTATION_REFERENCE.md#03-dependency-injection-system-implementation) - Dependency injection deep dive

### ADRs

- [ADR-001: Immutability](../adr/current/ADR-001-IMMUTABILITY.md)
- [ADR-002: Five-Layer Architecture](../adr/current/ADR-002-EFFECT_FIVE_LAYER.md)
- [ADR-013: Compilation & Caching](../adr/current/ADR-013-PROGRESSIVE_COMPILATION.md)

### Guides

- [Developer Cheatsheet](../guides/reference/02_DEVELOPER_CHEATSHEET.md)
- [Testing Strategy](03_IMPLEMENTATION_REFERENCE.md#03-testing-and-acceptance-standards)
- [Code Examples](../guides/usage/01_CODE_EXAMPLES.md)

---
## Document History

- **v7.0** (2026-02-20): Refactored into modular phase documents for clarity
- **v6.3** (2026-02-20): Consolidated from 35 ADR decisions
- **v6.0** (2026-02-18): Added extension contracts and Phase 4 details

---
## 05 Document Purpose

This document details the **Phase 1 MVP implementation**, covering the foundational 5 core modules
that establish the basic dependency injection framework. This phase takes 10 days and produces a
demonstrable minimum viable product.

---
## 05 Section Goal

> Implement minimum viable DI framework with 5 core modules and complete test suite

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph P1["P1"]
 direction LR
 E["exceptions/base 1d"] --> R["result/base 1.5d"]
 R --> REG["registry/reg 1d"]
 REG --> I["injector/core 2d"]
 I --> G["graph/core 2.5d"]
 G --> T["Tests+Docs 2d"]
 end
 classDef module fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 class E,R,REG,I,G,T module
```

### Diagram Key Points

1. **Dependency chain**: exceptions/base -> result/base -> registry/registry -> injector/core ->
   graph/core, implemented in order
1. **Core modules**: 5 foundation modules form the framework base, each taking 1-2.5 days
1. **Testing throughout**: Test immediately after each module implementation
1. **MVP goal**: Produce a demonstrable basic DI system in 10 days

**Key insight**: MVP establishes the framework foundation

---
## 05 Scope

| Module               | Functionality                      | Effort   |
| -------------------- | ---------------------------------- | -------- |
| exceptions/base.py   | Error base class (ADR-007)         | 1 day    |
| result/base.py       | Result[E, T] Monad                 | 1.5 days |
| registry/registry.py | Basic registry                     | 1 day    |
| injector/core.py     | Injector (SINGLETON/TRANSIENT)     | 2 days   |
| graph/core.py        | Topological sort + cycle detection | 2.5 days |
| Testing              | Core functionality tests           | 2 days   |

**Total**: 10 days

---
## 05 Implementation Tasks

### Day 1: exceptions/base.py - ADR-007

**Tasks**:

```python
## Define Error base class and extend framework exceptions
import hashlib
from typing import Any

class Error(Exception):
    def __init__(self, message: str, code: str = "DI000", **context: object) -> None:
        super().__init__(message)
        self.code = code
        self.context = dict(context)
        self.fingerprint = self._fingerprint()

    def _fingerprint(self) -> str:
        payload = (
            f"{self.code}:{self.__class__.__name__}:{sorted(self.context.items())}"
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]

    def with_context(self, **context: object) -> "Error":
        merged = dict(self.context)
        merged.update(context)
        return self.__class__(str(self), code=self.code, **merged)

class DependencyNotFoundError(Error):
    def __init__(self, dep_type: Any, path: Any, registry: Any) -> None:
        self.dep_type = dep_type
        self.path = path
        self.suggestions = self._suggest(dep_type, registry)
        message = f"Cannot resolve dependency: {dep_type}"
        super().__init__(
            message,
            code="DI001",
            dep_type=str(dep_type),
            path=path,
            suggestions=self.suggestions,
        )

    def _suggest(self, dep_type: Any, registry: Any) -> list:
        candidates = list(getattr(registry, "keys", lambda: [])())
        prefix = str(dep_type).lower()
        return [c for c in candidates if str(c).lower().startswith(prefix[:2])][:3]

## Test
def test_error_inheritance() -> Any:
    """Verify Error features"""
    error = Error("test", code="DI000", key="value")
    assert "key" in error.context
    error2 = error.with_context(foo="bar")
    assert "foo" in error2.context
    assert len(error.fingerprint) == 12
```

**Acceptance criteria**:

- [OK] All framework exceptions inherit from Error
- [OK] Spell check returns top 3 suggestions
- [OK] Test coverage >=95%

#### Day 2-2.5: result/base.py

**Tasks**:

```python
## Implement Success/Failure (Phase 1 simplified example, full implementation in ../03_IMPLEMENTATION_REFERENCE.md, section "03 Core Type Implementation Appendix")
from typing import Generic, TypeVar, Any
from di_effect_compat.attrs import frozen

E = TypeVar("E", bound=Exception)
T = TypeVar("T")

@frozen  # ADR-001
class Success(Generic[E, T]):
    value: T

    def map(self, f: Any) -> Any:
        return Success(f(self.value))

    def flat_map(self, f: Any) -> Any:
        return f(self.value)

def value_or_raise(result: Any) -> Any:
    def raise_error(error: Any) -> Any:
        raise error

    return result.fold(raise_error, lambda value: value)

## Monad law tests
def test_left_identity() -> Any:
    """Success(a).flat_map(f) == f(a)"""

    def f(x: Any) -> Any:
        return Success(x * 2)

    assert value_or_raise(Success(10).flat_map(f)) == value_or_raise(f(10))

def test_right_identity() -> Any:
    """m.flat_map(Success) == m"""
    m = Success(42)
    assert value_or_raise(m.flat_map(Success)) == value_or_raise(m)
```

**Acceptance criteria**:

- [OK] Pass all Monad law tests
- [OK] map/flat_map type signatures correct
- [OK] unwrap/expect behavior correct; Failure raises UnwrapError carrying Result; fold for explicit
  deconstruction

#### Day 3-4: registry/registry.py + injector/core.py

**Tasks**:

```python
from typing import Any
from di_effect_compat.map_backend import map_backend
from di_effect_compat.attrs import frozen
from enum import Enum

from di_effect_core.exceptions.missing import DependencyNotFoundError

class Scope(Enum):
    SINGLETON = "singleton"
    TRANSIENT = "transient"

@frozen(slots=True)
class Registration:
    factory: object
    scope: Scope

## registry/registry.py
class Registry:
    def __init__(self) -> None:
        self._registrations = map_backend()  # ADR-029
        self._version = 0

    def register(
        self, dep_type: Any, factory: Any, scope: Any = Scope.SINGLETON
    ) -> Any:
        self._registrations = self._registrations.set(
            dep_type, Registration(factory, scope)
        )
        self._version += 1

## injector/core.py
class Injector:
    def resolve(self, dep_type: Any) -> Any:
        registration = self._registry.get(dep_type)
        if registration is None:
            raise DependencyNotFoundError(dep_type)
        if registration.scope == Scope.SINGLETON:
            return self._get_or_create_singleton(dep_type, registration)
        return registration.factory()
```

**Test**:

```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

class Database:
    pass

class Logger:
    pass

def test_singleton_scope() -> Any:
    injector = Injector()
    injector.register(Database, lambda: Database())
    assert injector.resolve(Database) is injector.resolve(Database)

def test_transient_scope() -> Any:
    injector = Injector()
    injector.register(Logger, lambda: Logger(), Scope.TRANSIENT)
    assert injector.resolve(Logger) is not injector.resolve(Logger)
```

**Acceptance criteria**:

- [OK] SINGLETON/TRANSIENT work correctly
- [OK] Version management increments correctly
- [OK] Unregistered dependency raises DependencyNotFoundError

#### Day 5-7: graph/core.py

**Tasks**:

```python
## Day 5-6: Basic graph structure + topological sort
from typing import Any, Dict, List, Set
from graphlib import CycleError, TopologicalSorter

try:
    import networkx as nx
except ImportError:  # optional dependency
    nx = None

class DependencyGraph:
    def __init__(self) -> None:
        self._edges: Dict[Any, Set[Any]] = {}

    def add_edge(self, dependent: Any, dependency: Any) -> None:
        self._edges.setdefault(dependent, set()).add(dependency)
        self._edges.setdefault(dependency, set())

    def topological_sort(self) -> List[Any]:
        return list(TopologicalSorter(self._edges).static_order())

    # Day 7: Cycle detection (graphlib default)
    def detect_cycles(self) -> List[List[Any]]:
        try:
            list(TopologicalSorter(self._edges).static_order())
            return []
        except CycleError as exc:
            return [list(exc.args[1])]

    def detect_all_cycles(self) -> List[List[Any]]:
        if nx is None:
            return []
        graph = nx.DiGraph(self._edges)
        return list(nx.simple_cycles(graph))
```

> **Tip**: graphlib is the default for topological sort and deterministic cycle detection; networkx
> is optional for full cycle enumeration.

**Test**:

```python
from typing import Any
from di_effect_core.graph.core import DependencyGraph

def test_topological_sort() -> Any:
    class A:
        pass

    class B:
        pass

    class C:
        pass

    graph = DependencyGraph()
    graph.add_edge(A, B)
    graph.add_edge(B, C)
    sorted_nodes = graph.topological_sort()
    assert sorted_nodes.index(A) < sorted_nodes.index(B)

def test_cycle_detection() -> Any:
    class A:
        pass

    class B:
        pass

    class C:
        pass

    graph = DependencyGraph()
    graph.add_edge(A, B)
    graph.add_edge(B, C)
    graph.add_edge(C, A)
    assert len(graph.detect_cycles()) == 1
```

**Acceptance criteria**:

- [OK] Topological sort O(V+E)
- [OK] Detect a deterministic cycle path (graphlib); enumerate all cycles when networkx is available
- [OK] Integrated into Injector.resolve()

#### Day 8-10: Integration Tests

**Tasks**:

```python
## End-to-end tests
from typing import Any
import pytest

from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.injector.core import Injector

class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

class Cache:
    pass

class UserService:
    def __init__(self, db: Database, cache: Cache) -> None:
        self.db = db
        self.cache = cache

class A:
    def __init__(self, b: "B") -> None:
        self.b = b

class B:
    def __init__(self, c: "C") -> None:
        self.c = c

class C:
    def __init__(self, a: A) -> None:
        self.a = a

def test_complete_di_flow() -> Any:
    """Complete DI flow"""
    injector = Injector()
    injector.register(Database, lambda: Database("conn"))
    injector.register(Cache, lambda: Cache())
    injector.register(
        UserService,
        lambda: UserService(
            db=injector.resolve(Database),
            cache=injector.resolve(Cache),
        ),
    )

    service = injector.resolve(UserService)
    assert isinstance(service.db, Database)
    assert service is injector.resolve(UserService)  # Singleton

def test_circular_dependency_detection() -> Any:
    """Circular dependency detection A -> B -> C -> A"""
    injector = Injector()
    injector.register(A, lambda: A(injector.resolve(B)))
    injector.register(B, lambda: B(injector.resolve(C)))
    injector.register(C, lambda: C(injector.resolve(A)))

    with pytest.raises(DependencyCycleError) as exc:
        injector.resolve(A)
        assert "A -> B -> C -> A" in str(exc.value)
```

**Acceptance criteria**:

- [OK] Pass all integration tests
- [OK] Coverage >=95%
- [OK] MVP demonstrable

---
## 05 Phase 1 Deliverables

| Deliverable   | Description                 |
| ------------- | --------------------------- |
| Working code  | 5 core modules (~400 lines) |
| Test suite    | 30+ test cases              |
| Example code  | examples/core/basic_di.py   |
| Documentation | README.md + API docs        |

**Demo script**:

```python
## examples/core/basic_di.py
from typing import Any
from di_effect_core.injector.core import Injector

class Database:
    def query(self, sql: Any) -> Any:
        return f"Result: {sql}"

class UserService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def get_user(self, user_id: Any) -> Any:
        return self.db.query(f"SELECT * WHERE id={user_id}")

## Configure DI
injector = Injector()
injector.register(Database, lambda: Database())
injector.register(UserService, lambda: UserService(injector.resolve(Database)))

## Use
service = injector.resolve(UserService)
user_row = service.get_user(123)
_ = user_row
```

---
## 05 Summary

Phase 1 establishes the foundational MVP with:

- **Core error handling** with contextual information and spell-checking
- **Result monad** for type-safe error handling
- **Registry system** with version tracking
- **Basic injector** supporting SINGLETON and TRANSIENT scopes
- **Dependency graph** with topological sort and cycle detection
- **Comprehensive tests** with >=95% coverage

This phase produces a working, demonstrable DI framework in 10 days.

### End of Phase 1 Implementation Guide

## 05 Phase 1: MVP Implementation - 10 Days

- **Version**: 6.3 Final
- **Parent**: [Implementation Guide](#05-implementation-guide)

### Section Index

This document is split into focused sections:

- [Navigation](#navigation)
- [Document Purpose](#document-purpose)
- [Section Goal](#section-goal)
- [Scope](#scope)
- [Implementation Tasks](#05-implementation-tasks)
- [Phase 1 Deliverables](#05-phase-1-deliverables)
- [Summary](#summary)

For cross-links and navigation, use the section index above.

---
## 05 Phase 2: Core Features Implementation - 15 Days

- **Version**: 6.3 Final
- **Parent**: [Implementation Guide](#05-implementation-guide)

### Navigation

- **Previous**: [Phase 1: MVP Implementation - 10 Days](#05-phase-1-mvp-implementation---10-days)
- **Next**: [Phase 3: Advanced Features Implementation - 8 Days](#05-phase-3-advanced-features-implementation---8-days)
- **Parent**: [Implementation Guide](#05-implementation-guide)
- **Related**:
  - [ADR-003](../adr/current/ADR-003-EFFECT_STANDARDIZATION.md) - Effect system decisions
  - [ADR-002](../adr/current/ADR-002-EFFECT_FIVE_LAYER.md) - Computation layer
  - [ADR-010](../adr/current/ADR-010-ASYNC_PROCESSING.md) - Async support
  - [ADR-012](../adr/current/ADR-012-THREAD_SAFETY.md) - Thread safety
  - [ADR-005](../adr/current/ADR-005-SCOPE_ABSTRACTION.md) - Scope management

### Document Purpose

This document details the **Phase 2 Core Features implementation**, covering the five-layer
architecture with async/threading support and REQUEST/SESSION scopes. This phase takes 15 days and
completes the core competency of the framework.

### Section Goal

> Complete five-layer architecture with async/threading support and REQUEST/SESSION scopes

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph W1["W1"]
 direction TB
 E["Effect 2d"] --> C["Comp 2d"]
 C --> A["AsyncInj 1d"]
 end
 subgraph W2["W2"]
 direction TB
 T["ThreadSafe 3d"] --> S["Scopes 2d"]
 end
 W1 --> W2
 classDef core fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 classDef conc fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class E,C,A core
 class T,S conc
```

#### Diagram Key Points

1. **Two-week structure**: Week 1 five-layer core (Effect/Computation/Async) + Week 2 concurrency
   (ThreadSafe/Scopes)
1. **Layered building**: Effect -> Computation -> AsyncInjector, progressive abstraction
1. **Concurrency safety**: ThreadSafeInjector ensures multi-threaded correctness
1. **Scope expansion**: Add REQUEST/SESSION scopes for web scenarios

**Key insight**: Five-layer + concurrency is the core competency

### Scope

| Module             | ADR | Effort |
| ------------------ | --- | ------ |
| Effect             | 003 | 2 days |
| Computation        | 002 | 2 days |
| AsyncInjector      | 010 | 1 day  |
| ThreadSafeInjector | 012 | 3 days |
| REQUEST/SESSION    | 005 | 2 days |
| Testing            | -   | 5 days |

**Total**: 15 days

### Key Tasks

#### Week 1: Five-Layer Architecture Core - L0-L2

##### Day 1-2: Effect (ADR-003)

**Purpose**: Implement the Effect monad for pure function composition with context and Result
handling.

```python
from typing import Callable, Generic, TypeVar, Any

from di_effect_compat.attrs import frozen
from di_effect_core.result.base import Result
from di_effect_core.types import R, E, T

U = TypeVar("U")

@frozen
class Effect(Generic[R, E, T]):
    """Pure function composition: ctx + Result"""

    _run: Callable[[R], Result[E, T]]

    def map(self, f: Callable[[T], U]) -> "Effect[R, E, U]":
        return Effect(lambda r: self._run(r).map(f))

    def flat_map(self, f: Callable[[T], "Effect[R, E, U]"]) -> "Effect[R, E, U]":
        def run(r: Any) -> Any:
            result = self._run(r)
            return result.flat_map(lambda t: f(t)._run(r))

        return Effect(run)
```

**Acceptance criteria**:

- [OK] Monad laws pass (left identity, right identity, associativity)
- [OK] Type signatures correct with generic parameters
- [OK] Integration with Result[E, T] works correctly

##### Day 3-4: Computation (ADR-002)

**Purpose**: Policy wrapper over Effect that carries dependency metadata and extension hooks.

> **Important**: Computation is a policy wrapper over Effect, not an FP abstraction. Use Effect for
> pure composition; Computation carries dependency metadata and extension hooks.

```python
import inspect
from typing import Callable, Dict, Any, Union, Generic, get_type_hints
from di_effect_compat.attrs import frozen, field
from di_effect_compat.cache import cached_property
from di_effect_compat.map_backend import (
    MapBackend,
    MapBackendSelection,
    map_backend,
    select_map_backend,
)
from di_effect_core.runtime.effect import Effect
from di_effect_core.result.base import Result
from di_effect_core.types import R, E, T

@frozen
class Computation(Generic[R, E, T]):
    """Policy wrapper over Effect + dependency metadata."""

    _fn: Callable[..., Union[T, Result[E, T]]]
    effect: Effect[R, E, T]
    map_backend_selection: MapBackendSelection = field(
        factory=lambda: select_map_backend("auto"),
        kw_only=True,
        repr=False,
    )
    metadata: MapBackend = field(factory=map_backend)

    @classmethod
    def from_function(
        cls, fn: Callable[..., Union[T, Result[E, T]]]
    ) -> "Computation[Dict[str, Any], E, T]":
        def _run(ctx: Dict[str, Any]) -> Result[E, T]:
            value = fn(**ctx)
            return value if isinstance(value, Result) else Result.success(value)

        return cls(_fn=fn, effect=Effect(_run))

    @cached_property
    def dep(self) -> MapBackend:
        """Extract dependency metadata from signature (cached)."""
        sig = inspect.signature(self._fn)
        hints = get_type_hints(self._fn)
        primitives = {int, float, str, bool, dict, list, tuple, set}
        deps: Dict[str, Any] = {}
        for name, param in sig.parameters.items():
            dep_type = hints.get(name, param.annotation)
            if dep_type in (inspect._empty, None):
                continue
            if dep_type in primitives:
                continue
            deps[name] = dep_type
        return map_backend(deps, selection=self.map_backend_selection)
```

**Key features**:

- **Dependency extraction**: Automatically extracts dependencies from function signatures
- **Metadata carrier**: Extends Effect with additional metadata for framework use
- **Cached properties**: Uses `@cached_property` for efficient dependency analysis
- **Primitive filtering**: Excludes primitive types from dependency injection

**Acceptance criteria**:

- [OK] Dependency extraction works with type hints
- [OK] Primitive types correctly filtered out
- [OK] Metadata preserved through composition
- [OK] Integration with Effect layer complete

##### Day 5: AsyncInjector (ADR-010)

**Purpose**: Extend Injector with async resolution and parallel dependency gathering.

```python
from typing import Any
import asyncio

from di_effect_core.injector.core import Injector

class AsyncInjector(Injector):
    async def resolve_async(self, dep_type: Any) -> Any:
        registration = self._registry.get(dep_type)
        if asyncio.iscoroutinefunction(registration.factory):
            return await registration.factory()
        return registration.factory()

    async def run_async(self, computation: Any) -> Any:
        # Parallel resolution of independent dependencies
        dep = computation.dep
        names = list(dep.keys())
        tasks = [self.resolve_async(dep[name]) for name in names]
        values = await asyncio.gather(*tasks)
        ctx = dict(zip(names, values))
        return computation.effect.run(ctx)
```

**Key features**:

- **Async resolution**: Supports async factory functions
- **Parallel gathering**: Uses `asyncio.gather` for concurrent dependency resolution
- **Performance**: Reduces latency by resolving independent dependencies in parallel

**Acceptance criteria**:

- [OK] Async factories work correctly
- [OK] Parallel resolution provides speedup (validated against performance targets)
- [OK] Error handling preserves async stack traces

#### Week 2: Concurrency Support

##### Day 6-8: ThreadSafeInjector (ADR-012)

**Purpose**: Ensure thread-safe operations with proper locking.

```python
from typing import Any
import threading

from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

class ThreadSafeInjector(Injector):
    def __init__(self) -> None:
        super().__init__()
        self._lock = threading.RLock()

    def resolve(self, dep_type: Any) -> Any:
        with self._lock:
            return super().resolve(dep_type)

    def register(
        self, dep_type: Any, factory: Any, scope: Any = Scope.SINGLETON
    ) -> Any:
        with self._lock:
            super().register(dep_type, factory, scope)
```

**Test suite**:

```python
from typing import Any
import threading
from di_effect_core.injector.threading import ThreadSafeInjector

class Counter:
    pass

def test_thread_safety() -> Any:
    injector = ThreadSafeInjector()
    injector.register(Counter, lambda: Counter())
    results = []
    lock = threading.Lock()

    def resolve_many() -> Any:
        for _ in range(100):
            value = injector.resolve(Counter)
            with lock:
                results.append(value)

    threads = [threading.Thread(target=resolve_many) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # All should be same singleton
    assert len(set(id(r) for r in results)) == 1
```

**Key considerations**:

- **RLock usage**: Allows reentrant locking for nested resolution
- **Performance**: Minimal overhead for single-threaded use
- **Testing**: 100-thread stress test ensures correctness

**Acceptance criteria**:

- [OK] 100-thread stress test passes
- [OK] No race conditions detected
- [OK] Singleton scope maintains identity across threads

##### Day 9-10: REQUEST/SESSION Scopes (ADR-005)

**Purpose**: Implement web-friendly scoping with context isolation.

```python
from typing import Any, Optional
import contextvars
from contextlib import asynccontextmanager, contextmanager

from di_effect_compat import attrs
from di_effect_compat.map_backend import map_backend
from di_effect_core.scope.context import ScopeContext

@attrs.frozen
class SessionToken:
    _state: "_SessionState" = attrs.field(alias="_state")

    @property
    def scope(self) -> ScopeContext:
        return self._state.scope

@attrs.mutable
class _SessionState:
    scope: ScopeContext

class ScopeManager:
    def __init__(self) -> None:
        self._singletons = map_backend()
        self._request_var = contextvars.ContextVar(
            "request_scope",
            default=None,
        )
        self._session_var = contextvars.ContextVar(
            "session_scope",
            default=None,
        )

    def new_session(self, **bindings: Any) -> SessionToken:
        parent_state = self._session_var.get()
        parent_scope = parent_state.scope if parent_state is not None else None
        scope_context = ScopeContext(_parent=parent_scope)
        for key, value in bindings.items():
            scope_context = scope_context.set(key, value)
        return SessionToken(_SessionState(scope=scope_context))

    @contextmanager
    def bind_session(self, token: SessionToken) -> Any:
        token_var = self._session_var.set(token._state)
        try:
            yield token._state.scope
        finally:
            self._session_var.reset(token_var)

    @asynccontextmanager  # ADR-008
    async def request_scope(self, **bindings: Any) -> Any:
        parent = self._request_var.get()
        scope_context = ScopeContext(_parent=parent)
        for key, value in bindings.items():
            scope_context = scope_context.set(key, value)
        token = self._request_var.set(scope_context)
        try:
            yield
        finally:
            self._request_var.reset(token)
            await self._cleanup()

    @asynccontextmanager  # ADR-008
    async def session_scope(self, **bindings: Any) -> Any:
        token = self.new_session(**bindings)
        with self.bind_session(token):
            try:
                yield
            finally:
                self.clear_session(token)
                await self._cleanup()

    def clear_session(self, token: Optional[SessionToken] = None) -> Any:
        state = token._state if token is not None else self._session_var.get()
        if state is None:
            return
        state.scope = ScopeContext()
```

**Key features**:

- **ContextVar isolation**: Uses Python's contextvars for async-safe context isolation
- **Nested scopes**: Supports parent-child scope relationships
- **Session tokens**: Explicit tokens for session management
- **Async context managers**: Proper cleanup with async context managers (ADR-008)

**Acceptance criteria**:

- [OK] REQUEST scope isolated per request
- [OK] SESSION scope shared across requests in same session
- [OK] Proper cleanup on scope exit
- [OK] Thread-safe and async-safe

### Phase 2 Deliverables

| Deliverable        | Description                |
| ------------------ | -------------------------- |
| Core modules       | 5 new modules (~600 lines) |
| Concurrency tests  | Thread + async test suite  |
| Example            | examples/core/async_di.py  |
| Performance report | Benchmark results          |

**Example usage**:

```python
## examples/core/async_di.py
import asyncio
import logging
from di_effect_core.injector.asyncio import AsyncInjector

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)

class Database:
    async def connect(self):
        await asyncio.sleep(0.1)  # Simulate async operation
        return self

class Cache:
    async def connect(self):
        await asyncio.sleep(0.1)
        return self

async def main():
    injector = AsyncInjector()
    injector.register(Database, lambda: Database().connect())
    injector.register(Cache, lambda: Cache().connect())

    # Parallel resolution
    db, cache = await asyncio.gather(
        injector.resolve_async(Database),
        injector.resolve_async(Cache),
    )

    logger.info("Connected: %s, %s", db, cache)

asyncio.run(main())
```

### Summary

Phase 2 establishes the core competency with:

- **Effect system** for pure functional composition
- **Computation layer** with dependency metadata
- **Async support** with parallel resolution
- **Thread safety** with proper locking
- **Advanced scoping** (REQUEST/SESSION) for web applications

This phase produces a production-ready core framework in 15 days.

#### End of Phase 2 Implementation Guide

## 05 Phase 3: Advanced Features Implementation - 8 Days

- **Version**: 6.3 Final
- **Parent**: [Implementation Guide](#05-implementation-guide)

### Navigation

- **Previous**: [Phase 2: Core Features Implementation - 15 Days](#05-phase-2-core-features-implementation---15-days)
- **Next**: [Phase 4: Production Ready Implementation - 5 Days](#05-phase-4-production-ready-implementation---5-days)
- **Parent**: [Implementation Guide](#05-implementation-guide)
- **Related**:
  - [ADR-013](../adr/current/ADR-013-PROGRESSIVE_COMPILATION.md) - Progressive compilation
  - [ADR-016](../adr/current/ADR-016-GLOBAL_CACHE.md) - Global cache
  - [ADR-006](../adr/current/ADR-006-CONSTRUCTOR_INJECTION.md) - Constructor injection
  - [ADR-033](../adr/current/ADR-033-DEPENDENCY_CYCLE_POLICY.md) - Lazy resolution
  - [Benchmark Guide](../guides/perf/01_BENCHMARKS.md) - Performance targets

### Document Purpose

This document details the **Phase 3 Advanced Features implementation**, covering performance
optimization through progressive compilation and developer experience improvements through
constructor injection, lazy resolution, and lifecycle management. This phase takes 8 days and
balances performance with usability.

### Section Goal

> Implement performance optimization (see `guides/perf/01_BENCHMARKS.md`) and developer experience
> improvements (constructor injection)

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph P["P"]
 direction TB
 C["Prog Compile 2d"]
 G["GlobalCache 1d"]
 end
 subgraph D["D"]
 direction TB
 I["Ctor Inject 1d"]
 L["Lazy[T] 2d"]
 H["Lifecycle+Diag 2d"]
 end
 P --> D
 classDef perf fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 classDef dev fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class C,G perf
 class I,L,H dev
```

#### Diagram Key Points

1. **Dual track**: Performance optimization (compilation+cache) and developer experience
   (injection+Lazy+diagnostics)
1. **Performance goal**: compilation speedup targets in `guides/perf/01_BENCHMARKS.md` + optional
   GlobalCache cross-instance sharing
1. **Experience improvements**: Constructor injection, Lazy cycle breaking, lifecycle management
1. **8 days total**: 3 days performance + 5 days experience, full advanced feature coverage

**Key insight**: Balance performance and experience

### Scope

| Feature                 | ADR     | Effort |
| ----------------------- | ------- | ------ |
| Progressive compilation | 013     | 2 days |
| GlobalCache             | 016     | 1 day  |
| Constructor injection   | 006     | 1 day  |
| Lazy[T]                 | B-3     | 2 days |
| Lifecycle+Diagnostics   | B-5,B-6 | 2 days |

**Total**: 8 days

### Key Tasks

#### Track 1: Performance Optimization (3 days)

##### Day 1-2: Progressive Compilation (ADR-013)

**Purpose**: Automatically compile frequently-used computations for faster execution.

**Key concept**: Start with interpretation, compile after threshold is reached, cache compiled
plans.

```python
from typing import Any

from di_effect_compat.attrs import frozen
from di_effect_core.compiler.core import ExecutionPlan, compile_execution_plan

def _comp_key(comp) -> object:
    return getattr(comp, "_fn", comp)

@frozen(slots=True)
class PlanCacheEntry:
    plan: ExecutionPlan
    compile_ms: float

class Injector:
    def run(self, comp: Any, **overrides: Any) -> Any:
        comp_key = _comp_key(comp)
        self._call_counts[comp_key] += 1

        # Check compiled plan
        entry = self._plan_cache.get(comp_key)
        if entry and entry.plan.is_valid(
            self._registry.get_global_version(), self._graph.get_version()
        ):
            return entry.plan.run(self, overrides)  # [OK] Fast path

        result = self._interpret(comp, **overrides)

        # Reach threshold -> compile
        if (
            self._config.auto_compile
            and self._call_counts[comp_key] >= self._config.compile_threshold
        ):
            plan = compile_execution_plan(
                comp,
                registry=self._registry,
                registry_version=self._registry.get_global_version(),
                graph_version=self._graph.get_version(),
            )
            self._plan_cache.put(comp_key, PlanCacheEntry(plan=plan, compile_ms=0.0))

        return result
```

**Progressive compilation workflow**:

1. **First calls**: Interpret the computation (slow but flexible)
1. **Threshold reached**: Compile to execution plan (one-time cost)
1. **Subsequent calls**: Execute compiled plan (fast path)
1. **Invalidation**: Recompile when registry/graph versions change

**Performance targets**:

| Scenario | Interpretation | Compiled | Speedup |
| -------- | -------------- | -------- | ------- |
| Simple   | 100 µs         | 10 µs    | 10x     |
| Complex  | 500 µs         | 50 µs    | 10x     |
| Deep     | 1000 µs        | 100 µs   | 10x     |

**Acceptance criteria**:

- [OK] Compilation threshold configurable
- [OK] Plan invalidation on registry/graph changes
- [OK] Speedup meets performance targets
- [OK] Memory overhead acceptable (\<10% for typical workloads)

##### Day 3: GlobalCache (ADR-016)

**Purpose**: Share compiled plans across injector instances (optional optimization).

**Use case**: Multiple injector instances in same process (e.g., per-request injectors sharing
common plans).

```python
from typing import Any, Optional
import threading
from di_effect_compat.map_backend import map_backend

class GlobalCache:
    """Thread-safe global cache for sharing plans across injectors."""

    _instance: Optional["GlobalCache"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "GlobalCache":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._plans = map_backend()
                    cls._instance._stats = {"hits": 0, "misses": 0}
        return cls._instance

    def get(self, key: Any) -> Optional[Any]:
        with self._lock:
            entry = self._plans.get(key)
            if entry:
                self._stats["hits"] += 1
            else:
                self._stats["misses"] += 1
            return entry

    def put(self, key: Any, value: Any) -> None:
        with self._lock:
            self._plans = self._plans.set(key, value)

    def clear(self) -> None:
        with self._lock:
            self._plans = map_backend()
            self._stats = {"hits": 0, "misses": 0}
```

**Trade-offs**:

- **Pros**: Memory savings when multiple injectors share plans, faster warmup for new injectors
- **Cons**: Additional locking overhead, complexity in cache invalidation
- **Recommendation**: Optional feature, disabled by default, enable for specific use cases

**Acceptance criteria**:

- [OK] Thread-safe access
- [OK] Hit/miss statistics tracking
- [OK] Memory bounded (LRU eviction if needed)
- [OK] Documented use cases and trade-offs

#### Track 2: Developer Experience (5 days)

##### Day 4: Constructor Injection (ADR-006)

**Purpose**: Enable automatic dependency injection from constructor type hints.

**Key feature**: Use `Inject[T]` marker to indicate injectable parameters.

```python
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject

class Database:
    pass

class Cache:
    pass

injector = Injector()
di = di.use(injector)

@di.register
class UserService:
    def __init__(self, db: Inject[Database], cache: Inject[Cache]) -> None:
        self.db = db
        self.cache = cache

## Automatic dependency resolution from type hints
service = injector.resolve(UserService)
_ = service

## Lazy[T] breaks cycles (ADR-033)
class OrderService:
    def __init__(self, user_service: Lazy[Inject["UserService"]]) -> None:
        self._user_service = user_service  # Not resolved yet
```

**Design decisions**:

1. **Explicit markers**: Use `Inject[T]` to distinguish injected from regular parameters
1. **Type hint extraction**: Use `inspect` and `get_type_hints` for parameter analysis
1. **Forward references**: Support string forward references for circular imports
1. **Lazy injection**: Combine with `Lazy[T]` for cycle breaking

**Acceptance criteria**:

- [OK] Type hints correctly extracted
- [OK] Forward references work
- [OK] Clear error messages for missing dependencies
- [OK] Integration with existing registration system

##### Day 5-6: Lazy[T] (ADR-033)

**Purpose**: Break circular dependencies with lazy resolution.

**Pattern**: Defer resolution until first access.

```python
from typing import Callable, Generic, Optional, TypeVar, Any

T = TypeVar("T")

class Lazy(Generic[T]):
    """Lazy wrapper for deferred resolution."""

    def __init__(self, factory: Callable[[], T]) -> None:
        self._factory = factory
        self._value: Optional[T] = None
        self._resolved = False

    def get(self) -> T:
        """Get the value, resolving if needed."""
        if not self._resolved:
            self._value = self._factory()
            self._resolved = True
        return self._value

    def is_resolved(self) -> bool:
        """Check if value has been resolved."""
        return self._resolved

    def __repr__(self) -> str:
        status = "resolved" if self._resolved else "unresolved"
        return f"Lazy({status})"
```

**Usage patterns**:

```python
## Pattern 1: Break circular dependencies
class ServiceA:
    def __init__(self, b: Lazy[Inject["ServiceB"]]) -> None:
        self._b = b

    def use_b(self) -> None:
        b = self._b.get()  # Resolve on demand
        b.do_something()

class ServiceB:
    def __init__(self, a: Inject[ServiceA]) -> None:
        self._a = a

## Pattern 2: Defer expensive initialization
class HeavyService:
    def __init__(
        self, config: Inject[Config], analytics: Lazy[Inject[Analytics]]
    ) -> None:
        self._config = config
        self._analytics = analytics  # Not initialized yet

    def track_event(self, event: str) -> None:
        # Only initialize analytics when first needed
        self._analytics.get().track(event)
```

**Acceptance criteria**:

- [OK] Breaks circular dependencies
- [OK] Thread-safe resolution
- [OK] Clear debugging (resolved status visible)
- [OK] Integration with Inject[T] markers

##### Day 7-8: Lifecycle Hooks + Diagnostics (ADR-005, Bonus ADRs B-5, B-6)

**Purpose**: Manage object lifecycle and provide debugging support.

**Lifecycle hooks**:

```python
from typing import Any, Protocol

class Lifecycle(Protocol):
    """Protocol for lifecycle-aware objects."""

    def __post_init__(self) -> Any:
        """Called after dependency injection."""
        ...

    def __pre_destroy__(self) -> Any:
        """Called before object destruction."""
        ...

## Example: Database connection pool
class DatabasePool:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn
        self.connection = None

    def __post_init__(self) -> Any:
        """Connect to database after injection."""
        self.connection = self._connect()

    def __pre_destroy__(self) -> Any:
        """Close connection before destruction."""
        if self.connection:
            self.connection.close()

    def _connect(self) -> Any:
        # Connection logic
        return object()
```

**Diagnostics support**:

```python
from typing import Any, List
from dataclasses import dataclass

@dataclass
class ResolutionTrace:
    """Trace of dependency resolution."""

    dep_type: type
    scope: str
    duration_ms: float
    children: List["ResolutionTrace"]

class DiagnosticInjector(Injector):
    """Injector with diagnostic capabilities."""

    def resolve_with_trace(self, dep_type: Any) -> tuple[Any, ResolutionTrace]:
        """Resolve and return resolution trace."""
        import time

        start = time.perf_counter()

        children = []
        instance = self._resolve_with_children(dep_type, children)

        duration = (time.perf_counter() - start) * 1000
        trace = ResolutionTrace(
            dep_type=dep_type,
            scope=self._get_scope(dep_type),
            duration_ms=duration,
            children=children,
        )
        return instance, trace
```

**Acceptance criteria**:

- [OK] Lifecycle hooks called in correct order
- [OK] Async cleanup support
- [OK] Diagnostic traces capture full resolution tree
- [OK] Minimal overhead when diagnostics disabled

### Phase 3 Deliverables

| Deliverable          | Description                      |
| -------------------- | -------------------------------- |
| Performance features | Compilation + GlobalCache        |
| DX features          | Constructor injection + Lazy[T]  |
| Lifecycle management | Post-init and pre-destroy hooks  |
| Diagnostics          | Resolution tracing and debugging |
| Performance results  | Performance validation           |
| Examples             | examples/advanced/\*.py          |

### Performance Validation

After Phase 3 completion, validate against performance targets:

- Compilation speedup: 10x for hot paths
- Memory overhead: \<10% for typical workloads
- Async speedup: 2-3x for independent dependencies

### Summary

Phase 3 adds advanced capabilities:

- **Performance**: Progressive compilation achieves 10x speedup for hot paths
- **Global caching**: Optional cross-instance plan sharing
- **Constructor injection**: Type-hint-based automatic dependency injection
- **Lazy resolution**: Break circular dependencies and defer expensive initialization
- **Lifecycle management**: Structured object initialization and cleanup
- **Diagnostics**: Deep resolution tracing for debugging

This phase balances raw performance with developer experience, producing a feature-complete
framework in 8 days.

#### End of Phase 3 Implementation Guide

---
## 05 Document Purpose

This document details the **Phase 4 Production Ready implementation**, covering monitoring
integration, complete documentation, performance tuning, and milestone checkpoints. This phase takes
5 days and prepares the framework for production deployment.

---
## 05 Section Goal

> Complete monitoring integration, documentation, and performance tuning to production-grade
> standards

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 M["Monitoring 2d"] --> D["Docs 2d"]
 D --> P["Perf Tuning 1d"]
 classDef prod fill:#fff8e1,stroke:#ffa000,stroke-width:2px,color:#212121
 class M,D,P prod
```

### Diagram Key Points

1. **Production triad**: Monitoring integration -> Complete documentation -> Performance tuning
1. **Monitoring first**: OpenTelemetry integration provides observability for production
   (extension-only)
1. **Documentation completeness**: API reference, examples, guides ensure usability
1. **Performance wrap-up**: Profiling analysis + final optimization for production-grade performance

**Key insight**: Monitoring, documentation, and performance are three pillars

---
## 05 Tasks

| Task                           | Effort | Content                  |
| ------------------------------ | ------ | ------------------------ |
| OpenTelemetry (extension-only) | 2 days | Plugin + tracing         |
| Complete documentation         | 2 days | API + examples + guides  |
| Performance tuning             | 1 day  | Profiling + optimization |

---
## 05 Implementation Details

### Day 1-2: OpenTelemetry Integration (ADR-015, extension-only)

**Purpose**: Provide production observability through OpenTelemetry integration.

**Important**: This is an **extension-only** feature, implemented in `di-effect-observability`
package, not in core.

```python
## extension-only: di-effect-observability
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

#### Day 3-4: Complete Documentation

**Purpose**: Provide comprehensive documentation for users and contributors.

##### Documentation Structure

| Document Type     | Content                                | Audience   |
| ----------------- | -------------------------------------- | ---------- |
| API Reference     | All public APIs with examples          | Developers |
| User Guide        | Getting started + common patterns      | Users      |
| Architecture      | Five-layer design + ADR decisions      | Advanced   |
| Performance Guide | Performance checks + optimization tips | Advanced   |
| Troubleshooting   | Common issues + solutions              | Support    |

##### Example Documentation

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
## examples/core/01_basic_usage.py
"""Basic dependency injection usage."""

import logging
from di_effect_core.injector.core import Injector

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)

## Define services
class Database:
    def query(self, sql: str) -> str:
        return f"Result: {sql}"

class UserService:
    def __init__(self, db: Database):
        self.db = db

## Setup DI container
injector = Injector()
injector.register(Database, lambda: Database())
injector.register(UserService, lambda: UserService(injector.resolve(Database)))

## Use services
service = injector.resolve(UserService)
logger.info(service.db.query("SELECT * FROM users"))
```

**Acceptance criteria**:

- [OK] API reference covers all public APIs
- [OK] 10+ working examples in examples/ directory
- [OK] Architecture guide documents five-layer design
- [OK] Performance guide includes profiling results
- [OK] Troubleshooting guide covers common issues

#### Day 5: Performance Tuning

**Purpose**: Final profiling and optimization for production-grade performance.

##### Profiling Workflow

```bash
## Run profiler on a representative test run
python -m cProfile -o profile.stats -m pytest tests/unit/di_effect_core

## Analyze results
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

##### Common Optimizations

**1. Cache compiled plans aggressively**:

```python
## Before: Compile on every N calls
if self._call_counts[comp_key] >= 10:
    self._compile(comp)

## After: Compile on first call if registry stable
if self._registry.is_stable and comp_key not in self._plan_cache:
    self._compile(comp)
```

**2. Reduce allocation in hot paths**:

```python
## Before: Create new dict every resolution
def resolve(self, dep_type):
    context = {"dep_type": dep_type, "timestamp": time.time()}
    return self._resolve_with_context(context)

## After: Reuse context object
def resolve(self, dep_type):
    self._context.dep_type = dep_type
    self._context.timestamp = time.time()
    return self._resolve_with_context(self._context)
```

**3. Optimize dependency graph traversal**:

```python
## Use cached topological sort instead of recomputing
@cached_property
def sorted_nodes(self):
    return self._topological_sort()
```

**Acceptance criteria**:

- [OK] Profiling identifies no obvious bottlenecks
- [OK] Performance checks meet target budgets
- [OK] Memory usage stable under load
- [OK] No performance regressions vs Phase 3

---
## 05 Milestone Checkpoints

### Phase Checklists

**Phase 1 (MVP)**:

Status note (2026-01-28): [OK] items verified in monorepo; remaining items are validation/release
tasks.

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

#### Quality Gates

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
## Required: Line >=95%, Branch >=90%
```

**3. Performance checks**:

- Required: No performance regression

**4. Documentation check**:

- RUN-01 for SSOT doc gates (or targeted SSOT-01..SSOT-19)

#### Risks and Mitigations

| Risk                                | Probability | Mitigation                              |
| ----------------------------------- | ----------- | --------------------------------------- |
| Concurrency bugs hard to reproduce  | Medium      | Increase test iterations, race detector |
| Performance targets not met         | Low         | Reserve buffer, phased optimization     |
| ADR decision changes                | Low         | Version management, quick rollback      |
| Dependency package breaking upgrade | Medium      | Lock versions, periodic testing         |

---
## 05 Implementation Summary

### Timeline Overview

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

#### Diagram Key Points (continued)

1. **Code track 38 days**: MVP(10) + Core(15) + Advanced(8) + Production(5)
1. **Progressive delivery**: Each phase produces working, demonstrable functionality
1. **Quality gates**: Each phase requires passing all quality checks before proceeding
1. **Risk controlled**: Phased approach allows early problem detection and course correction
1. **Documentation track**: 27-33 days in parallel to preserve doc alignment and auditability

**Key insight**: Phased delivery ensures quality and reduces risk

#### Complete Implementation Timeline

| Phase                        | Duration       | Key Deliverables              |
| ---------------------------- | -------------- | ----------------------------- |
| Phase 1: MVP                 | 10 days        | Basic DI, Result monad, graph |
| Phase 2: Core                | 15 days        | Five-layer, async, threading  |
| Phase 3: Advanced            | 8 days         | Compilation, Lazy, lifecycle  |
| Phase 4: Production          | 5 days         | Monitoring, docs, tuning      |
| **Code total**               | **38 days**    | Core implementation track     |
| **Documentation (parallel)** | **27-33 days** | API + examples + guides       |
| **Total effort**             | **65-71 days** | Code + documentation          |

#### Success Criteria

1. **Functional**: All ADR decisions implemented
1. **Quality**: Coverage >=95%, all tests pass
1. **Performance**: Compilation targets and thread-safe overhead within performance targets
1. **Documentation**: API reference, examples, guides complete
1. **Production**: Monitoring integrated, release ready

---
## 05 Observability Implementation Guide - ADR-011

### Core Principles

**Data-only output**: Framework core returns structured data objects; callers handle formatting and
output.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Core["Framework core"] --> Data["Data objects"] --> Caller["Caller code"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Core,Data,Caller step
```

**Key principle**: Core never prints; core returns data.

#### Implementation Patterns

##### Pattern 1: Development/Debug - Simple Formatting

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

##### Pattern 2: Production - Structured Logging

```python
import structlog
from di_effect_core.injector.core import Injector

logger = structlog.get_logger()
injector = Injector()
graph = injector.dependency_graph
stats = graph.get_statistics()
logger.info("graph_statistics", **stats.to_dict())
```

##### Pattern 3: Monitoring/APM Integration - extension-only

```python
## extension-only: di-effect-observability
from opentelemetry import metrics
from di_effect_core.injector.core import Injector

meter = metrics.get_meter("di_effect")
node_gauge = meter.create_gauge("di.graph.nodes")

injector = Injector()
graph = injector.dependency_graph
stats = graph.get_statistics()
node_gauge.set(stats.node_count)
```

#### Data Class Definitions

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
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "scope_distribution": self.scope_distribution,
            "is_dag": self.is_dag,
            "avg_dependencies": self.avg_dependencies,
            "max_dependencies": (
                {
                    "id": max_dep[0],
                    "name": max_dep[1],
                    "count": max_dep[2],
                }
                if max_dep
                else None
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
            "resolution_time_ms": self.resolution_time_ms,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "dependencies_resolved": self.dependencies_resolved,
            "compilation_time_ms": self.compilation_time_ms,
            "cache_hit_rate": hit_rate,
            "max_stack_depth": self.max_stack_depth,
            "graph_size": self.graph_size,
            "cache_pressure": self.cache_pressure,
            "singleton_count": self.singleton_count,
            "max_singletons": self.max_singletons,
        }
```

#### Testing Strategy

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

    assert captured.getvalue() == "", "Core should not print to stdout"
    assert stats.node_count >= 0
```

---
## 05 Type System Implementation Guide

### Overview

This guide covers the implementation of centralized type variable management (ADR-009).

**Goals**:

- Centralize all TypeVar definitions in `types.py`
- Eliminate scattered local TypeVar definitions
- Ensure type consistency across modules
- Enable automated lint checks

#### Creating types.py Core File

```python
## packages/di-effect-core/src/di_effect_core/types.py
"""
Centralized type variable definitions for di-effect-core.

This module is the SSOT for all TypeVars used in the framework.
Do not define TypeVars elsewhere; import from here.

ADR Reference: ADR-009 Type Variable Management
"""

from typing import TypeVar, Callable

## ============================================================
## Core Type Variables
## ============================================================

## Result type parameters
T = TypeVar("T")  # Success value type
T_co = TypeVar("T_co", covariant=True)  # Covariant success type
E = TypeVar("E", bound=Exception)  # Error type (bound to Exception)
E_co = TypeVar("E_co", bound=Exception, covariant=True)  # Covariant error type

## Effect type parameters
R = TypeVar("R")  # dependency/context type
R_contra = TypeVar("R_contra", contravariant=True)  # Contravariant environment

## DI type parameters
D = TypeVar("D")  # Dependency type
D_co = TypeVar("D_co", covariant=True)  # Covariant dependency type

## Generic utility types
K = TypeVar("K")  # Key type
V = TypeVar("V")  # Value type
V_co = TypeVar("V_co", covariant=True)  # Covariant value type

## Callable type parameters
P = TypeVar("P")  # Parameter type
U = TypeVar("U")  # Return/output type

## ============================================================
## Type Aliases (for complex signatures)
## ============================================================

## Factory function type
Factory = Callable[[], T]

## ============================================================
## Export list (explicit public API)
## ============================================================

__all__ = [
    # Core types
    "T",
    "T_co",
    "E",
    "E_co",
    # Effect types
    "R",
    "R_contra",
    # DI types
    "D",
    "D_co",
    # Utility types
    "K",
    "V",
    "V_co",
    # Callable types
    "P",
    "U",
    # Aliases
    "Factory",
]
```

#### Implementation Checklist

Status note (2026-01-28): core TypeVar registry is implemented; tooling tasks are optional and may
be added later.

- [OK] Create `packages/di-effect-core/src/di_effect_core/types.py` with canonical TypeVars
  (R/E/T/K/etc)
- [OK] Add `__all__` export list
- [OK] Migrate canonical TypeVar definitions into `types.py`
- [OK] Update imports in core modules to use canonical TypeVars
- [OK] Add pre-commit hook
- [OK] Add CI check
- [ ] Run RUN-90 and fix any issues
- [OK] Update documentation

#### FAQ

**Q: Why centralize TypeVars?** A: Scattered definitions lead to inconsistency (e.g., `T` with
different bounds in different modules), naming conflicts, and harder refactoring. Centralization
ensures SSOT.

**Q: What about third-party TypeVars?** A: Only centralize framework-defined TypeVars. Third-party
types (e.g., from typing_extensions) are imported as-is.

**Q: Can I add new TypeVars?** A: Yes, add them to `types.py` with documentation. Follow the naming
convention and update `__all__`.

---
## 05 Summary

Phase 4 completes the production readiness with:

- **Observability**: OpenTelemetry integration for production monitoring (extension-only)
- **Documentation**: Comprehensive API reference, examples, and guides
- **Performance**: Final profiling and optimization
- **Quality gates**: All phases validated against acceptance criteria
- **Release ready**: Framework ready for production deployment

This phase ensures the framework meets production-grade standards in 5 days.

### End of Phase 4 Implementation Guide

---
## 05 Phase 4: Production Ready Implementation - 5 Days

- **Version**: 6.3 Final
- **Parent**: [Implementation Guide](#05-implementation-guide)

### Section Index

This document is split into focused sections:

- [Navigation](#navigation)
- [Document Purpose](#document-purpose)
- [Section Goal](#section-goal)
- [Tasks](#05-tasks)
- [Implementation Details](#05-implementation-details)
- [Milestone Checkpoints](#milestone-checkpoints)
- [Implementation Summary](#05-implementation-summary)
- [Observability Implementation Guide -
  ADR-011](#05-observability-implementation-guide---adr-011)
- [Type System Implementation Guide](#05-type-system-implementation-guide)
- [Summary](#summary)

For cross-links and navigation, use the section index above.

---
## 06 Unified Optimization Strategy

- **Version**: 1.0

> **Section Goal**: Provide a dialectical, system-level optimization plan that deepens
> SSOT/MECE/DRY/SOLID while improving performance, testability, maintainability, observability,
> agility, convenience, and extensibility.

### Dialectical Analysis (Thesis → Antithesis → Synthesis)

> **Section Goal**: Expose core contradictions and synthesize stable architectural axioms.

| Tension                     | Thesis              | Antithesis            | Synthesis (Axiom)                               |
| --------------------------- | ------------------- | --------------------- | ----------------------------------------------- |
| Speed vs. Clarity           | Inline fast paths   | Abstractions slow     | **Kernelized fast paths + explicit plan cache** |
| Flexibility vs. Consistency | Many ad-hoc APIs    | Single strict API     | **Spec/Plan/Runner protocol with adapters**     |
| Observability vs. Overhead  | Trace everything    | Sampling loses detail | **Event envelope + sampling by policy**         |
| DX vs. Purity               | Convenience helpers | Semantic drift        | **Thin stdlib on core semantics**               |
| Extensibility vs. Stability | Plugin free-for-all | Rigid contracts       | **Small, versioned extension points**           |

### Kernelized Architecture (SSOT/MECE)

> **Section Goal**: Define a minimal, stable core and explicit extension lanes.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
  direction TB
  K["Kernel"]
  N["Normalize"]
  P["Policy"]
  S["Spec Plan"]
  R["Runner"]
  E["Event"]
 end
 subgraph Ext["Extensions"]
  direction TB
  Std["Stdlib"]
  Perf["Perf"]
  Obs["Observability"]
  Data["Data"]
 end
 K --> N --> P --> S --> R --> E
 S --> Std
 S --> Data
 R --> Perf
 E --> Obs
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class K,N,P,S,R,E layer1
 class Std,Perf,Obs,Data layer2
```

### Unified Mechanisms (SSOT Targets)

> **Section Goal**: Identify the small set of mechanisms that absorb duplication.

| Mechanism          | Scope                  | SSOT Target                       | Notes                     |
| ------------------ | ---------------------- | --------------------------------- | ------------------------- |
| `Normalize`        | All keys/types/names   | Single source of canonicalization | No local variants         |
| `Policy`           | Validation/constraints | Single rule engine                | Emits `Issue` only        |
| `Spec/Plan/Runner` | Build/compile/execute  | One protocol for all flows        | DI + Data + Orchestration |
| `Event`            | Logging/metrics/traces | One event envelope                | Policy-driven sampling    |

### Optimization Matrix (7 Dimensions)

> **Section Goal**: Map design moves to measurable outcomes.

| Dimension       | Design Move                    | Metric                     |
| --------------- | ------------------------------ | -------------------------- |
| Performance     | Cached plans + micro-ops       | p95 latency, alloc count   |
| Testability     | Pure cores + injected time/env | flaky rate, mutation score |
| Maintainability | Kernel + strict boundaries     | defect density             |
| Observability   | Event envelope + sampling      | trace coverage             |
| Agility         | Protocol-based adapters        | change lead time           |
| Convenience     | Thin stdlib helpers            | onboarding time            |
| Extensibility   | Versioned extension points     | plugin break rate          |

### Execution Plan (Phased)

> **Section Goal**: Provide a minimal-risk, maximal-impact rollout.

1. **Normalize Plane**: move all normalize logic into `core.normalize`, refactor callers.
1. **Policy Plane**: unify validators and metadata rules into one policy engine.
1. **Spec/Plan/Runner Plane**: one protocol for compilation/execution.
1. **Event Plane**: standardize event envelope and sampling policy.
1. **Perf Guards**: merge retry/bulkhead/timeout/circuit into guard chain.

### Guardrails (Non-Negotiables)

> **Section Goal**: Define hard constraints that preserve SSOT/MECE/DRY.

- **No re-export**: call the SSOT source directly.
- **No hidden state**: any implicit state must be injectable.
- **No duplicate normalize**: only `core.normalize`.
- **No duplicate issue creation**: only `validators.issue`.
- **No ad-hoc execution**: all execution through Spec/Plan/Runner.

### Risks and Mitigations

> **Section Goal**: make trade-offs explicit and testable.

| Risk                | Impact                  | Mitigation                   |
| ------------------- | ----------------------- | ---------------------------- |
| Over-generalization | Slow dev cycles         | Phase gates + minimal kernel |
| Over-abstraction    | Performance regressions | plan cache + profiling gates |
| Policy bloat        | Complex rules           | rule registry + audit tests  |

### Breaking Change Policy (Allowed)

> **Section Goal**: enforce clean cuts and avoid shim debt.

- Remove redundant wrappers; keep only SSOT implementations.
- Replace duplicated interfaces with protocol adapters.
- Eliminate backward shims; tests and integrations must follow the current surface.

### Acceptance Checklist

> **Section Goal**: the system is "done" when all checks pass.

- All normalization logic centralized.
- All validation issues created via `issue(...)`.
- All execution flows follow Spec/Plan/Runner.
- Observability uses a single event envelope.
- Perf guard chain replaces ad-hoc wrappers.

---
## 06 Policy Engine

- **Document Series**: 06 Optimization Strategy (Part 2/2)
- **Previous**: [Unified Optimization Strategy](#06-unified-optimization-strategy)
- **Next**: [Core Documents Index](README.md)
- **Reading Time**: 15 minutes

### Document Notes

This document defines the **policy engine** used to unify semantic validation under SSOT rules:

- **One rule engine** for all policy checks.
- **Injectable context** to avoid hidden state.
- **Shared issue model** (`di_effect_core.diagnostics.validation`) across core and extensions.

### Table of Contents

1. [Overview](#overview)
1. [Core primitives](#core-primitives)
1. [Evaluation flow](#evaluation-flow)
1. [Data metadata integration](#data-metadata-integration)
1. [Extension guidance](#extension-guidance)

### Overview

> **Section Goal**: Establish the policy engine as the SSOT for semantic validation rules.

| Goal              | Outcome                                                |
| ----------------- | ------------------------------------------------------ |
| **SSOT**          | All semantic validation routes through a single engine |
| **MECE**          | Rules are registered once and scoped explicitly        |
| **Injectability** | Policies are passed in, not hidden globals             |

### Core primitives

> **Section Goal**: Define the minimal API surface for policy evaluation.

| Primitive       | Role                  | Notes                                      |
| --------------- | --------------------- | ------------------------------------------ |
| `PolicyContext` | Inputs for evaluation | `data`, `scope`, `strict`, optional `meta` |
| `PolicyRule`    | Single rule unit      | Optional `scopes` filtering                |
| `PolicyEngine`  | Registry + executor   | Priority-ordered, stable iteration         |

### Evaluation flow

> **Section Goal**: Show the execution path from context to issues.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Ctx([Context]) --> Engine["Policy Engine"]
 Engine --> RuleA["Rule A"]
 Engine --> RuleB["Rule B"]
 RuleA --> Issues["Issues"]
 RuleB --> Issues
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#1e1b4b
 class Ctx,Issues terminal
 class Engine,RuleA,RuleB step
```

### Data metadata integration

> **Section Goal**: Explain how metadata semantics use the policy engine.

- `validate_metadata(...)` accepts an optional `policy_engine`.
- `DEFAULT_POLICY_ENGINE` is composed of scoped rules (pipeline + step).
- `validate_policy_semantics(...)` delegates to the engine and returns issues only.

### Extension guidance

> **Section Goal**: Provide a strict path for adding new policy rules.

1. Implement a rule as a pure function returning `ValidationIssue` items.
1. Register the rule on a `PolicyEngine` instance (avoid module globals).
1. Pass the engine explicitly to validation entry points.

```python
from di_effect_core.policy.context import PolicyContext
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.policy.rule import PolicyRule
from di_effect_core.diagnostics.validation import issue

def rule(ctx: PolicyContext):
    if ctx.data.get("feature.enabled") is True and not ctx.data.get("feature.owner"):
        return [issue("feature.owner is required", key="feature.owner")]
    return []

engine = PolicyEngine()
engine.register(PolicyRule(name="feature_owner", scopes=("pipeline",), handler=rule))
```

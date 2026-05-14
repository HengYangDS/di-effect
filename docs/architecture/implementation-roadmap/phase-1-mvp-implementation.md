---
Status: stable
Date: 2026-05-14
---

# Phase 1: MVP Implementation - 10 Days

- **Status**: Active reference (historical roadmap provenance)
- **Last Updated**: 2026-05-14
- **Reference map**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)
- **Back**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)

## Document Purpose

This document preserves the historical **Phase 1 MVP implementation** plan, covering the
foundational modules that established the basic dependency injection framework. The 10-day estimate
is retained as provenance; current implementation truth lives in package sources and package
READMEs.

---

## Section Goal

> Implement minimum viable DI framework with 5 core modules and complete test suite

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph P1["P1"]
 direction LR
 E["exceptions/base 1d"] --> R["result/base 1.5d"]
 R --> REG["registry/core 1d"]
 REG --> I["injector/variants/core 2d"]
 I --> G["graph/core 2.5d"]
 G --> T["Tests+Docs 2d"]
 end
 classDef module fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 class E,R,REG,I,G,T module
```

### Diagram Key Points

1. **Dependency chain**: exceptions/base -> result/base -> registry/core -> injector/variants/core
   -> graph/core, implemented in order
1. **Core modules**: 5 foundation modules form the framework base, each taking 1-2.5 days
1. **Testing throughout**: Test immediately after each module implementation
1. **MVP goal**: Produce a demonstrable basic DI system in 10 days

**Key insight**: MVP establishes the framework foundation

---

## Scope

| Module                    | Functionality                      | Effort   |
| ------------------------- | ---------------------------------- | -------- |
| exceptions/base.py        | Error base class (ADR-007)         | 1 day    |
| result/base.py            | Result[E, T] Monad                 | 1.5 days |
| registry/core.py          | Basic registry                     | 1 day    |
| injector/variants/core.py | Injector (SINGLETON/TRANSIENT)     | 2 days   |
| graph/core.py             | Topological sort + cycle detection | 2.5 days |
| Testing                   | Core functionality tests           | 2 days   |

**Total**: 10 days

---

## Implementation Tasks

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
## Implement Success/Failure (Phase 1 simplified example, full implementation in ../implementation-reference.md, section "03 Core Type Implementation Appendix")
from typing import Generic, TypeVar, Any
from di_effect_compat.runtime.attrs import frozen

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

#### Day 3-4: registry/core.py + injector/variants/core.py

**Tasks**:

```python
from typing import Any
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_compat.runtime.attrs import frozen
from enum import Enum

from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError


class Scope(Enum):
    SINGLETON = "singleton"
    TRANSIENT = "transient"


@frozen(slots=True)
class Registration:
    factory: object
    scope: Scope


## registry/core.py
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


## injector/variants/core.py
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
from di_effect_core.injector.variants.core import Injector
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
```

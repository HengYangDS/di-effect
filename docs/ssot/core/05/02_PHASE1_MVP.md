# 05 - Phase 1: MVP Implementation - 10 Days

- **Version**: 6.3 Final
- **Last Updated**: 2026-02-20
- **Status**: Extracted from Implementation Guide
- **Parent**: [01_IMPLEMENTATION_GUIDE.md](./01_IMPLEMENTATION_GUIDE.md)
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md)

______________________________________________________________________

## Navigation

- **Previous**: [01_IMPLEMENTATION_GUIDE.md - Implementation Principles](./01_IMPLEMENTATION_GUIDE.md#implementation-principles)
- **Next**: [03_PHASE2_CORE_FEATURES.md](./03_PHASE2_CORE_FEATURES.md)
- **Related**:
  - [../03/01_CORE_TYPES_IMPLEMENTATION.md](../03/01_CORE_TYPES_IMPLEMENTATION.md) - Full Result[E,T] implementation
  - [ADR-007](../../adr/ADR-007-EXCEPTIONS_IMPLEMENTATION.md) - Error handling decisions
  - [ADR-029](../../adr/ADR-029-MAPBACKEND_STRATEGY.md) - Immutable data structures

______________________________________________________________________

## Document Purpose

This document details the **Phase 1 MVP implementation**, covering the foundational 5 core modules that establish the basic dependency injection framework. This phase takes 10 days and produces a demonstrable minimum viable product.

______________________________________________________________________

## Section Goal

> Implement minimum viable DI framework with 5 core modules and complete test suite

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph P1["P1"]
 direction LR
 E["exceptions 1d"] --> R["result/core 1.5d"]
 R --> REG["registry 1d"]
 REG --> I["injector 2d"]
 I --> G["graph 2.5d"]
 G --> T["Tests+Docs 2d"]
 end
 classDef module fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 class E,R,REG,I,G,T module
```

### Diagram Key Points

1. **Dependency chain**: exceptions -> result/core -> registry -> injector -> graph, implemented in order
1. **Core modules**: 5 foundation modules form the framework base, each taking 1-2.5 days
1. **Testing throughout**: Test immediately after each module implementation
1. **MVP goal**: Produce a demonstrable basic DI system in 10 days

**Key insight**: MVP establishes the framework foundation

______________________________________________________________________

## 1. Scope

| Module         | Functionality                      | Effort   |
| -------------- | ---------------------------------- | -------- |
| exceptions.py  | Error base class (ADR-007)         | 1 day    |
| result/core.py | Result[E, T] Monad                 | 1.5 days |
| registry.py    | Basic registry                     | 1 day    |
| injector.py    | Injector (SINGLETON/TRANSIENT)     | 2 days   |
| graph.py       | Topological sort + cycle detection | 2.5 days |
| Testing        | Core functionality tests           | 2 days   |

**Total**: 10 days

______________________________________________________________________

## 2. Implementation Tasks

### Day 1: exceptions.py - ADR-007

**Tasks**:

```python
# 1. Define Error base class and extend framework exceptions
import hashlib
from typing import Any
class Error(Exception):
    def __init__(self, message: str, code: str = 'DI000', **context: object) -> None:
        super().__init__(message)
        self.code = code
        self.context = dict(context)
        self.fingerprint = self._fingerprint()

    def _fingerprint(self) -> str:
        payload = f"{self.code}:{self.__class__.__name__}:{sorted(self.context.items())}"
        return hashlib.sha256(payload.encode('utf-8')).hexdigest()[:12]

    def with_context(self, **context: object) -> 'Error':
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
            code='DI001',
            dep_type=str(dep_type),
            path=path,
            suggestions=self.suggestions,
        )

    def _suggest(self, dep_type: Any, registry: Any) -> list:
        candidates = list(getattr(registry, 'keys', lambda: [])())
        prefix = str(dep_type).lower()
        return [c for c in candidates if str(c).lower().startswith(prefix[:2])][:3]

# 2. Test
def test_error_inheritance() -> Any:
    """Verify Error features"""
    error = Error('test', code='DI000', key='value')
    assert 'key' in error.context
    error2 = error.with_context(foo='bar')
    assert 'foo' in error2.context
    assert len(error.fingerprint) == 12
```

**Acceptance criteria**:

- [OK] All framework exceptions inherit from Error
- [OK] Spell check returns top 3 suggestions
- [OK] Test coverage >=95%

### Day 2-2.5: result/core.py

**Tasks**:

```python
# 1. Implement Success/Failure (Phase 1 simplified example, full implementation in ../03/01_CORE_TYPES_IMPLEMENTATION.md)
from typing import Generic, TypeVar, Any
from di_effect_compat.attrs import frozen

E = TypeVar('E', bound=Exception)
T = TypeVar('T')

@frozen # ADR-001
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

# 2. Monad law tests
def test_left_identity() -> Any:
    """Success(a).flat_map(f) == f(a)"""
    def f(x: Any) -> Any: return Success(x * 2)
    assert value_or_raise(Success(10).flat_map(f)) == value_or_raise(f(10))

def test_right_identity() -> Any:
    """m.flat_map(Success) == m"""
    m = Success(42)
    assert value_or_raise(m.flat_map(Success)) == value_or_raise(m)
```

**Acceptance criteria**:

- [OK] Pass all Monad law tests
- [OK] map/flat_map type signatures correct
- [OK] unwrap/expect behavior correct; Failure raises UnwrapError carrying Result; fold for explicit deconstruction

### Day 3-4: registry.py + injector.py

**Tasks**:

```python
from typing import Any
from di_effect_compat.map_backend import map_backend
from di_effect_compat.attrs import frozen
from enum import Enum

from di_effect_core.exceptions.missing import DependencyNotFoundError

class Scope(Enum):
    SINGLETON = 'singleton'
    TRANSIENT = 'transient'

@frozen(slots=True)
class Registration:
    factory: object
    scope: Scope

# registry.py
class Registry:
    def __init__(self) -> None:
        self._registrations = map_backend() # ADR-029
        self._version = 0

    def register(self, dep_type: Any, factory: Any, scope: Any = Scope.SINGLETON) -> Any:
        self._registrations = self._registrations.set(
            dep_type,
            Registration(factory, scope)
        )
        self._version += 1

# injector.py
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

### Day 5-7: graph.py

**Tasks**:

```python
# Day 5-6: Basic graph structure + topological sort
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

> **Tip**: graphlib is the default for topological sort and deterministic cycle detection; networkx is optional for full cycle enumeration.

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

### Day 8-10: Integration Tests

**Tasks**:

```python
# End-to-end tests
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
    def __init__(self, b: 'B') -> None:
        self.b = b

class B:
    def __init__(self, c: 'C') -> None:
        self.c = c

class C:
    def __init__(self, a: A) -> None:
        self.a = a

def test_complete_di_flow() -> Any:
    """Complete DI flow"""
    injector = Injector()
    injector.register(Database, lambda: Database('conn'))
    injector.register(Cache, lambda: Cache())
    injector.register(UserService, lambda: UserService(
        db=injector.resolve(Database),
        cache=injector.resolve(Cache),
    ))

    service = injector.resolve(UserService)
    assert isinstance(service.db, Database)
    assert service is injector.resolve(UserService) # Singleton

def test_circular_dependency_detection() -> Any:
    """Circular dependency detection A -> B -> C -> A"""
    injector = Injector()
    injector.register(A, lambda: A(injector.resolve(B)))
    injector.register(B, lambda: B(injector.resolve(C)))
    injector.register(C, lambda: C(injector.resolve(A)))

    with pytest.raises(DependencyCycleError) as exc:
        injector.resolve(A)
        assert 'A -> B -> C -> A' in str(exc.value)
```

**Acceptance criteria**:

- [OK] Pass all integration tests
- [OK] Coverage >=95%
- [OK] MVP demonstrable

______________________________________________________________________

## 3. Phase 1 Deliverables

| Deliverable   | Description                 |
| ------------- | --------------------------- |
| Working code  | 5 core modules (~400 lines) |
| Test suite    | 30+ test cases              |
| Example code  | examples/core/basic_di.py   |
| Documentation | README.md + API docs        |

**Demo script**:

```python
# examples/core/basic_di.py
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

# Configure DI
injector = Injector()
injector.register(Database, lambda: Database())
injector.register(UserService, lambda: UserService(injector.resolve(Database)))

# Use
service = injector.resolve(UserService)
user_row = service.get_user(123)
_ = user_row
```

______________________________________________________________________

## Summary

Phase 1 establishes the foundational MVP with:

- **Core error handling** with contextual information and spell-checking
- **Result monad** for type-safe error handling
- **Registry system** with version tracking
- **Basic injector** supporting SINGLETON and TRANSIENT scopes
- **Dependency graph** with topological sort and cycle detection
- **Comprehensive tests** with >=95% coverage

This phase produces a working, demonstrable DI framework in 10 days.

**End of Phase 1 Implementation Guide**

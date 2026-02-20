# 05 - Implementation Guide

- **Version**: 6.3 Final (based on 35 ADR decisions, including extension contracts)
- **Date**: 2026-02-20
- **Status**: Complete
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## Document Notes

This document provides a **phased implementation roadmap**, breaking down 65-71 days of effort (code + documentation) into manageable iterations.

**Total effort** (based on ADR decisions):
- Code implementation: 38 days (phase totals below)
- Documentation work: 27-33 days (parallel track)
- Total effort: 65-71 days

---

## Table of Contents

1. [Implementation Principles](#1-implementation-principles)
2. [Phase 1: MVP (10 days)](#2-phase-1-mvp---10-days)
3. [Phase 2: Core Features (15 days)](#3-phase-2-core-features---15-days)
4. [Phase 3: Advanced Features (8 days)](#4-phase-3-advanced-features---8-days)
5. [Phase 4: Production Ready (5 days)](#5-phase-4-production-ready---5-days)
6. [Milestone Checkpoints](#6-milestone-checkpoints)

---

## 1. Implementation Principles

> **Section Goal**: Establish three implementation principles: incremental delivery, test-first, and documentation alignment

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 P1["Phase 1 Basic DI"] --> P2["Phase 2 DI+Effect"]
 P2 --> P3["Phase 3 Opt"]
 P3 --> P4["Phase 4 Production"]
 classDef phase fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 class P1,P2,P3,P4 phase
```

### Diagram Key Points

1. **Four-phase progression**: Basic DI -> DI+Effect -> Optimization -> Production
2. **Progressive evolution**: Each phase builds on the previous, avoiding big-bang integration
3. **Deliverability**: Each phase produces working functionality for early validation
4. **Risk control**: Phased implementation reduces technical risk and enables course correction

**Key insight**: Progressive delivery reduces risk
### 1.1 Incremental Delivery

**Principle**: Each phase produces working functionality
### 1.2 Test-First

**Coverage standards** (consistent with Guidelines):
| Metric          | Target | Description                    |
| --------------- | ------ | ------------------------------ |
| Line Coverage   | >=95%  | Business logic must be covered |
| Branch Coverage | >=90%  | All if/else paths              |
| Mutation Score  | >=80%  | Tests catch real bugs          |

**TDD workflow**:
```python
# 1. Write test
from typing import Any, Callable, Dict
class Database:
    pass

def test_resolve_singleton() -> Any:
    injector = Injector()
    injector.register(Database, lambda: Database())
    db1 = injector.resolve(Database)
    db2 = injector.resolve(Database)
    assert db1 is db2 # Singleton verification

# 2. Implement
class Injector:
    def __init__(self) -> None:
        self._providers: Dict[Any, Callable[[], Any]] = {}
        self._cache: Dict[Any, Any] = {}

    def register(self, dep_type: Any, provider: Callable[[], Any]) -> None:
        self._providers[dep_type] = provider

    def resolve(self, dep_type: Any) -> Any:
        if dep_type in self._cache:
            return self._cache[dep_type]
        provider = self._providers[dep_type]
        instance = provider()
        self._cache[dep_type] = instance
        return instance

# 3. Verify
# RUN-10 --pytest-args "test_injector.py --cov=packages/di-effect-core/src"
```

### 1.3 Documentation Alignment

Update documentation after each phase:

- API documentation (docstrings)
- Usage examples (examples/)
- Changelog (CHANGELOG.md)

---

## 2. Phase 1: MVP - 10 days

> **Section Goal**: Implement minimum viable DI framework with 5 core modules and complete test suite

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
2. **Core modules**: 5 foundation modules form the framework base, each taking 1-2.5 days
3. **Testing throughout**: Test immediately after each module implementation
4. **MVP goal**: Produce a demonstrable basic DI system in 10 days

**Key insight**: MVP establishes the framework foundation

### 2.1 Scope

| Module         | Functionality                      | Effort   |
| -------------- | ---------------------------------- | -------- |
| exceptions.py  | Error base class (ADR-007)         | 1 day    |
| result/core.py | Result[E, T] Monad                 | 1.5 days |
| registry.py    | Basic registry                     | 1 day    |
| injector.py    | Injector (SINGLETON/TRANSIENT)     | 2 days   |
| graph.py       | Topological sort + cycle detection | 2.5 days |
| Testing        | Core functionality tests           | 2 days   |

**Total**: 10 days

### 2.2 Implementation Tasks

#### Day 1: exceptions.py - ADR-007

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


#### Day 2-2.5: result/core.py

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


#### Day 3-4: registry.py + injector.py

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


#### Day 5-7: graph.py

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


#### Day 8-10: Integration Tests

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


### 2.3 Phase 1 Deliverables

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

---

## 3. Phase 2: Core Features - 15 days

> **Section Goal**: Complete five-layer architecture with async/threading support and REQUEST/SESSION scopes

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

### Diagram Key Points

1. **Two-week structure**: Week 1 five-layer core (Effect/Computation/Async) + Week 2 concurrency (ThreadSafe/Scopes)
2. **Layered building**: Effect -> Computation -> AsyncInjector, progressive abstraction
3. **Concurrency safety**: ThreadSafeInjector ensures multi-threaded correctness
4. **Scope expansion**: Add REQUEST/SESSION scopes for web scenarios

**Key insight**: Five-layer + concurrency is the core competency

### 3.1 Scope

| Module             | ADR | Effort |
| ------------------ | --- | ------ |
| Effect             | 003 | 2 days |
| Computation        | 002 | 2 days |
| AsyncInjector      | 010 | 1 day  |
| ThreadSafeInjector | 012 | 3 days |
| REQUEST/SESSION    | 005 | 2 days |
| Testing            | -   | 5 days |

**Total**: 15 days

### 3.2 Key Tasks

#### Week 1: Five-Layer Architecture Core - L0-L2

**Day 1-2: Effect (ADR-003)**
```python
from typing import Callable, Generic, TypeVar, Any

from di_effect_compat.attrs import frozen
from di_effect_core.result.core import Result
from di_effect_core.types import R, E, T

U = TypeVar('U')

@frozen
class Effect(Generic[R, E, T]):
    """Pure function composition: ctx + Result"""
    _run: Callable[[R], Result[E, T]]

    def map(self, f: Callable[[T], U]) -> 'Effect[R, E, U]':
        return Effect(lambda r: self._run(r).map(f))

    def flat_map(self, f: Callable[[T], 'Effect[R, E, U]']) -> 'Effect[R, E, U]':
        def run(r: Any) -> Any:
            result = self._run(r)
            return result.flat_map(lambda t: f(t)._run(r))
        return Effect(run)
```

**Day 3-4: Computation (ADR-002)**

Computation is a policy wrapper over Effect, not an FP abstraction. Use Effect for pure composition; Computation carries dependency metadata and extension hooks.

```python
import inspect
from typing import Callable, Dict, Any, Union, Generic, get_type_hints
from di_effect_compat.attrs import frozen, field
from di_effect_compat.cache import cached_property
from di_effect_compat.map_backend import MapBackend, map_backend
from di_effect_core.runtime.effect import Effect
from di_effect_core.result.core import Result
from di_effect_core.types import R, E, T

@frozen
class Computation(Generic[R, E, T]):
    """Policy wrapper over Effect + dependency metadata."""
    _fn: Callable[..., Union[T, Result[E, T]]]
    effect: Effect[R, E, T]
    metadata: MapBackend = field(factory=map_backend)

    @classmethod
    def from_function(cls, fn: Callable[..., Union[T, Result[E, T]]]) -> 'Computation[Dict[str, Any], E, T]':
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
        return map_backend(deps)
```

**Day 5: AsyncInjector (ADR-010)**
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

#### Week 2: Concurrency Support

**Day 6-8: ThreadSafeInjector (ADR-012)**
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

    def register(self, dep_type: Any, factory: Any, scope: Any = Scope.SINGLETON) -> Any:
        with self._lock:
            super().register(dep_type, factory, scope)
```

**Test**:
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

**Day 9-10: REQUEST/SESSION Scopes (ADR-005)**
```python
from typing import Any, Optional
import contextvars
from contextlib import asynccontextmanager, contextmanager

from di_effect_compat import attrs
from di_effect_compat.map_backend import map_backend
from di_effect_core.scope.context import ScopeContext

@attrs.frozen
class SessionToken:
    _state: '_SessionState' = attrs.field(alias='_state')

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
            'request_scope',
            default=None,
        )
        self._session_var = contextvars.ContextVar(
            'session_scope',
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

    @asynccontextmanager # ADR-008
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

    @asynccontextmanager # ADR-008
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

**Acceptance**:

- [OK] ThreadSafeInjector passes 100-thread test
- [OK] AsyncInjector concurrent speedup meets BENCHMARK_SPEC targets
- [OK] REQUEST/SESSION correctly isolated


### 3.3 Phase 2 Deliverables

| Deliverable        | Description                |
| ------------------ | -------------------------- |
| Core modules       | 5 new modules (~600 lines) |
| Concurrency tests  | Thread + async test suite  |
| Example            | examples/core/async_di.py  |
| Performance report | Benchmark results          |

---

## 4. Phase 3: Advanced Features - 8 days

> **Section Goal**: Implement performance optimization (see `guides/perf/01_BENCHMARKS.md`) and developer experience improvements (constructor injection)

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

### Diagram Key Points

1. **Dual track**: Performance optimization (compilation+cache) and developer experience (injection+Lazy+diagnostics)
2. **Performance goal**: compilation speedup targets in `guides/perf/01_BENCHMARKS.md` + optional GlobalCache cross-instance sharing
3. **Experience improvements**: Constructor injection, Lazy cycle breaking, lifecycle management
4. **8 days total**: 3 days performance + 5 days experience, full advanced feature coverage

**Key insight**: Balance performance and experience

### 4.1 Scope

| Feature                 | ADR     | Effort |
| ----------------------- | ------- | ------ |
| Progressive compilation | 013     | 2 days |
| GlobalCache             | 016     | 1 day  |
| Constructor injection   | 006     | 1 day  |
| Lazy[T]                 | B-3     | 2 days |
| Lifecycle+Diagnostics   | B-5,B-6 | 2 days |

**Total**: 8 days

### 4.2 Key Tasks

**Day 1-2: Progressive Compilation (ADR-013)**
```python
from typing import Any

from di_effect_compat.attrs import frozen
from di_effect_core.compiler.core import ExecutionPlan, compile_execution_plan

def _comp_key(comp) -> object:
    return getattr(comp, '_fn', comp)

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
        if entry and entry.plan.is_valid(self._registry.get_global_version(), self._graph.get_version()):
            return entry.plan.run(self, overrides) # [OK] Fast path

        result = self._interpret(comp, **overrides)

        # Reach threshold -> compile
        if self._config.auto_compile and self._call_counts[comp_key] >= self._config.compile_threshold:
            plan = compile_execution_plan(
                comp,
                registry=self._registry,
                registry_version=self._registry.get_global_version(),
                graph_version=self._graph.get_version(),
            )
            self._plan_cache.put(comp_key, PlanCacheEntry(plan=plan, compile_ms=0.0))

        return result
```

**Day 3: Constructor Injection (ADR-006)**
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
di.use(injector)

@di.register
class UserService:
    def __init__(self, db: Inject[Database], cache: Inject[Cache]) -> None:
        self.db = db
        self.cache = cache

# Automatic dependency resolution from type hints
service = injector.resolve(UserService)
_ = service

# Lazy[T] breaks cycles (ADR-033)
class OrderService:
    def __init__(self, user_service: Lazy[Inject['UserService']]) -> None:
        self._user_service = user_service # Not resolved yet
```

**Day 4-5: Lazy[T] + Lifecycle (ADR-033, ADR-005)**
```python
from typing import Callable, Generic, Optional, TypeVar, Any

T = TypeVar('T')

class Lazy(Generic[T]):
    def __init__(self, factory: Callable[[], T]) -> None:
        self._factory = factory
        self._value: Optional[T] = None

    def get(self) -> T:
        if self._value is None:
            self._value = self._factory()
            return self._value

# Lifecycle hooks
class DatabasePool:
    def __post_init__(self) -> Any:
        self.connect()

    def __pre_destroy__(self) -> Any:
        self.disconnect()
```

---

## 5. Phase 4: Production Ready - 5 days

> **Section Goal**: Complete monitoring integration, documentation, and performance tuning to production-grade standards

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
2. **Monitoring first**: OpenTelemetry integration provides observability for production (extension-only)
3. **Documentation completeness**: API reference, examples, guides ensure usability
4. **Performance wrap-up**: Profiling analysis + final optimization for production-grade performance

**Key insight**: Monitoring, documentation, and performance are three pillars

### 5.1 Tasks

| Task                           | Effort | Content                  |
| ------------------------------ | ------ | ------------------------ |
| OpenTelemetry (extension-only) | 2 days | Plugin + tracing         |
| Complete documentation         | 2 days | API + examples + guides  |
| Performance tuning             | 1 day  | Profiling + optimization |

**Day 1-2: OpenTelemetry (ADR-015, extension-only)**
```python
# extension-only: di-effect-observability
from typing import Any
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import hookimpl

class OpenTelemetryPlugin:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> Any:
        if event.name != 'di.resolve.start':
            return
        with self.tracer.start_span('di.resolve'):
            pass  # Tracing logic
```

**Day 3-4: Documentation** - API reference, 5 examples, performance guide, troubleshooting

**Day 5: Performance Tuning** - Profiling analysis, bottleneck optimization, final benchmark

---

## 6. Milestone Checkpoints

> **Section Goal**: Establish acceptance criteria, quality gates, and risk mitigation for each phase

### 6.1 Phase Checklists

**Phase 1 (MVP)**:

Status note (2026-01-28): [OK] items verified in monorepo; remaining items are validation/release tasks.

- [OK] All core modules implemented
- [OK] Test coverage >=95%
- [OK] MVP demo successful
- [OK] Code review passed

**Phase 2 (Core Features)**:

- [OK] Five-layer architecture complete
- [OK] Concurrency tests 100% pass
- [ ] Performance benchmarks met
- [OK] Documentation updated

**Phase 3 (Advanced Features)**:

- [ ] Compilation speedup meets BENCHMARK_SPEC targets
- [OK] All advanced features available
- [ ] Example code complete
- [ ] User feedback collected

**Phase 4 (Production Ready)**:

- [OK] Monitoring integration complete
- [OK] Documentation 100% complete
- [ ] Performance tuning complete
- [ ] Release ready

### 6.2 Quality Gates

Each phase completion must satisfy:

1. **Code quality**:
   ```bash
   RUN-90
   RUN-91
   RUN-92
   ```

2. **Test coverage**:
   ```bash
   RUN-94
   # Required: Line >=95%, Branch >=90%
   ```

3. **Performance benchmarks**:
   - Canonical runner: RUN-30 in [05_RUNBOOK_REGISTRY.md](../../guides/reference/05_RUNBOOK_REGISTRY.md).
   - Required: No performance regression.

4. **Documentation check**:
   - RUN-01 for SSOT doc gates (or targeted SSOT-01..SSOT-19).

### 6.3 Risks and Mitigations

| Risk                                | Probability | Mitigation                              |
| ----------------------------------- | ----------- | --------------------------------------- |
| Concurrency bugs hard to reproduce  | Medium      | Increase test iterations, race detector |
| Performance targets not met         | Low         | Reserve buffer, phased optimization     |
| ADR decision changes                | Low         | Version management, quick rollback      |
| Dependency package breaking upgrade | Medium      | Lock versions, periodic testing         |

---

## Summary

> **Section Goal**: Overview of 4-phase timeline and success criteria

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
2. **Progressive delivery**: Each phase produces working, demonstrable functionality
3. **Quality gates**: Each phase requires passing all quality checks before proceeding
4. **Risk controlled**: Phased approach allows early problem detection and course correction
5. **Documentation track**: 27-33 days in parallel to preserve doc alignment and auditability

**Key insight**: Phased delivery ensures quality and reduces risk

### Implementation Timeline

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
2. **Quality**: Coverage >=95%, all tests pass
3. **Performance**: Compilation targets in `guides/perf/01_BENCHMARKS.md`, thread-safe overhead within benchmark targets
4. **Documentation**: API reference, examples, guides complete
5. **Production**: Monitoring integrated, release ready

---

## Appendix A: Observability Implementation Guide - ADR-011

### A.1 Core Principles

**Data-only output**: Framework core returns structured data objects; callers handle formatting and output.

```text
+-----------------+ +------------------+ +-----------------+
| Framework Core | --> | Data Objects | --> | Caller Code |
| (no print) | | (dict/di_effect_compat.attrs.frozen)| | (print/log) |
+-----------------+ +------------------+ +-----------------+
```

**Key principle**: Core never prints; core returns data.

### A.2 Implementation Checklist

#### Phase 1: Core Data Objects

All diagnostic methods return structured data:

```python
# [OK] Correct: Return data
from typing import Any
from di_effect_core.graph.models import GraphStatistics

def get_statistics(self) -> 'GraphStatistics':
    cycles = self.detect_cycles()
    scope_counts = self._scope_distribution()
    avg_dependencies, max_dependencies = self._dependency_stats()
    return GraphStatistics(
        node_count=len(self._nodes),
        edge_count=len(self._edges),
        scope_distribution=scope_counts,
        is_dag=len(cycles) == 0,
        avg_dependencies=avg_dependencies,
        max_dependencies=max_dependencies,
    )

# [NO] Wrong: Print inside
def print_statistics(self) -> Any:
    # print(f"Nodes: {len(self._nodes)}") # FORBIDDEN
    pass
```

#### Phase 2: Data Class Definitions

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

#### Phase 3: Optional Formatters

```python
# Optional formatters (caller-side, not in core)
from di_effect_core.graph.models import GraphStatistics

def format_statistics_text(stats: GraphStatistics) -> str:
    return (
        f"Graph Statistics:\n"
        f" Nodes: {stats.node_count}\n"
        f" Edges: {stats.edge_count}\n"
        f" DAG: {stats.is_dag}"
    )

def format_statistics_markdown(stats: GraphStatistics) -> str:
    return (
        f"## Graph Statistics\n\n"
        f"| Metric | Value |\n"
        f"|--------|-------|\n"
        f"| Nodes | {stats.node_count} |\n"
        f"| Edges | {stats.edge_count} |\n"
    )
```

### A.3 Usage Patterns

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

#### Pattern 4: Test Assertions

```python
from typing import Any
def build_test_graph() -> Any:
    class _StubGraph:
        def get_statistics(self) -> Any:
            class _Stats:
                node_count = 5
                edge_count = 4
                is_dag = True
            return _Stats()
    return _StubGraph()

def test_graph_statistics() -> Any:
    graph = build_test_graph()
    stats = graph.get_statistics()

    assert stats.node_count == 5
    assert stats.edge_count == 4
    assert stats.is_dag
```

### A.4 Anti-Patterns - Forbidden

#### [NO] Anti-Pattern 1: print Inside Framework

```python
# FORBIDDEN
from typing import Any
class DependencyGraph:
    def analyze(self) -> Any:
        # print(f"Analyzing {len(self._nodes)} nodes") # [NO]
        return {'node_count': 0, 'edge_count': 0}
```

#### [NO] Anti-Pattern 2: logger Inside Framework

```python
# FORBIDDEN
from typing import Any
import logging

logger = logging.getLogger(__name__)

class Injector:
    def resolve(self, dep_type: Any) -> Any:
        logger.debug(f"Resolving {dep_type}") # [NO]
        return None
```

#### [NO] Anti-Pattern 3: Hidden Side Effects

```python
# FORBIDDEN
from typing import Any
class Registry:
    def register(self, dep_type: Any, factory: Any) -> Any:
        self._registrations[dep_type] = factory
        # print(f"Registered: {dep_type}") # [NO] Hidden side effect
        pass
```

### A.5 Implementation Priority

| Priority | Module          | Method              | Return Type            |
| -------- | --------------- | ------------------- | ---------------------- |
| P1       | DependencyGraph | get_statistics()    | GraphStatistics        |
| P1       | Injector        | get_metrics()       | ResolutionMetrics      |
| P2       | Registry        | get_registrations() | Sequence[Registration] |
| P2       | ScopeManager    | get_scope_info()    | ScopeInfo              |
| P3       | CompiledPlan    | get_plan_info()     | PlanInfo               |

### A.6 Testing Strategy

```python
from typing import Any
import io
import sys

from di_effect_core.graph.models import GraphStatistics
from di_effect_core.injector.core import Injector

class Database:
    pass

def build_test_graph() -> Any:
    class _StubGraph:
        def get_statistics(self) -> Any:
            return GraphStatistics(
                node_count=5,
                edge_count=4,
                is_dag=True,
                scope_distribution={'singleton': 5},
                max_dependencies=(5, 'UserService', 5),
            )
    return _StubGraph()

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

def test_statistics_structure() -> Any:
    """Verify statistics data structure."""
    graph = build_test_graph()
    stats = graph.get_statistics()

    # Type checks
    assert isinstance(stats, GraphStatistics)
    assert isinstance(stats.node_count, int)
    assert isinstance(stats.to_dict(), dict)

    # Serializable
    import json
    json.dumps(stats.to_dict()) # Should not raise
```

### A.7 Migration Guide

**Before** (with print):
```python
from typing import Any
class DependencyGraph:
    def print_stats(self) -> Any:
        # print(f"Nodes: {len(self._nodes)}")
        # print(f"Edges: {len(self._edges)}")
        pass
```

**After** (data-only):
```python
from di_effect_core.graph.models import GraphStatistics
from di_effect_core.injector.core import Injector

def format_statistics(stats: GraphStatistics) -> str:
    return (
        "Dependency Graph Statistics:\n"
        f"Nodes: {stats.node_count}\n"
        f"Edges: {stats.edge_count}\n"
        f"DAG: {stats.is_dag}"
    )

injector = Injector()
graph = injector.dependency_graph

class DependencyGraph:
    def get_statistics(self) -> GraphStatistics:
        return GraphStatistics(
            node_count=len(self._nodes),
            edge_count=len(self._edges),
            scope_distribution=self._scope_distribution(),
            is_dag=not self._detect_cycles(),
            avg_dependencies=self._avg_dependencies(),
            max_dependencies=self._max_dependencies(),
        )

# Caller code
stats = graph.get_statistics()
formatted = format_statistics(stats) # Caller decides output
```

### A.8 FAQ

**Q: Why not allow logging in core?**
A: Logging creates hidden dependencies (logger configuration) and makes testing harder. Data-only output keeps core pure and testable.

**Q: How to debug during development?**
A: Use the provided formatters or write custom ones. The data is always available; output method is caller's choice.

**Q: What about performance tracing?**
A: Use hooks (ADR-027) for instrumentation. Extensions like di-effect-observability integrate with OpenTelemetry.

---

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
from typing import TypeVar

# ============================================================
# Core Type Variables
# ============================================================

# Result type parameters
T = TypeVar('T') # Success value type
T_co = TypeVar('T_co', covariant=True) # Covariant success type
E = TypeVar('E', bound=Exception) # Error type (bound to Exception)
E_co = TypeVar('E_co', bound=Exception, covariant=True) # Covariant error type

# Effect type parameters
R = TypeVar('R') # dependency/context type
R_contra = TypeVar('R_contra', contravariant=True) # Contravariant environment

# DI type parameters
D = TypeVar('D') # Dependency type
D_co = TypeVar('D_co', covariant=True) # Covariant dependency type

# Generic utility types
K = TypeVar('K') # Key type
V = TypeVar('V') # Value type
V_co = TypeVar('V_co', covariant=True) # Covariant value type

# Callable type parameters
P = TypeVar('P') # Parameter type
U = TypeVar('U') # Return/output type

# ============================================================
# Type Aliases (for complex signatures)
# ============================================================

# Factory function type
from typing import Callable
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

### B.3 Do Not Re-export in \_\_init\_\_.py

Policy: avoid re-export layers across the ecosystem. Import symbols directly
from the defining module (SSOT). Example: `di_effect_core.result.core.Result`
instead of `di_effect_core.result.Result`.

```python
# src/di_effect_core/__init__.py

# [NO] WRONG: Re-exporting TypeVars pollutes namespace
# from .types import T, E, R # DON'T DO THIS

# [OK] CORRECT: Users import directly from types module
# from di_effect_core.types import T, E, R
```

### B.4 Migrating Existing TypeVar Definitions

#### Step 1: Find All Local Definitions

```bash
# Find all TypeVar definitions in the codebase
grep -rn "TypeVar(" src/ --include="*.py" | grep -v "types.py"
```

Example findings:
```text
src/di_effect_core/result/core.py:15: T = TypeVar('T')
src/di_effect_core/result/core.py:16: E = TypeVar('E', bound=Exception)
src/di_effect_core/effect/core.py:12: R = TypeVar('R')
```

#### Step 2: Batch Replace - Requires Manual Verification

**Before**:
```python
# src/di_effect_core/result/core.py
from typing import TypeVar, Generic

T = TypeVar('T') # Local definition
E = TypeVar('E', bound=Exception) # Local definition

class Result(Generic[E, T]):
    pass
```

**After**:
```python
# src/di_effect_core/result/core.py
from typing import Generic

from di_effect_core.types import T, E # Centralized import

class Result(Generic[E, T]):
    pass
```

#### Step 3: Verify Type Checking

```bash
# Run mypy to verify no type errors introduced
RUN-90

# Expected: No errors related to TypeVar usage
```

### B.5 Automated Check Tools

#### pre-commit hook Configuration

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: check-typevar-imports
        name: Check TypeVar imports (SSOT-13)
        entry: python -m scripts.checks.check_typevar_imports
        language: system
        pass_filenames: false
        args: [packages/di-effect-core/src/di_effect_core]
```

#### Check Script Implementation

```python
#!/usr/bin/env python
# scripts/checks/check_typevar_imports.py (SSOT-13)
"""
Lint script to ensure canonical TypeVars are imported from types.py.

Usage:
python -m scripts.checks.check_typevar_imports packages/di-effect-core/src/di_effect_core # SSOT-13

Exit codes:
0: All checks pass
1: Violations found
2: Usage error
"""
import ast
import sys
from pathlib import Path
from typing import Iterator, NamedTuple, List, Optional, Set

class Violation(NamedTuple):
    file: Path
    line: int
    name: str
    message: str

def _is_typevar_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name) and func.id == 'TypeVar':
        return True
    if isinstance(func, ast.Attribute) and func.attr == 'TypeVar':
        return True
    return False

def _extract_typevar_names(types_path: Path) -> Set[str]:
    try:
        source = types_path.read_text(encoding='utf-8')
        tree = ast.parse(source)
    except (OSError, SyntaxError, UnicodeDecodeError):
        return set()

    names: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and _is_typevar_call(node.value):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif isinstance(node, ast.AnnAssign) and _is_typevar_call(node.value):
            if isinstance(node.target, ast.Name):
                names.add(node.target.id)
    return names

def _find_types_path(paths: List[Path]) -> Optional[Path]:
    for path in paths:
        if path.is_file():
            if path.name == 'types.py':
                return path
            candidate = path.parent / 'types.py'
            if candidate.is_file():
                return candidate
        elif path.is_dir():
            candidate = path / 'types.py'
            if candidate.is_file():
                return candidate
    return None

def find_local_typevars(file_path: Path, canonical: Set[str], types_path: Path) -> Iterator[Violation]:
    """Find canonical TypeVar definitions outside types.py."""
    if file_path.resolve() == types_path.resolve():
        return

    try:
        source = file_path.read_text(encoding='utf-8')
        tree = ast.parse(source)
    except (SyntaxError, UnicodeDecodeError):
        return

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and _is_typevar_call(node.value):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in canonical:
                    yield Violation(
                        file=file_path,
                        line=node.lineno,
                        name=target.id,
                        message=f"Canonical TypeVar '{target.id}' should be imported from types.py",
                    )
        elif isinstance(node, ast.AnnAssign) and _is_typevar_call(node.value):
            if isinstance(node.target, ast.Name) and node.target.id in canonical:
                yield Violation(
                    file=file_path,
                    line=node.lineno,
                    name=node.target.id,
                    message=f"Canonical TypeVar '{node.target.id}' should be imported from types.py",
                )

def check_files(paths: List[str]) -> List[Violation]:
    """Check all Python files for violations."""
    violations: List[Violation] = []
    resolved_paths = [Path(path_str) for path_str in paths]
    types_path = _find_types_path(resolved_paths)
    if types_path is None:
        raise FileNotFoundError('types.py not found in provided paths')

    canonical = _extract_typevar_names(types_path)
    if not canonical:
        raise RuntimeError('Failed to load canonical TypeVars from types.py')

    for path in resolved_paths:
        if path.is_file() and path.suffix == '.py':
            violations.extend(find_local_typevars(path, canonical, types_path))
        elif path.is_dir():
            for py_file in path.rglob('*.py'):
                violations.extend(find_local_typevars(py_file, canonical, types_path))
    return violations

def main() -> int:
    if len(sys.argv) < 2:
        print('Usage: check_typevar_imports.py <path> [more-paths]', file=sys.stderr)
        return 2

    try:
        violations = check_files(sys.argv[1:])
    except (FileNotFoundError, RuntimeError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 2

    if violations:
        print(f"Found {len(violations)} TypeVar violation(s):\n")
        for v in violations:
            print(f" {v.file}:{v.line}: {v.message}")
        print("\nCanonical TypeVars should be defined in types.py and imported from there.")
        return 1

    print('OK: No canonical TypeVar violations found')
    return 0

if __name__ == '__main__':
    sys.exit(main())
```

### B.6 CI Integration

```yaml
# .github/workflows/ci.yml (excerpt)
jobs:
 lint:
 runs-on: ubuntu-latest
 steps:
 - uses: actions/checkout@v4

 - name: Set up Python
 uses: actions/setup-python@v5
 with:
 python-version: '3.12'

 - name: Check TypeVar imports
run: SSOT-13 # see runbook registry for canonical command

 - name: Type check
 run: RUN-90 # see runbook registry for canonical command
```

### B.7 Implementation Checklist

Status note (2026-01-28): core TypeVar registry is implemented; tooling tasks are optional and may be added later.

- [OK] Create `src/di_effect_core/types.py` with canonical TypeVars (R/E/T/K/etc)
- [OK] Add `__all__` export list
- [OK] Migrate canonical TypeVar definitions into `types.py`
- [OK] Update imports in core modules to use canonical TypeVars
- [OK] Add pre-commit hook
- [OK] Add CI check
- [ ] Run RUN-90 and fix any issues

**Continued**:
- [OK] Update documentation

### B.8 FAQ

**Q: Why centralize TypeVars?**
A: Scattered definitions lead to inconsistency (e.g., `T` with different bounds in different modules), naming conflicts, and harder refactoring. Centralization ensures SSOT.

**Q: What about third-party TypeVars?**
A: Only centralize framework-defined TypeVars. Third-party types (e.g., from typing_extensions) are imported as-is.

**Q: Can I add new TypeVars?**
A: Yes, add them to `types.py` with documentation. Follow the naming convention and update `__all__`.

**Q: What if mypy complains after migration?**
A: Check for variance mismatches (covariant vs invariant). Ensure the centralized TypeVar has the same bounds/variance as the original.

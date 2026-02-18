# Core Code Examples - Single Source of Truth - SSOT

- **Document version**: 1.5
- **Last updated**: 2026-02-01
- **Purpose**: Canonical code examples referenced by all design documents
- **Status**: Active
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## Usage Notes

This document is the **Single Source of Truth (SSOT)** for all canonical code examples referenced across the design docs.

### Reference Format

Other documents should reference this file like:

```markdown
Full example: see [CODE_EXAMPLES.md Section 1.1 Basic Dependency Injection](#11-basic-dependency-injection)
```

### Maintenance Rules

1. All code examples must be runnable
2. Every example includes complete type annotations
3. Every example has a corresponding test
4. When code changes, update all referencing documents

---

## 1. Basic Usage Examples

### 1.1 Basic Dependency Injection

- **Example ID**: `BASIC-DI-001`
- **Document references**: core/00/01_QUICK_START.md Section 3, core/02/01_CORE_TYPES_SPEC.md Section 1
```python
from typing import Dict, List
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.core import Result

injector = Injector()

# Define services
@injector.register
class UserService:
    def get(self, user_id: int) -> str:
        return f"User {user_id}"

@injector.register
class EmailService:
    def __init__(self) -> None:
        self.outbox: List[Dict[str, str]] = []

    def send(self, to: str, message: str) -> bool:
        self.outbox.append({'to': to, 'message': message})
        return True

# Compose services (auto-injected dependencies)
@di.injectable
def notify_user(
    user_service: Inject[UserService],
    email_service: Inject[EmailService],
    user_id: Param[int],
) -> Result[Exception, bool]:
    user = user_service.get(user_id)
    return Result.success(email_service.send(f"{user}@example.com", 'Hello!'))

# Run
result = injector.run(notify_user, user_id=123)
# result == Success(True)
```

**Key concepts**:
- `@injector.register` (or `@di.register` after `di.use`): Register injectable class components
- `@di.injectable`: Mark injectable functions (Computation policy wrapper)
- `injector.run()`: Entry point; auto-resolves and injects dependencies
- Return type: `Result[Exception, T]` (Success/Failure)


### 1.2 Scope Management

- **Example ID**: `SCOPE-001`
- **Document references**: core/00/01_QUICK_START.md Section 3, core/01/01_LAYERS_DSL.md Section 2
```python
from typing import List, Any
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.core import Result

injector = Injector()

# Singleton service (global shared)
@injector.register(scope=Scope.SINGLETON)
class Database:
    def __init__(self) -> None:
        self.initialized = True

    def query(self, sql: str) -> list:
        return [{'id': 1}]

# Request-scoped service (new per request)
@injector.register(scope=Scope.REQUEST)
class RequestContext:
    def __init__(self) -> None:
        self.request_id = id(self)

# Transient service (new per injection)
@injector.register(scope=Scope.TRANSIENT)
class Logger:
    def __init__(self) -> None:
        self.messages: List[str] = []

    def log(self, message: str) -> Any:
        self.messages.append(f"[{id(self)}] {message}")

@di.injectable
def process_request(
    db: Inject[Database],
    request_context: Inject[RequestContext],
    logger: Inject[Logger],
) -> Result[Exception, list]:
    logger.log(f"Processing request {request_context.request_id}")
    return Result.success(db.query('SELECT * FROM users'))

# Verify scope behavior
result1 = injector.run(process_request)
result2 = injector.run(process_request)
# Database: same instance (singleton)
# RequestContext: different instances (new REQUEST scope per run)
# Logger: new instance per injection
```

**Scope enum values**:

- `Scope.SINGLETON`: single instance for the entire app
- `Scope.REQUEST`: unique per scope (default scope = one Injector.run)
- `Scope.SESSION`: unique per session/tenant until cleared
- `Scope.TRANSIENT`: new instance per injection


### 1.3 Circular Dependency Handling - Lazy

- **Example ID**: `LAZY-001`
- **Document references**: core/03/03_UTILITIES.md Section 2, core/04/02_LIFECYCLE_DIAGNOSTICS.md Section 4
```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result

injector = Injector()

# Circular dependency scenario
@injector.register
class ServiceA:
    def __init__(self, b: Lazy[Inject['ServiceB']]) -> None: # deferred injection
        self.b = b

    def method_a(self) -> str:
        return f"A calls {self.b.get().method_b()}"

@injector.register
class ServiceB:
    def __init__(self, a: Lazy[Inject['ServiceA']]) -> None: # deferred injection
        self.a = a

    def method_b(self) -> str:
        return 'B'

@di.injectable
def use_services(a: Inject[ServiceA]) -> Result[Exception, str]:
    return Result.success(a.method_a())

# Run (Lazy breaks the cycle)
result = injector.run(use_services)
# result == Success('A calls B')
```

**Lazy mechanics**:

1. `Lazy[T]`: deferred proxy
2. `.get()`: resolves dependency on first access
3. Cycles are still detected during graph build

---

## 2. Effect Monad Examples

### 2.1 Effect Basics

- **Example ID**: `EFFECT-001`
- **Document references**: core/02/01_CORE_TYPES_SPEC.md Section 1, core/01/01_LAYERS_DSL.md Section 2
```python
from di_effect_core.runtime.effect import Effect
from di_effect_core.result.core import Result

# Create Effect
def divide(a: int, b: int) -> Effect[dict, ValueError, float]:
    if b == 0:
        return Effect(lambda _ctx: Result.failure(ValueError('Division by zero')))
    return Effect.pure(a / b)

# Compose Effects (flat_map)
def safe_divide_and_double(a: int, b: int) -> Effect[dict, ValueError, float]:
    return divide(a, b).flat_map(
        lambda x: Effect.pure(x * 2)
    )

# Run Effect
result = safe_divide_and_double(10, 2).run({})
# result == Success(10.0)

result_error = safe_divide_and_double(10, 0).run({})
# result_error == Failure(ValueError('Division by zero'))
```

**Effect operators**:

- `Effect.pure(x)`: create a successful Effect
- `Result.failure(e)`: create a failure result
- `.flat_map(f)`: monadic flat_map (chain)
- `.map(f)`: functor map
- `.run(ctx)`: execute Effect and get Result


### 2.2 Result Monad Operations

- **Example ID**: `RESULT-001`
- **Document references**: core/02/01_CORE_TYPES_SPEC.md Section 0
```python
from di_effect_core.result.core import Result

# Create Result
success: Result[ValueError, int] = Result.success(42)
failure: Result[ValueError, int] = Result.failure(ValueError('error'))

# Process with fold
def process(result: Result[ValueError, int]) -> str:
    return result.fold(
        on_success=lambda x: f"Got {x}",
        on_failure=lambda e: f"Error: {e}",
    )

success_text = process(success) # 'Got 42'
failure_text = process(failure) # 'Error: error'

# Chain operations
result = (
    Result.success(10)
    .map(lambda x: x * 2) # Success(20)
    .flat_map(lambda x: Result.success(x + 1)) # Success(21)
    .or_else(lambda e: Result.success(0)) # error recovery (not used here)
)
value = result.fold(lambda e: 0, lambda value: value) # 21
```

**Result operators (core)**:

- `Result.success(x)`: success value
- `Result.failure(e)`: failure value
- `.is_success()` / `.is_failure()`: explicit branching
- `.map()` / `.flat_map()` / `.map_error()` / `.or_else()`: core combinators
- `.fold(on_failure, on_success)`: explicit deconstruction
- `Result.sequence(results)` / `Result.traverse(items, f)`: batch composition (fail-fast)
- `.with_tracing()` / `.with_audit()`: observability and compliance context

**Continued**:
- `.unwrap()` / `.expect()`: explicit boundary (raise on failure)

**Result extensions (optional import)**:

- `di_effect_core.result.extensions`: map_or/map_or_else, apply, zip/zip_with, swap (only when Success holds Exception), ensure, inspect_success/inspect_failure

---

## 3. Advanced Feature Examples

### 3.1 Multi-Threading Concurrency

- **Example ID**: `CONCURRENT-001`
- **Document references**: core/00/02_EXAMPLES_FAQ.md Section 6, core/01/01_LAYERS_DSL.md Section 3
```python
from di_effect_core.injector.threading import ThreadSafeInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.core import Result
import threading
import time

injector = ThreadSafeInjector()

@injector.register(scope=Scope.SINGLETON)
class SharedCounter:
    def __init__(self) -> None:
        self._count = 0
        self._lock = threading.Lock()

    def increment(self) -> int:
        with self._lock:
            self._count += 1
            return self._count

@di.injectable
def worker(counter: Inject[SharedCounter], worker_id: Param[int]) -> Result[Exception, int]:
    time.sleep(0.1)
    return Result.success(counter.increment())

# Run with threads
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=10) as executor:
    futures = [
        executor.submit(injector.run, worker, worker_id=i)
        for i in range(10)
    ]
    results = [f.result() for f in futures]

values = sorted(result.value for result in results if result.is_success())
# values == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
```

**Thread-safety notes**:

- Use `ThreadSafeInjector` for thread-safe resolution
- Singletons need internal synchronization (e.g., Lock)
- Scope write paths are locked; read paths are lock-free


### 3.2 Async Execution

- **Example ID**: `ASYNC-001`
- **Document references**: core/00/02_EXAMPLES_FAQ.md Section 6, core/01/01_LAYERS_DSL.md Section 3
```python
from typing import List, Any
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.core import Result
import asyncio

async_injector = AsyncInjector()

class AsyncHttpClient:
    async def fetch(self, url: str) -> str:
        await asyncio.sleep(0.1) # simulate network I/O
        return f"Content from {url}"

async_injector.register(AsyncHttpClient, lambda: AsyncHttpClient())

@di.injectable
async def fetch_all(
    client: Inject[AsyncHttpClient],
    urls: Param[List[str]],
) -> Result[Exception, List[str]]:
    tasks = [client.fetch(url) for url in urls]
    return Result.success(await asyncio.gather(*tasks))

# Run async
async def run_async() -> Any:
    urls = ['http://a.com', 'http://b.com', 'http://c.com']
    result = await async_injector.run(fetch_all, urls=urls)
    # result.value == ['Content from http://a.com', 'Content from http://b.com', 'Content from http://c.com']
    _ = result
```

**Async support**:

- `async_injector.run()`: async entry point (awaitable Result)
- `@di.injectable`: can decorate async functions
- `asyncio.gather()`: concurrent execution of Effects


### 3.3 Constructor Injection

- **Example ID**: `CONSTRUCTOR-001`
- **Document references**: core/04/02_LIFECYCLE_DIAGNOSTICS.md Section 3, ADR-006
```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result

injector = Injector()

@injector.register
class ConfigLoader:
    def load(self) -> dict:
        return {'db_url': 'postgresql://localhost'}

# Constructor injection (auto-resolve __init__ parameters)
@injector.register
class DatabaseConnection:
    def __init__(self, config: Inject[ConfigLoader]) -> None:
        self.config = config.load()
        self.connected = True

    def query(self, sql: str) -> list:
        return [{'result': 'success'}]

@di.injectable
def use_database(db: Inject[DatabaseConnection]) -> Result[Exception, list]:
    return Result.success(db.query('SELECT 1'))

result = injector.run(use_database)
# result == Success([{'result': 'success'}])
```

**Advantages of constructor injection**:

- Explicit dependencies (declared in `__init__`)
- Immutability (fixed at construction time)
- Easier testing (mock the whole object)

---

## 4. Type System Examples

### 4.1 Computation Type

- **Example ID**: `COMPUTATION-001`
- **Document references**: core/02/01_CORE_TYPES_SPEC.md Section 2
```python
from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result

# Minimal instances for injection override examples
class Database:
    def insert(self, table: str, data: dict) -> str:
        return 'ok'

class Logger:
    def __init__(self) -> None:
        self.messages = []

    def log(self, message: str) -> None:
        self.messages.append(message)

db_instance = Database()
logger_instance = Logger()

# Define a Computation
def create_user_handler(db: Inject[Database], logger: Inject[Logger]) -> Result[Exception, str]:
    logger.log('Creating user')
    return Result.success(db.insert('users', {'name': 'Alice'}))

# Wrap as Computation (policy wrapper + metadata)
comp = Computation.from_function(create_user_handler)

# Inspect metadata
dep_snapshot = comp.dep # MapBackend snapshot {'db': Database, 'logger': Logger}
metadata_snapshot = comp.metadata # MapBackend snapshot

# Run Computation (via Injector)
injector = Injector()
result = injector.run(comp, db=db_instance, logger=logger_instance)
outcome = result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Created: {value}",
)
```

**Computation vs regular function**:

- Computation = policy wrapper over function/Effect + metadata/policy/hooks
- Supports static analysis (dependency graph)
- Deferred execution (declarative programming)


### 4.2 Custom Effect Type

- **Example ID**: `CUSTOM-EFFECT-001`
- **Document references**: core/02/02_ADVANCED_TYPES.md Section 6
```python
from di_effect_core.runtime.effect import Effect
from di_effect_core.result.core import Failure
from di_effect_core.result.core import Success
from di_effect_core.types import E, T
from typing import Generic

class ValidationEffect(Effect[dict, E, T], Generic[E, T]):
    """Validation-specific Effect."""

    @classmethod
    def success(cls, value: T) -> 'ValidationEffect[E, T]':
        return cls(lambda _ctx: Success(value))

    @classmethod
    def failure(cls, error: E) -> 'ValidationEffect[E, T]':
        return cls(lambda _ctx: Failure(error))

    @classmethod
    def validate(cls, condition: bool, error: E) -> 'ValidationEffect[E, None]':
        if condition:
            return cls.success(None)
        return cls.failure(error)

# Use
def validate_age(age: int) -> ValidationEffect[ValueError, int]:
    return (
        ValidationEffect.validate(age >= 0, ValueError('Age cannot be negative'))
        .flat_map(lambda _: ValidationEffect.validate(age < 150, ValueError('Age too large')))
        .map(lambda _: age)
    )

result = validate_age(25).run({})
# result == Success(25)

result_error = validate_age(-5).run({})
# result_error == Failure(ValueError('Age cannot be negative'))
```

---

## 5. Testing Examples

### 5.1 DI Testing

- **Example ID**: `TEST-DI-001`
- **Document references**: core/00/02_EXAMPLES_FAQ.md Section 6
```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.core import Result

injector = Injector()

# Service under test
@injector.register
class EmailService:
    def send(self, to: str, msg: str) -> bool:
        # Real implementation sends email
        raise NotImplementedError('Real email sending')

@di.injectable
def notify(email: Inject[EmailService], user: Param[str]) -> Result[Exception, bool]:
    return Result.success(email.send(user, 'Welcome!'))

# Test (using a mock)
def test_notify_with_mock() -> Any:
    # Mock
    class MockEmail:
        def send(self, to: str, msg: str) -> bool:
            return True

    # Override dependency
    injector.register(EmailService, lambda: MockEmail(), override=True)
    result = injector.run(notify, user='test@example.com')
    assert result.is_success()
    assert result.fold(lambda error: False, lambda value: value) is True
```

**Testing utilities**:

- `Injector.register(Database, lambda: FakeDatabase(), override=True)`: temporary dependency override (test double)
- `Injector()` fixture: create a fresh injector per test (isolation)


### 5.2 Effect Testing

- **Example ID**: `TEST-EFFECT-001`
- **Document references**: core/02/01_CORE_TYPES_SPEC.md Section 1.3
```python
from typing import Any
from di_effect_core.runtime.effect import Effect

def test_effect_monad_laws() -> Any:
    # Left identity: pure(a).flat_map(f) == f(a)
    a = 42
    f = lambda x: Effect.pure(x * 2)

    left = Effect.pure(a).flat_map(f).run({})
    right = f(a).run({})
    assert left == right

    # Right identity: m.flat_map(pure) == m
    m = Effect.pure(42)
    assert m.flat_map(Effect.pure).run({}) == m.run({})

    # Associativity: m.flat_map(f).flat_map(g) == m.flat_map(x => f(x).flat_map(g))
    f = lambda x: Effect.pure(x * 2)
    g = lambda x: Effect.pure(x + 1)

    left = m.flat_map(f).flat_map(g).run({})
    right = m.flat_map(lambda x: f(x).flat_map(g)).run({})
    assert left == right
```

---

## 6. Performance Optimization Examples

### 6.1 Progressive Compilation

- **Example ID**: `PERF-COMPILE-001`
- **Document references**: core/04/01_COMPILATION_CACHE.md Section 1, ADR-013
```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result

injector = Injector(auto_compile=True, compile_threshold=0)

# Pre-compile dependency graph
@injector.register
class ServiceA: pass

@injector.register
class ServiceB: pass

@di.injectable
def handler(a: Inject[ServiceA], b: Inject[ServiceB]) -> Result[Exception, str]:
    return Result.success('success')

# First run: compile + execute (cold)
result1 = injector.run(handler)

# Subsequent runs: execute only (plan reuse)
result2 = injector.run(handler)
result3 = injector.run(handler)

# Check compilation status (plan cache stats)
stats = injector.plan_cache_stats()
# stats include hits/misses/evictions for validation
```

**Performance targets**: see guides/perf/01_BENCHMARK_SPEC.md (numbers are workload-dependent).


### 6.2 Signature Cache

- **Example ID**: `PERF-CACHE-001`
- **Document references**: core/04/01_COMPILATION_CACHE.md Section 1.2
```python
from typing import Any
import inspect

from di_effect_compat.cache import cache
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Param
from di_effect_core.result.core import Result

@di.injectable
def expensive_signature_function(
    a: Param[int],
    b: Param[str],
    c: Param[float],
    d: Param[list],
    e: Param[dict],
) -> Result[Exception, tuple]:
    return Result.success((a, b, c, d, e))

@cache
def _cached_signature(fn: Any) -> Any:
    return inspect.signature(fn)

# First call: parse signature (uncached)
sig1 = inspect.signature(expensive_signature_function)

# Subsequent calls: cached
sig2 = _cached_signature(expensive_signature_function)
sig3 = _cached_signature(expensive_signature_function)

# Target speedup: see guides/perf/01_BENCHMARK_SPEC.md
```

---

## 7. Error Handling Examples

### 7.1 Dependency Not Found

- **Example ID**: `ERROR-DEP-001`
- **Document references**: core/00/02_EXAMPLES_FAQ.md Section 8
```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result

class UndefinedService:
    pass

injector = Injector()

@di.injectable
def handler(missing_service: Inject[UndefinedService]) -> Result[Exception, str]:
    return Result.success('unreachable')

try:
    injector.run(handler)
except DependencyNotFoundError as e:
    error_text = str(e)
    # Output:
    # Dependency not found: UndefinedService
    # Required by: handler (function at line 123)
    #
    # Suggestion: Did you forget @di.register on UndefinedService?
```

**Enhanced diagnostics** (ADR-007):

- Explicitly names the missing dependency
- Shows the call chain (who requires it)
- Provides fix suggestions


### 7.2 Circular Dependency Error

- **Example ID**: `ERROR-CYCLE-001`
- **Document references**: core/04/02_LIFECYCLE_DIAGNOSTICS.md Section 4
```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result

injector = Injector()

# Error: direct cycle (no Lazy)
@injector.register
class A:
    def __init__(self, b: Inject['B']) -> None: # Should use Lazy[Inject['B']]
        self.b = b

@injector.register
class B:
    def __init__(self, a: Inject['A']) -> None: # Should use Lazy[Inject['A']]
        self.a = a

@di.injectable
def handler(a: Inject[A]) -> Result[Exception, A]:
    return Result.success(a)

try:
    injector.run(handler)
except DependencyCycleError as e:
    error_text = str(e)
    # Output:
    # Circular dependency detected:
    # A -> B -> A
    #
    # Fix: Use Lazy[T] for at least one dependency:
    # class A:
    #     def __init__(self, b: Lazy[Inject['B']]) -> None:
    #         self._b = b
```

---

## 8. Visualization Examples

### 8.1 Dependency Graph Export

- **Example ID**: `VIZ-GRAPH-001`
- **Document references**: core/03/02_DI_SYSTEM.md Section 2, ADR-018
```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result

injector = Injector()

@injector.register
class Database: pass

@injector.register
class Cache: pass

@injector.register
class UserService:
    def __init__(self, db: Inject[Database], cache: Inject[Cache]) -> None:
        self.db = db
        self.cache = cache

@di.injectable
def handler(service: Inject[UserService]) -> Result[Exception, str]:
    return Result.success('success')

# Run once to build the dependency graph
injector.run(handler)

# Export Mermaid graph
mermaid = injector.dependency_graph.to_mermaid()
# mermaid contains the Mermaid DSL string
# Output:
# graph TD
# handler --> UserService
# UserService --> Database
# UserService --> Cache
```

---

## 9. Naming Conventions Examples

### 9.1 Standard Terminology Mapping

- **Example ID**: `NAMING-001`
- **Document references**: guides/reference/03_GLOSSARY.md
| Concept         | Standard term     | Forbidden usage                    |
| --------------- | ----------------- | ---------------------------------- |
| Monad flat_map  | `flat_map`        | chain, flatMap, >>=                |
| Scope level     | `Scope.REQUEST`   | Scope.SCOPED, scoped               |
| Lazy evaluation | `lazy evaluation` | deferred computation               |
| Injector        | `Injector`        | DI framework, dependency container |

```python
# Correct
from di_effect_core.runtime.effect import Effect

effect = Effect.pure(1)
effect.flat_map(lambda x: Effect.pure(x * 2))

# Incorrect (avoid)
effect.flatMap(lambda x: Effect.pure(x * 2)) # Non-standard alias
```

---

## 10. Advanced Type System Examples

### 10.1 Centralized TypeVar Management

- **Example ID**: `TYPEVAR-001`
- **Document references**: core/02/02_ADVANCED_TYPES.md Section 5.1.1, core/05/01_IMPLEMENTATION_GUIDE.md Appendix B
```python
# Correct: import centralized TypeVars from types.py
from di_effect_core.types import R, E, T, E_contra, T_contra
from typing import TypeVar, Generic, Callable
from di_effect_core.result.core import Result

U = TypeVar('U')
V = TypeVar('V')

# Contravariant callbacks (inputs only)
ErrorHandler = Callable[[E_contra], None]
ValueConsumer = Callable[[T_contra], None]

class Effect(Generic[R, E, T]):
    """Effect - explicit ctx + Result composition (core TypeVars are invariant by default)."""
    def __init__(self, fn: Callable[[R], Result[E, T]]) -> None:
        self._fn = fn

    def map(self, f: Callable[[T], U]) -> 'Effect[R, E, U]':
        return Effect(lambda ctx: self._fn(ctx).map(f))

def compose(f: Callable[[U], V], g: Callable[[V], T]) -> Callable[[U], T]:
    """Function composition using local TypeVars U, V, T."""
    return lambda x: g(f(x))

# Incorrect: local definitions of core TypeVars (violates central registry)
# R = TypeVar('R') # Do not do this; use R from types.py
```

**Why centralized**:

1. **Consistency**: all modules share the same TypeVar definitions
2. **Variance alignment**: consistent variance decisions across modules
3. **Maintainability**: naming and variance strategies are centralized
4. **Automated checks**: pre-commit hooks can detect violations


### 10.2 Variance Decision Rules

- **Example ID**: `VARIANCE-001`
- **Document references**: core/02/02_ADVANCED_TYPES.md Section 5.1.1
```python
from di_effect_core.types import T, E_contra
from typing import Generic, Callable

# Scenario 1: parameter + return -> invariant T (default, safest)
class Processor(Generic[T]):
    def process(self, data: T) -> T:
        return data

# Scenario 2: callback input only -> use *_contra
ErrorHandler = Callable[[E_contra], None]

# Decision rules (conservative):
# - Default: invariant T for public core types
# - Callback input: use *_contra
# - Covariant: only in local, read-only protocol views (keep out of public API)
```

**Conservative variance strategy**:

- **Default**: invariant (safest for most scenarios)
- **Contravariant**: only for callback inputs (E_contra/T_contra)
- **Covariant**: only in local read-only protocol views (avoid public API pollution)

---

## 11. Application-Layer Minimization Patterns

This section provides reusable patterns that reduce application-layer code while preserving testability and determinism.
See guides/usage/03_ENTERPRISE_POSITIONING.md §9 for SSOT decisions.

### 11.1 Registry Module Packs

- **Example ID**: `APP-MODULE-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.1
```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

class UserRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

def register_data_access(registry: Injector, dsn: str) -> None:
    registry.register(Database, lambda: Database(dsn), scope=Scope.SINGLETON)
    registry.register(
        UserRepo,
        lambda: UserRepo(registry.resolve(Database)),
        scope=Scope.TRANSIENT
    )

injector = Injector()
register_data_access(injector, dsn='postgresql://localhost')
```


### 11.2 Typed Config Adapter Boundary

- **Example ID**: `APP-CONFIG-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.2
```python
import os
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
@frozen
class AppConfig:
    dsn: str
    timeout_seconds: int

def load_config() -> AppConfig:
    return AppConfig(
        dsn=os.environ.get('DB_DSN', 'sqlite:///:memory:'),
        timeout_seconds=int(os.environ.get('DB_TIMEOUT', '30'))
    )

injector = Injector()
injector.register(AppConfig, load_config, scope=Scope.SINGLETON)
```


### 11.3 Layered BaseConfig Loader

- **Example ID**: `APP-CONFIG-002`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.2
```python
from di_effect_stdlib.config.base import BaseConfig
from di_effect_stdlib.config.loaders.core import load_config

class AppConfig(BaseConfig):
    PORT: int = 8000
    NAME: str = 'app'
    DEBUG: bool = False

config = load_config(
    AppConfig,
    files=['settings.json'],
    mappings=[{'DEBUG': True}],
    overrides={'PORT': 9000},
)
```


### 11.4 DepKey Alias Map - TypeKey <-> NameKey

- **Example ID**: `APP-ALIAS-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.3
```python
from typing import Dict, Any
from di_effect_core.injector.core import Injector
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey

class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

DB_KEY = NameKey('infra.db.primary')
alias_map: Dict[DepKey, DepKey] = {TypeKey(Database): DB_KEY}

injector = Injector()
injector.register(DB_KEY, lambda: Database('postgresql://localhost'))

def resolve_with_aliases(injector: Injector, key: DepKey, aliases: Dict[DepKey, DepKey]) -> Any:
    return injector.resolve(aliases.get(key, key))

db = resolve_with_aliases(injector, TypeKey(Database), alias_map)
```


### 11.4 Provider Template + Lifecycle Protocol

- **Example ID**: `APP-PROVIDER-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.4
```python
from typing import Any
from di_effect_compat.attrs import define, field
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
def connect(dsn: str) -> object:
    return object()

@define
class Database:
    dsn: str
    conn: object = field(init=False)

    def __post_init__(self) -> Any:
        self.conn = connect(self.dsn)

    def __pre_destroy__(self) -> Any:
        self.conn = None

injector = Injector()
injector.register(Database, lambda: Database('sqlite:///:memory:'), scope=Scope.SINGLETON)
```


### 11.5 Result Pipeline Composition

- **Example ID**: `APP-RESULT-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.5
```python
from di_effect_core.result.core import Result

def validate_user_id(user_id: int) -> Result[ValueError, int]:
    if user_id <= 0:
        return Result.failure(ValueError('user_id must be positive'))
    return Result.success(user_id)

def load_user(user_id: int) -> Result[Exception, dict]:
    return Result.success({'id': user_id, 'name': 'Alice'})

result = validate_user_id(42).flat_map(load_user)
```


### 11.6 Data-Only Hooks for Debugging

- **Example ID**: `APP-HOOKS-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.6
```python
from typing import List, Any
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import hookimpl, get_global_hooks

events: List[str] = []

class DebugHooks:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> Any:
        if event.name != 'di.resolve.error':
            return
        events.append(f"resolve_error:{event.payload.get('dependency')}")

global_hooks = get_global_hooks()
global_hooks.register(DebugHooks())
```


### 11.7 Registry Overlays - Environment/Test

- **Example ID**: `APP-OVERLAY-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.7
```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
class Database:
    def __init__(self) -> None:
        self.name = 'prod'

class FakeDatabase(Database):
    def __init__(self) -> None:
        super().__init__()
        self.name = 'fake'

def register_base(registry: Injector) -> None:
    registry.register(Database, lambda: Database(), scope=Scope.SINGLETON)

def register_test_overrides(registry: Injector) -> None:
    registry.register(Database, lambda: FakeDatabase(), scope=Scope.SINGLETON, override=True)

injector = Injector()
register_base(injector)
register_test_overrides(injector)
```


### 11.8 Test Harness Pack

- **Example ID**: `APP-TEST-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.11
```python
from typing import Callable, Dict
from di_effect_core.injector.core import Injector

class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

def register_base(injector: Injector) -> None:
    injector.register(Database, lambda: Database('sqlite://'))

def build_test_injector(overrides: Dict[object, Callable[[], object]]) -> Injector:
    injector = Injector()
    register_base(injector)
    for key, provider in overrides.items():
        injector.register(key, provider, override=True)
    return injector
```


### 11.9 Optional Adapter Skeleton - Extension-Only

- **Example ID**: `APP-ADAPTER-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.9
```python
from typing import Any
import importlib

def require_optional(module: str) -> Any:
    try:
        return importlib.import_module(module)
    except ImportError as exc:
        raise RuntimeError(f"Optional dependency required: {module}") from exc

def build_dataframe_adapter() -> Any:
    pandas = require_optional('pandas')
    def to_frame(rows: Any) -> Any:
        return pandas.DataFrame(rows)
    return to_frame
```


### 11.9a Dataframe IO Helpers - CSV/Parquet/Feather

- **Example ID**: `APP-DF-IO-001`
- **Document references**: guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE.md
```python
import pandas as pd
import polars as pl

from di_effect_dataframe.io import read_csv, write_csv
from di_effect_dataframe.io import read_parquet, write_parquet
from di_effect_dataframe.io import read_feather, write_feather

df = read_csv('data.csv', pandas_module=pd)
write_csv(df, 'snapshot.csv', index=False)

pl_df = read_parquet('data.parquet', polars_module=pl)
write_parquet(pl_df, 'snapshot.parquet', compression='zstd')

arrow_tbl = read_feather('data.feather')  # falls back to pyarrow if installed
write_feather(arrow_tbl, 'snapshot.feather')
```


### 11.9b Connector Helpers - DB and Streaming

- **Example ID**: `APP-CONNECTOR-001`
- **Document references**: guides/data-platform/03_ADAPTERS.md
```python
from di_effect_db.postgres import create_postgres_connection
from di_effect_db.redis import create_redis_client
from di_effect_stream.kafka import create_kafka_consumer

pg = create_postgres_connection('postgres://admin:DI_Effect_666!@host/db')
redis = create_redis_client(url='redis://host:6379/0')
consumer = create_kafka_consumer(['events'], bootstrap_servers='localhost:9092')
```

Notes:
- Redis URLs can target Redis-protocol engines (for example, Dragonfly).


### 11.10 Package Capability Reuse - Curated Dependencies

- **Example ID**: `APP-REUSE-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.13
```python
from cachetools import TTLCache, cached
from tenacity import retry, wait_fixed, stop_after_attempt
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
_cache = TTLCache(maxsize=256, ttl=30)

@retry(wait=wait_fixed(0.1), stop=stop_after_attempt(3))
@cached(_cache)
def fetch_user(user_id: int) -> dict:
    return {'id': user_id}

class UserService:
    def get_user(self, user_id: int) -> dict:
        return fetch_user(user_id)

injector = Injector()
injector.register(UserService, lambda: UserService(), scope=Scope.SINGLETON)
```


### 11.11 Provider Manifest - Data-Driven Registration

- **Example ID**: `APP-MANIFEST-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.14
```python
from typing import Callable, Iterable
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
@frozen
class ProviderSpec:
    key: object
    provider: Callable[[], object]
    scope: Scope = Scope.SINGLETON
    override: bool = False

def register_manifest(registry: Injector, specs: Iterable[ProviderSpec]) -> None:
    for spec in specs:
        registry.register(spec.key, spec.provider, scope=spec.scope, override=spec.override)

class Database:
    pass

class Cache:
    pass

manifest = [
    ProviderSpec(Database, lambda: Database(), scope=Scope.SINGLETON),
    ProviderSpec(Cache, lambda: Cache(), scope=Scope.TRANSIENT),
]

injector = Injector()
register_manifest(injector, manifest)
```


### 11.12 Hook Pack - Single Registration

- **Example ID**: `APP-HOOK-PACK-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.15
```python
from typing import List, Any
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import hookimpl, get_global_hooks

events: List[str] = []

class ObservabilityPack:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> Any:
        dep_name = event.payload.get('dependency')
        if event.name == 'di.resolve.start':
            events.append(f"resolve_start:{dep_name}")
        elif event.name == 'di.resolve.error':
            events.append(f"resolve_error:{dep_name}")

get_global_hooks().register(ObservabilityPack())
```


### 11.13 Bootstrap Blueprint - Explicit Assembly

- **Example ID**: `APP-BOOT-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.16
```python
from typing import Iterable
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_core.hooks.core import get_global_hooks

@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False

@frozen
class BootSpec:
    providers: Iterable[ProviderSpec]
    hooks: Iterable[object]

def build_injector(spec: BootSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(item.key, item.provider, scope=item.scope, override=item.override)
    for hook in spec.hooks:
        get_global_hooks().register(hook)
    return injector

class Database:
    pass

spec = BootSpec(
    providers=[ProviderSpec(Database, lambda: Database(), scope=Scope.SINGLETON)],
    hooks=[],
)

injector = build_injector(spec)
```


### 11.14 Declarative SystemSpec - Composition Root

- **Example ID**: `APP-SPEC-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.17
```python
from typing import Dict, List
import hashlib
import json
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False

@frozen
class SystemSpec:
    providers: List[ProviderSpec]
    version: str = 'v1'

def _key_id(key: object) -> str:
    canonical = getattr(key, 'canonical', None)
    if canonical:
        return str(canonical)
    if isinstance(key, str):
        return key
    if isinstance(key, type):
        return f"{key.__module__}.{key.__qualname__}"
    return repr(key)

def _provider_id(provider: object) -> str:
    module = getattr(provider, '__module__', None)
    qual = getattr(provider, '__qualname__', None)
    code = getattr(provider, '__code__', None)
    line = getattr(code, 'co_firstlineno', 0) if code else 0
    if module and qual:
        return f"{module}.{qual}:{line}"
    return repr(provider)

def fingerprint(spec: SystemSpec) -> str:
    payload = [
        {
            'key': _key_id(item.key),
            'scope': str(item.scope),
            'override': item.override,
            'provider': _provider_id(item.provider),
            'version': spec.version,
        }
        for item in spec.providers
    ]
    data = json.dumps(payload, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(data.encode('utf-8')).hexdigest()

def compile_spec(spec: SystemSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(item.key, item.provider, scope=item.scope, override=item.override)
    return injector

def get_injector(spec: SystemSpec, cache: Dict[str, Injector]) -> Injector:
    key = fingerprint(spec)
    if key not in cache:
        cache[key] = compile_spec(spec)
    return cache[key]

cache: Dict[str, Injector] = {}
injector = get_injector(SystemSpec(providers=[], version='v1'), cache)
```


### 11.15 SystemSpec Validation - Deterministic Checks

- **Example ID**: `APP-SPEC-VALID-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.18
```python
from typing import List
from di_effect_compat.attrs import frozen

@frozen
class SpecIssue:
    code: str
    message: str

def filter_issues(issues: List[SpecIssue], allow_codes: List[str]) -> List[SpecIssue]:
    return [issue for issue in issues if issue.code in allow_codes]

def format_issues(issues: List[SpecIssue]) -> List[str]:
    return [f"{issue.code}:{issue.message}" for issue in issues]

issues = [SpecIssue('duplicate_provider', 'db at 0')]
filtered = filter_issues(issues, ['duplicate_provider'])
messages = format_issues(filtered)
```


### 11.16 Spec Pack Builder - Pure Data

- **Example ID**: `APP-SPEC-PACK-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.19
```python
from typing import List
from di_effect_compat.attrs import frozen
from di_effect_core.registry.scope import Scope
@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False

@frozen
class SystemSpec:
    providers: List[ProviderSpec]
    version: str = 'v1'

def data_access_spec(dsn: str) -> SystemSpec:
    class Database:
        def __init__(self, dsn: str) -> None:
            self.dsn = dsn

    return SystemSpec(
        providers=[ProviderSpec(Database, lambda: Database(dsn), scope=Scope.SINGLETON)]
    )
```


### 11.17 Spec Composition Order - Base -> Env -> Test

- **Example ID**: `APP-SPEC-MERGE-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.20
```python
from typing import List
from di_effect_compat.attrs import frozen
from di_effect_core.registry.scope import Scope
@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False

@frozen
class SystemSpec:
    providers: List[ProviderSpec]
    version: str = 'v1'

def merge_in_order(specs: List[SystemSpec]) -> SystemSpec:
    providers: List[ProviderSpec] = []
    for spec in specs:
        providers.extend(spec.providers)
    version = specs[0].version if specs else 'v1'
    return SystemSpec(providers=providers, version=version)

base = SystemSpec(providers=[ProviderSpec('db', lambda: 'prod')])
env = SystemSpec(providers=[ProviderSpec('db', lambda: 'staging', override=True)])
test = SystemSpec(providers=[ProviderSpec('db', lambda: 'test', override=True)])

final_spec = merge_in_order([base, env, test]) # base -> env -> test
```


### 11.18 Validate + Compile - Minimal Pipeline

- **Example ID**: `APP-SPEC-PIPE-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.18
```python
from typing import List, Tuple
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False

@frozen
class SystemSpec:
    providers: List[ProviderSpec]
    version: str = 'v1'

SPEC_ERR_DUPLICATE = 'duplicate_provider'
SPEC_ERR_OVERRIDE = 'override_without_base'
SPEC_ERR_MISSING = 'missing_provider'
SPEC_ERR_NON_CALLABLE = 'non_callable_provider'
SPEC_ERR_INVALID_SCOPE = 'invalid_scope'
SPEC_ERR_INVALID_VERSION = 'invalid_version'

@frozen
class SpecIssue:
    code: str
    message: str

def _key_id(key: object) -> str:
    canonical = getattr(key, 'canonical', None)
    if canonical:
        return str(canonical)
    if isinstance(key, str):
        return key
    if isinstance(key, type):
        return f"{key.__module__}.{key.__qualname__}"
    return repr(key)

def validate_spec(spec: SystemSpec, required: List[object]) -> Tuple[bool, List[SpecIssue]]:
    seen = {}
    errors: List[SpecIssue] = []
    allowed_scopes = {Scope.SINGLETON, Scope.REQUEST, Scope.SESSION, Scope.TRANSIENT}
    if not isinstance(spec.version, str) or not spec.version:
        errors.append(SpecIssue(SPEC_ERR_INVALID_VERSION, 'spec.version'))
    for idx, item in enumerate(spec.providers):
        key_id = _key_id(item.key)
        if key_id in seen and not item.override:
            errors.append(SpecIssue(SPEC_ERR_DUPLICATE, f"{key_id} at {idx}"))
        if key_id not in seen and item.override:
            errors.append(SpecIssue(SPEC_ERR_OVERRIDE, f"{key_id} at {idx}"))
        if not callable(item.provider):
            errors.append(SpecIssue(SPEC_ERR_NON_CALLABLE, f"{key_id} at {idx}"))
        if item.scope not in allowed_scopes:
            errors.append(SpecIssue(SPEC_ERR_INVALID_SCOPE, f"{key_id}:{item.scope}"))
        seen[key_id] = idx
    for req in required:
        req_id = _key_id(req)
        if req_id not in seen:
            errors.append(SpecIssue(SPEC_ERR_MISSING, req_id))
    return (len(errors) == 0, errors)

def compile_spec(spec: SystemSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(item.key, item.provider, scope=item.scope, override=item.override)
    return injector

spec = SystemSpec(providers=[ProviderSpec('db', lambda: object())])
is_valid, issues = validate_spec(spec, required=['db'])
if not is_valid:
    raise RuntimeError('; '.join(f"{issue.code}:{issue.message}" for issue in issues))
injector = compile_spec(spec)
```


### 11.19 Spec Overlay + Validate + Compile

- **Example ID**: `APP-SPEC-OVERLAY-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.18 and §9.20
```python
from typing import List, Tuple
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False

@frozen
class SystemSpec:
    providers: List[ProviderSpec]
    version: str = 'v1'

SPEC_ERR_DUPLICATE = 'duplicate_provider'
SPEC_ERR_OVERRIDE = 'override_without_base'
SPEC_ERR_MISSING = 'missing_provider'
SPEC_ERR_NON_CALLABLE = 'non_callable_provider'
SPEC_ERR_INVALID_SCOPE = 'invalid_scope'
SPEC_ERR_INVALID_VERSION = 'invalid_version'

@frozen
class SpecIssue:
    code: str
    message: str

def _key_id(key: object) -> str:
    canonical = getattr(key, 'canonical', None)
    if canonical:
        return str(canonical)
    if isinstance(key, str):
        return key
    if isinstance(key, type):
        return f"{key.__module__}.{key.__qualname__}"
    return repr(key)

def merge_in_order(specs: List[SystemSpec]) -> SystemSpec:
    providers: List[ProviderSpec] = []
    for spec in specs:
        providers.extend(spec.providers)
    version = specs[0].version if specs else 'v1'
    return SystemSpec(providers=providers, version=version)

def validate_spec(spec: SystemSpec, required: List[object]) -> Tuple[bool, List[SpecIssue]]:
    seen = {}
    errors: List[SpecIssue] = []
    allowed_scopes = {Scope.SINGLETON, Scope.REQUEST, Scope.SESSION, Scope.TRANSIENT}
    if not isinstance(spec.version, str) or not spec.version:
        errors.append(SpecIssue(SPEC_ERR_INVALID_VERSION, 'spec.version'))
    for idx, item in enumerate(spec.providers):
        key_id = _key_id(item.key)
        if key_id in seen and not item.override:
            errors.append(SpecIssue(SPEC_ERR_DUPLICATE, f"{key_id} at {idx}"))
        if key_id not in seen and item.override:
            errors.append(SpecIssue(SPEC_ERR_OVERRIDE, f"{key_id} at {idx}"))
        if not callable(item.provider):
            errors.append(SpecIssue(SPEC_ERR_NON_CALLABLE, f"{key_id} at {idx}"))
        if item.scope not in allowed_scopes:
            errors.append(SpecIssue(SPEC_ERR_INVALID_SCOPE, f"{key_id}:{item.scope}"))
        seen[key_id] = idx
    for req in required:
        req_id = _key_id(req)
        if req_id not in seen:
            errors.append(SpecIssue(SPEC_ERR_MISSING, req_id))
    return (len(errors) == 0, errors)

def compile_spec(spec: SystemSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(item.key, item.provider, scope=item.scope, override=item.override)
    return injector

base = SystemSpec(providers=[ProviderSpec('db', lambda: 'prod')])
env = SystemSpec(providers=[ProviderSpec('db', lambda: 'staging', override=True)])
test = SystemSpec(providers=[ProviderSpec('db', lambda: 'test', override=True)])

final_spec = merge_in_order([base, env, test]) # base -> env -> test
is_valid, issues = validate_spec(final_spec, required=['db'])
if not is_valid:
    raise RuntimeError('; '.join(f"{issue.code}:{issue.message}" for issue in issues))
injector = compile_spec(final_spec)
```


### 11.20 SpecIssue Filter + Format - Minimal Example

- **Example ID**: `APP-SPEC-ISSUE-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.18
```python
from typing import List
from di_effect_compat.attrs import frozen

@frozen
class SpecIssue:
    code: str
    message: str

def filter_issues(issues: List[SpecIssue], allow_codes: List[str]) -> List[SpecIssue]:
    return [issue for issue in issues if issue.code in allow_codes]

def format_issues(issues: List[SpecIssue]) -> List[str]:
    return [f"{issue.code}:{issue.message}" for issue in issues]

issues = [SpecIssue('duplicate_provider', 'db at 0')]
filtered = filter_issues(issues, ['duplicate_provider'])
messages = format_issues(filtered)
```


### 11.21 Spec Fingerprint + Injector Cache - Minimal Example

- **Example ID**: `APP-SPEC-HASH-001`
- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.21
```python
from typing import Dict, List
import hashlib
import json
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False

@frozen
class SystemSpec:
    providers: List[ProviderSpec]
    version: str = 'v1'

def _key_id(key: object) -> str:
    canonical = getattr(key, 'canonical', None)
    if canonical:
        return str(canonical)
    if isinstance(key, str):
        return key
    if isinstance(key, type):
        return f"{key.__module__}.{key.__qualname__}"
    return repr(key)

def _provider_id(provider: object) -> str:
    module = getattr(provider, '__module__', None)
    qual = getattr(provider, '__qualname__', None)
    code = getattr(provider, '__code__', None)
    line = getattr(code, 'co_firstlineno', 0) if code else 0
    if module and qual:
        return f"{module}.{qual}:{line}"
    return repr(provider)

def fingerprint(spec: SystemSpec) -> str:
    payload = [
        {
            'key': _key_id(item.key),
            'scope': str(item.scope),
            'override': item.override,
            'provider': _provider_id(item.provider),
            'version': spec.version,
        }
        for item in spec.providers
    ]
    data = json.dumps(payload, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(data.encode('utf-8')).hexdigest()

def compile_spec(spec: SystemSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(item.key, item.provider, scope=item.scope, override=item.override)
    return injector

def get_injector(spec: SystemSpec, cache: Dict[str, Injector]) -> Injector:
    key = fingerprint(spec)
    if key not in cache:
        cache[key] = compile_spec(spec)
    return cache[key]

cache: Dict[str, Injector] = {}
injector = get_injector(SystemSpec(providers=[], version='v1'), cache)
```

---

## 12. Version History

| Version | Date | Changes |
| ------- | ---------- | ---------------------------------------------------------------------- |
| 1.4 | 2026-01-31 | Align hook examples with event envelope (`on_event`) and rename dependency cycle error |
| 1.3 | 2026-01-26 | Replace print side effects with data-return patterns; align performance notes with benchmark targets |
| 1.2 | 2026-01-26 | Normalize SystemSpec version + validation across spec examples; add spec version token to fingerprint example |
| 1.0 | 2026-01-22 | Initial version, extracted from 00-05 docs |

---

## 13. Maintenance Checklist

Before modifying this document, confirm:

- [ ] All code examples pass unit tests
- [ ] Type annotations are complete and correct
- [ ] Referencing documents are updated
- [ ] Version history is updated
- [ ] Example IDs remain unique


- **Document owner**: DI+Effect framework team
- **Review cadence**: Required before every release

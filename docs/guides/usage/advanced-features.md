# Core Code Examples - Advanced Features

- **Document version**: 2.0
- **Last Updated**: 2026-03-01
- **Purpose**: Advanced features including concurrency, async, type system, and testing
- **Status**: Active
- **Reference map**: [Usage Guides Index](README.md)
- **Parent**: [CODE_EXAMPLES Index](code-examples.md)

## Document Navigation

- **Previous**: [Basic Usage](basic-usage.md)
- **Next**: [Optimization & Error Handling](optimization-error.md)
- **Parent**: [CODE_EXAMPLES Index](code-examples.md)

______________________________________________________________________

## Advanced Feature Examples

### Multi-Threading Concurrency

- **Example ID**: `CONCURRENT-001`
- **Document references**: [Examples and FAQ](../../architecture/framework-overview.md#examples-and-faq),
  [Architecture Layers and Concurrency](../../architecture/architecture-layers.md)

```python
from di_effect_core.injector.threading import ThreadSafeInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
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
def worker(
    counter: Inject[SharedCounter], worker_id: Param[int]
) -> Result[Exception, int]:
    time.sleep(0.1)
    return Result.success(counter.increment())


# Run with threads
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=10) as executor:
    futures = [executor.submit(injector.run, worker, worker_id=i) for i in range(10)]
    results = [f.result() for f in futures]

values = sorted(result.value for result in results if result.is_success())
# values == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
```

**Thread-safety notes**:

- Use `ThreadSafeInjector` for thread-safe resolution
- Singletons need internal synchronization (e.g., Lock)
- Scope write paths are locked; read paths are lock-free

### Async Execution

- **Example ID**: `ASYNC-001`
- **Document references**: [Examples and FAQ](../../architecture/framework-overview.md#examples-and-faq),
  [Architecture Layers and Concurrency](../../architecture/architecture-layers.md)

```python
from typing import List, Any
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result
import asyncio

async_injector = AsyncInjector()


class AsyncHttpClient:
    async def fetch(self, url: str) -> str:
        await asyncio.sleep(0.1)  # simulate network I/O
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
    urls = ["http://a.com", "http://b.com", "http://c.com"]
    result = await async_injector.run(fetch_all, urls=urls)
    # result.value == ['Content from http://a.com', 'Content from http://b.com', 'Content from http://c.com']
    _ = result
```

**Async support**:

- `async_injector.run()`: async entry point (awaitable Result)
- `@di.injectable`: can decorate async functions
- `asyncio.gather()`: concurrent execution of Effects

### Constructor Injection

- **Example ID**: `CONSTRUCTOR-001`
- **Document references**: [Lifecycle and Diagnostics](../../architecture/lifecycle-and-diagnostics.md),
  [ADR-006](../../adr/accepted/adr-006-constructor-injection.md)

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

injector = Injector()


@injector.register
class ConfigLoader:
    def load(self) -> dict:
        return {"db_url": "postgresql://localhost"}


# Constructor injection (auto-resolve __init__ parameters)
@injector.register
class DatabaseConnection:
    def __init__(self, config: Inject[ConfigLoader]) -> None:
        self.config = config.load()
        self.connected = True

    def query(self, sql: str) -> list:
        return [{"result": "success"}]


@di.injectable
def use_database(db: Inject[DatabaseConnection]) -> Result[Exception, list]:
    return Result.success(db.query("SELECT 1"))


result = injector.run(use_database)
# result == Success([{'result': 'success'}])
```

**Advantages of constructor injection**:

- Explicit dependencies (declared in `__init__`)
- Immutability (fixed at construction time)
- Easier testing (mock the whole object)

______________________________________________________________________

## Type System Examples

### Computation Type

- **Example ID**: `COMPUTATION-001`
- **Document references**: [Core Type System Specification](../../architecture/type-system.md)

```python
from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


# Minimal instances for injection override examples
class Database:
    def insert(self, table: str, data: dict) -> str:
        return "ok"


class Logger:
    def __init__(self) -> None:
        self.messages = []

    def log(self, message: str) -> None:
        self.messages.append(message)


db_instance = Database()
logger_instance = Logger()


# Define a Computation
def create_user_handler(
    db: Inject[Database], logger: Inject[Logger]
) -> Result[Exception, str]:
    logger.log("Creating user")
    return Result.success(db.insert("users", {"name": "Alice"}))


# Wrap as Computation (policy wrapper + metadata)
comp = Computation.from_function(create_user_handler)

# Inspect metadata
dep_snapshot = comp.dep  # MapBackend snapshot {'db': Database, 'logger': Logger}
metadata_snapshot = comp.metadata  # MapBackend snapshot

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

### Custom Effect Type

- **Example ID**: `CUSTOM-EFFECT-001`
- **Document references**: [Core Type System Specification](../../architecture/type-system.md)

```python
from di_effect_core.runtime.effect import Effect
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.types import E, T
from typing import Generic


class ValidationEffect(Effect[dict, E, T], Generic[E, T]):
    """Validation-specific Effect."""

    @classmethod
    def success(cls, value: T) -> "ValidationEffect[E, T]":
        return cls(lambda _ctx: Success(value))

    @classmethod
    def failure(cls, error: E) -> "ValidationEffect[E, T]":
        return cls(lambda _ctx: Failure(error))

    @classmethod
    def validate(cls, condition: bool, error: E) -> "ValidationEffect[E, None]":
        if condition:
            return cls.success(None)
        return cls.failure(error)


# Use
def validate_age(age: int) -> ValidationEffect[ValueError, int]:
    return (
        ValidationEffect.validate(age >= 0, ValueError("Age cannot be negative"))
        .flat_map(
            lambda _: ValidationEffect.validate(age < 150, ValueError("Age too large"))
        )
        .map(lambda _: age)
    )


result = validate_age(25).run({})
# result == Success(25)

result_error = validate_age(-5).run({})
# result_error == Failure(ValueError('Age cannot be negative'))
```

______________________________________________________________________

## Testing Examples

### DI Testing

- **Example ID**: `TEST-DI-001`
- **Document references**: [Examples and FAQ](../../architecture/framework-overview.md#examples-and-faq)

```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result

injector = Injector()


# Service under test
@injector.register
class EmailService:
    def send(self, to: str, msg: str) -> bool:
        # Real implementation sends email
        raise NotImplementedError("Real email sending")


@di.injectable
def notify(email: Inject[EmailService], user: Param[str]) -> Result[Exception, bool]:
    return Result.success(email.send(user, "Welcome!"))


# Test (using a mock)
def test_notify_with_mock() -> Any:
    # Mock
    class MockEmail:
        def send(self, to: str, msg: str) -> bool:
            return True

    # Override dependency
    injector.register(EmailService, lambda: MockEmail(), override=True)
    result = injector.run(notify, user="test@example.com")
    assert result.is_success()
    assert result.fold(lambda error: False, lambda value: value) is True
```

**Testing utilities**:

- `Injector.register(Database, lambda: FakeDatabase(), override=True)`: temporary dependency
  override (test double)
- `Injector()` fixture: create a fresh injector per test (isolation)

### Effect Testing

- **Example ID**: `TEST-EFFECT-001`
- **Document references**: [Core Type System Specification](../../architecture/type-system.md)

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

______________________________________________________________________

## Document Navigation (continued)

- **Previous**: [Basic Usage](basic-usage.md)
- **Next**: [Optimization & Error Handling](optimization-error.md)
- **Parent**: [CODE_EXAMPLES Index](code-examples.md)

______________________________________________________________________

## Example ID Index

This module contains the following Example IDs:

- `CONCURRENT-001`: Multi-Threading Concurrency
- `ASYNC-001`: Async Execution
- `CONSTRUCTOR-001`: Constructor Injection
- `COMPUTATION-001`: Computation Type
- `CUSTOM-EFFECT-001`: Custom Effect Type
- `TEST-DI-001`: DI Testing
- `TEST-EFFECT-001`: Effect Testing

______________________________________________________________________

## Version History

| Version | Date       | Changes                                                              |
| ------- | ---------- | -------------------------------------------------------------------- |
| 2.0     | 2026-02-20 | Split from main CODE_EXAMPLES.md; improved formatting and navigation |
| 1.5     | 2026-02-01 | Original content from unified CODE_EXAMPLES.md                       |

______________________________________________________________________

## Maintenance

**Document owner**: DI+Effect framework team **Review cadence**: Required before every release

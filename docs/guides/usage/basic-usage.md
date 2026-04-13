# Core Code Examples - Basic Usage

- **Document version**: 2.0
- **Last Updated**: 2026-03-01
- **Purpose**: Basic DI, Scope Management, and Effect Monad examples
- **Status**: Active
- **Reference map**: [Usage Guides Index](README.md)
- **Parent**: [CODE_EXAMPLES Index](code-examples.md)

## Document Navigation

- **Previous**: [CODE_EXAMPLES Index](code-examples.md)
- **Next**: [Advanced Features](advanced-features.md)
- **Parent**: [CODE_EXAMPLES Index](code-examples.md)

______________________________________________________________________

## Basic Usage Examples

### Basic Dependency Injection

- **Example ID**: `BASIC-DI-001`
- **Document references**: [Quick Start Guide](../../architecture/framework-overview.md#quick-start-guide),
  [Core Type System Specification](../../architecture/type-system.md)

```python
from typing import Dict, List
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result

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
        self.outbox.append({"to": to, "message": message})
        return True


# Compose services (auto-injected dependencies)
@di.injectable
def notify_user(
    user_service: Inject[UserService],
    email_service: Inject[EmailService],
    user_id: Param[int],
) -> Result[Exception, bool]:
    user = user_service.get(user_id)
    return Result.success(email_service.send(f"{user}@example.com", "Hello!"))


# Run
result = injector.run(notify_user, user_id=123)
# result == Success(True)
```

**Key concepts**:

- `@injector.register` (or `@di.register` after `di = di.use(injector)`): Register injectable class
  components
- `@di.injectable`: Mark injectable functions (Computation policy wrapper)
- `injector.run()`: Entry point; auto-resolves and injects dependencies
- Return type: `Result[Exception, T]` (Success/Failure)

### Scope Management

- **Example ID**: `SCOPE-001`
- **Document references**: [Quick Start Guide](../../architecture/framework-overview.md#quick-start-guide),
  [Architecture Layers and Concurrency](../../architecture/architecture-layers.md)

```python
from typing import List, Any
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result

injector = Injector()


# Singleton service (global shared)
@injector.register(scope=Scope.SINGLETON)
class Database:
    def __init__(self) -> None:
        self.initialized = True

    def query(self, sql: str) -> list:
        return [{"id": 1}]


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
    return Result.success(db.query("SELECT * FROM users"))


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

### Circular Dependency Handling - Lazy

- **Example ID**: `LAZY-001`
- **Document references**: [Utility Implementations](../../architecture/implementation-reference/utility-implementations.md),
  [Lifecycle and Diagnostics](../../architecture/lifecycle-and-diagnostics.md)

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

injector = Injector()


# Circular dependency scenario
@injector.register
class ServiceA:
    def __init__(self, b: Lazy[Inject["ServiceB"]]) -> None:  # deferred injection
        self.b = b

    def method_a(self) -> str:
        return f"A calls {self.b.get().method_b()}"


@injector.register
class ServiceB:
    def __init__(self, a: Lazy[Inject["ServiceA"]]) -> None:  # deferred injection
        self.a = a

    def method_b(self) -> str:
        return "B"


@di.injectable
def use_services(a: Inject[ServiceA]) -> Result[Exception, str]:
    return Result.success(a.method_a())


# Run (Lazy breaks the cycle)
result = injector.run(use_services)
# result == Success('A calls B')
```

**Lazy mechanics**:

1. `Lazy[T]`: deferred proxy
1. `.get()`: resolves dependency on first access
1. Cycles are still detected during graph build

______________________________________________________________________

## Effect Monad Examples

### Effect Basics

- **Example ID**: `EFFECT-001`
- **Document references**: [Core Type System Specification](../../architecture/type-system.md),
  [Architecture Layers and Concurrency](../../architecture/architecture-layers.md)

```python
from di_effect_core.runtime.effect import Effect
from di_effect_core.result.base import Result


# Create Effect
def divide(a: int, b: int) -> Effect[dict, ValueError, float]:
    if b == 0:
        return Effect(lambda _ctx: Result.failure(ValueError("Division by zero")))
    return Effect.pure(a / b)


# Compose Effects (flat_map)
def safe_divide_and_double(a: int, b: int) -> Effect[dict, ValueError, float]:
    return divide(a, b).flat_map(lambda x: Effect.pure(x * 2))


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

### Result Monad Operations

- **Example ID**: `RESULT-001`
- **Document references**: [Core Type System Specification](../../architecture/type-system.md)

```python
from di_effect_core.result.base import Result

# Create Result
success: Result[ValueError, int] = Result.success(42)
failure: Result[ValueError, int] = Result.failure(ValueError("error"))


# Process with fold
def process(result: Result[ValueError, int]) -> str:
    return result.fold(
        on_success=lambda x: f"Got {x}",
        on_failure=lambda e: f"Error: {e}",
    )


success_text = process(success)  # 'Got 42'
failure_text = process(failure)  # 'Error: error'

# Chain operations
result = (
    Result.success(10)
    .map(lambda x: x * 2)  # Success(20)
    .flat_map(lambda x: Result.success(x + 1))  # Success(21)
    .or_else(lambda e: Result.success(0))  # error recovery (not used here)
)
value = result.fold(lambda e: 0, lambda value: value)  # 21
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

- `di_effect_core.result.combinators`: map_or/map_or_else, apply, zip/zip_with, swap (only when
  Success holds Exception), ensure
- `di_effect_core.result.inspectors`: inspect_success/inspect_failure

______________________________________________________________________

## Document Navigation (continued)

- **Previous**: [CODE_EXAMPLES Index](code-examples.md)
- **Next**: [Advanced Features](advanced-features.md)
- **Parent**: [CODE_EXAMPLES Index](code-examples.md)

______________________________________________________________________

## Example ID Index

This module contains the following Example IDs:

- `BASIC-DI-001`: Basic Dependency Injection
- `SCOPE-001`: Scope Management
- `LAZY-001`: Circular Dependency Handling - Lazy
- `EFFECT-001`: Effect Basics
- `RESULT-001`: Result Monad Operations

______________________________________________________________________

## Version History

| Version | Date       | Changes                                                              |
| ------- | ---------- | -------------------------------------------------------------------- |
| 2.0     | 2026-02-20 | Split from main CODE_EXAMPLES.md; improved formatting and navigation |
| 1.5     | 2026-02-01 | Original content from unified CODE_EXAMPLES.md                       |

______________________________________________________________________

## Maintenance

**Document owner**: DI+Effect framework team **Review cadence**: Required before every release

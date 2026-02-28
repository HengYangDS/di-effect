# 1. Core Concepts

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

> **Section goal**: define standard terms for DI, lifecycle, and lazy evaluation

### 1.1 Dependency Injection

> **Core**: standardize Injector/Registry/injectable; avoid IoC/Container/bean

| Standard term (EN)   | Gloss (EN)           | Forbidden terms                               | Notes                       |
| -------------------- | -------------------- | --------------------------------------------- | --------------------------- |
| Dependency Injection | dependency injection | IoC, inversion of control                     | Design pattern name         |
| Injector             | injector             | DI framework, Container, dependency container | Core class name             |
| injectable           | injectable           | component, bean                               | Decorator name              |
| dependency           | dependency           | -                                             | Full spelling (general use) |
| injection            | injection            | -                                             | Action noun                 |

**Note**: `dep` is a core enterprise term and a special abbreviation of `dependency` (see Section
2.3).

**See also**:

- Section 2.3: Computation.dep
- Section 2.4: dep vs ctx dual abstraction

#### 1.1.1 Dependency Identity - ADR-030

| Standard term (EN) | Gloss (EN)     | Forbidden terms                    | Notes                 |
| ------------------ | -------------- | ---------------------------------- | --------------------- |
| DepKey             | dependency key | raw string keys                    | SSOT identity wrapper |
| TypeKey            | type key       | implicit type \<-> name conversion | Wraps Python type     |
| NameKey            | name key       | ad-hoc string IDs                  | Wraps canonical name  |

**Rules**:

1. Use explicit key wrappers (`TypeKey`/`NameKey`) for identity.
2. Bare Python types are allowed as shorthand at API boundaries and normalized to `TypeKey`.
3. No implicit conversion between type and name keys.

**Example**:

```python
# Correct
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector

injector = Injector()
di = di.use(injector)


@di.register
class UserService:
    pass


# Incorrect
@di.component  # Do not use Spring terminology
class UserServicePrior:
    pass
```

### 1.2 Scope

| Standard term (EN) | Gloss (EN)      | Forbidden terms                      | Notes                      |
| ------------------ | --------------- | ------------------------------------ | -------------------------- |
| Scope              | scope           | lifecycle                            | Lifecycle concept          |
| `Scope.SINGLETON`  | singleton scope | global, shared                       | Global single instance     |
| `Scope.REQUEST`    | request scope   | Scope.SCOPED, scoped, request-scoped | Unique per request         |
| `Scope.SESSION`    | session scope   | session-scoped                       | Unique per session/tenant  |
| `Scope.TRANSIENT`  | transient scope | prototype, per-dependency            | New instance per injection |

**Example**:

```python
# Scope examples
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

di = di.use(Injector())


# Correct
@di.register(scope=Scope.SINGLETON)
class Database:
    pass


@di.register(scope=Scope.REQUEST)
class RequestContext:
    pass


# Incorrect
@di.register(scope="REQUEST")  # Do not use strings
class BadRequestContext:
    pass


@di.register(scope=Scope.PROTOTYPE)  # Do not use Spring terminology
class BadPrototype:
    pass
```

**Concepts**:

- **SINGLETON**: global lifecycle; created on startup, destroyed on shutdown
- **REQUEST**: request lifecycle; default scope = one `Injector.run()` call
- **SESSION**: session lifecycle; persists across related requests until cleared
- **TRANSIENT**: no lifecycle management; new instance on each injection

### 1.3 Lazy Loading

| Standard term (EN) | Gloss (EN)      | Forbidden terms                           | Notes               |
| ------------------ | --------------- | ----------------------------------------- | ------------------- |
| Lazy               | lazy proxy      | Provider, Deferred                        | Type name           |
| lazy evaluation    | lazy evaluation | deferred computation, lazy initialization | Evaluation strategy |
| `Lazy[T]`          | lazy type       | `Provider[T]`, `Deferred[T]`              | Generic type        |

**Example**:

```python
from typing import Generic, TypeVar, Any
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject

T = TypeVar("T")


class Provider(Generic[T]):
    pass


class ServiceB:
    def method(self) -> Any:
        return None


# Correct
class Consumer:
    def __init__(self, service: Lazy[Inject["ServiceB"]]) -> None:
        self.service = service  # deferred evaluation


# Incorrect
class ConsumerPrior:
    def __init__(
        self, service: Provider["ServiceB"]
    ) -> None:  # Do not use JSR-330 terms
        pass
```

---

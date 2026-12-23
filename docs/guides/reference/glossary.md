---
subject: di-effect:guides:reference:glossary
role: reference
state: canonical
relations:
  part_of: README.md
---

# Glossary

Standard terms of the di-effect packages. Use the term in the "Standard term" column; the "Forbidden
terms" column lists names the packages do not use for that concept.

**Core terms**:

- **Type-level (generics)**: `R, E, T` - single-letter initials scheme
- **Metadata (DI layer)**: `dep` - dependency declaration (symmetric with `ctx`)
- **Value-level (runtime)**: `ctx` - Effect runtime context

Back: [Guides - Reference](README.md)

---

## Core Terms - learn first

| Term                | Gloss (EN)  | Notes                                          |
| ------------------- | ----------- | ---------------------------------------------- |
| **Effect[R, E, T]** | effect      | Core monad; R=dependencies / E=error / T=value |
| **Result[E, T]**    | result      | Success/Failure enterprise standard            |
| **dep**             | dependency  | DI metadata (3 chars, symmetric with ctx)      |
| **ctx**             | context     | Effect runtime value                           |
| **Computation**     | computation | A function with its Effect and its dep map     |

### Data Platform Terms

| Term       | Gloss (EN)              | Notes                                       |
| ---------- | ----------------------- | ------------------------------------------- |
| **ds://**  | dataset identifier      | Logical dataset id for metadata and lineage |
| **dfs://** | DolphinDB database path | Physical DolphinDB database path            |

The section "Validation and Parity" below lists the adapter export and validation terms.

### Common Confusions

| Comparison                       | Key difference                                                 |
| -------------------------------- | -------------------------------------------------------------- |
| **R vs ctx**                     | Type-level (generic) vs value-level (runtime)                  |
| **dep vs ctx**                   | DI metadata layer vs Effect runtime layer                      |
| **dep vs resolved_dependencies** | Declared dep map (type-level) vs runtime resolved values       |
| **Effect vs Computation**        | Pure composition vs a function with its effect and its dep map |
| **Success/Failure vs Ok/Err**    | Enterprise self-documenting vs open-source shorthand           |
| **DI vs IoC**                    | Concrete implementation vs abstract design principle           |

---

## Dependency Injection

> **Core**: standardize Injector/Registry/injectable; avoid IoC/Container/bean

| Standard term (EN)   | Gloss (EN)           | Forbidden terms                               | Notes                       |
| -------------------- | -------------------- | --------------------------------------------- | --------------------------- |
| Dependency Injection | dependency injection | IoC, inversion of control                     | Design pattern name         |
| Injector             | injector             | DI framework, Container, dependency container | Core class name             |
| injectable           | injectable           | component, bean                               | Decorator name              |
| dependency           | dependency           | -                                             | Full spelling (general use) |
| injection            | injection            | -                                             | Action noun                 |

**Note**: `dep` is a core enterprise term and a special abbreviation of `dependency` (see
Computation below).

### Dependency Identity - DR-0030

| Standard term (EN) | Gloss (EN)     | Forbidden terms                    | Notes                 |
| ------------------ | -------------- | ---------------------------------- | --------------------- |
| DepKey             | dependency key | raw string keys                    | SSOT identity wrapper |
| TypeKey            | type key       | implicit type \<-> name conversion | Wraps Python type     |
| NameKey            | name key       | ad-hoc string IDs                  | Wraps canonical name  |

**Rules**:

1. Use explicit key wrappers (`TypeKey`/`NameKey`) for identity.
1. Bare Python types are allowed as shorthand at the `Injector` API and normalized to `TypeKey`;
   `Registry.register` accepts only a `TypeKey` or a `NameKey`.
1. No implicit conversion between type and name keys.

**Example**:

```python
from di_effect_core.injector.variants.core import Injector

injector = Injector()


@injector.register
class UserService:
    pass
```

**Reference**: [DR-0030](../../decisions/dr-0030-dependency-key-policy.md)

### Scope

| Standard term (EN) | Gloss (EN)      | Forbidden terms                      | Notes                      |
| ------------------ | --------------- | ------------------------------------ | -------------------------- |
| Scope              | scope           | lifecycle                            | Lifecycle concept          |
| `Scope.SINGLETON`  | singleton scope | global, shared                       | Global single instance     |
| `Scope.REQUEST`    | request scope   | Scope.SCOPED, scoped, request-scoped | Unique per request         |
| `Scope.SESSION`    | session scope   | session-scoped                       | Unique per session/tenant  |
| `Scope.TRANSIENT`  | transient scope | prototype, per-dependency            | New instance per injection |

**Example**:

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope

injector = Injector()


@injector.register(scope=Scope.SINGLETON)
class Database:
    pass


@injector.register(scope=Scope.REQUEST)
class RequestContext:
    pass
```

**Concepts**:

- **SINGLETON**: the default scope; one instance, created on first resolution. `Injector.shutdown()`
  invokes the pre-destroy hooks of singleton instances.
- **REQUEST**: one instance per request scope, entered with `Injector.scope()`. Resolving outside a
  request scope raises `InvalidScopeError`.
- **SESSION**: one instance per session scope, entered with `Injector.session_scope()`; it persists
  across request scopes until `Injector.clear_session()`.
- **TRANSIENT**: no lifecycle management; new instance on each injection

### Lazy Loading

| Standard term (EN) | Gloss (EN)      | Forbidden terms                           | Notes               |
| ------------------ | --------------- | ----------------------------------------- | ------------------- |
| Lazy               | lazy proxy      | Provider, Deferred                        | Type name           |
| lazy evaluation    | lazy evaluation | deferred computation, lazy initialization | Evaluation strategy |
| `Lazy[T]`          | lazy type       | `Provider[T]`, `Deferred[T]`              | Generic type        |

**Example**:

```python
from typing import Any
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject


class ServiceB:
    def method(self) -> Any:
        return None


class Consumer:
    def __init__(self, service: Lazy[Inject["ServiceB"]]) -> None:
        self.service = service  # deferred evaluation
```

---

## Effect System

### Effect Monad

| Standard term (EN) | Gloss (EN) | Forbidden terms          | Notes                   |
| ------------------ | ---------- | ------------------------ | ----------------------- |
| Effect             | effect     | IO, Task                 | Monad type name         |
| Monad              | monad      | -                        | Category theory concept |
| Functor            | functor    | -                        | Category theory concept |
| flat_map           | flat map   | chain, flatMap, >>=      | Monad flat_map          |
| map                | map        | fmap                     | Functor map             |
| pure               | pure       | of, return, unit         | Lift operation          |
| run                | run        | execute, eval, interpret | Execute operation       |

**Example**:

```python
from di_effect_core.effect.core import Effect

effect = Effect.pure(1)

effect.flat_map(lambda x: Effect.pure(x * 2))
effect.map(lambda x: x + 1)
Effect.pure(42)
ctx = {}
effect.run(ctx)
```

**Naming rationale**:

- `flat_map`: Python community standard (RxPY, returns)
- `map`: consistent with built-in `map()`
- `pure`: functional programming convention
- `run`: conveys "execute effects"

### Result Monad

> **Core**: Success/Failure replace Ok/Err (enterprise self-documentation)

| Term                | Notes                                          | Forbidden          |
| ------------------- | ---------------------------------------------- | ------------------ |
| **Success/Failure** | Constructors (enterprise standard)             | Ok/Err, Right/Left |
| `Result[E, T]`      | E=error, T=success value                       | Ok/Err, Left/Right |
| UnwrapError         | Boundary exception carrying interrupted Result | -                  |
| error_chain         | Enterprise extension (distributed tracing)     | -                  |
| with_tracing/audit  | Enterprise feature (core Result metadata)      | -                  |

**Enterprise benefits**: (1) self-documenting (2) no Rust background needed (3) supports
error_chain/tracing/audit.

**Example**:

```python
import logging
from di_effect_core.result.outcomes import Success

logger = logging.getLogger(__name__)

result = Success(42)  # semantics are explicit
if result.is_success():
    value = result.value

    # Enterprise features
    result.with_tracing({"trace_id": "123"}).with_audit({"user": "admin"})
    for exc in result.error_chain:  # distributed root-cause analysis
        logger.error(exc)
```

- **Core combinators**: map / flat_map / map_error / or_else / fold / sequence / traverse
  (fail-fast).
- **Extension combinators**: map_or/map_or_else, apply, zip/zip_with, swap, ensure
  (`di_effect_core.result.combinators`); inspections via inspect_success/inspect_failure
  (`di_effect_core.result.inspectors`).
- **Types**: `class Result(Generic[E, T]): pass` | `class Success(Result[E, T]): pass` |
  `class Failure(Result[E, T]): pass`

**Reference**: [DR-0023](../../decisions/dr-0023-result-type-definition.md)

### Computation

| Standard term (EN) | Gloss (EN)    | Forbidden terms                 | Notes                                        |
| ------------------ | ------------- | ------------------------------- | -------------------------------------------- |
| Computation        | computation   | Program, Action                 | Type name                                    |
| from_function      | from function | of, lift                        | Constructor                                  |
| **dep**            | dependency    | dependencies, deps, requirement | Attribute name (concise enterprise standard) |

**Boundary**: Computation holds a function, its Effect and its dependency map; it is not a separate
FP abstraction.

**Example**:

```python
from di_effect_core.computation.core import Computation
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


class Database:
    pass


def handler(db: Inject[Database]) -> Result[Exception, Database]:
    return Result.success(db)


comp = Computation.from_function(handler)
dep = comp.dep  # MapBackend snapshot {'db': Database} - type-level
```

**Naming rationale**:

- `dep`: concise (3 chars), common abbreviation, unambiguous
- Balances readability and brevity (same philosophy as `ctx`)

**Reference**: [DR-0002](../../decisions/dr-0002-effect-five-layer.md)

### dep vs ctx - dual abstraction

> **Core**: dep = DI metadata layer (infrastructure), ctx = Effect layer (application)

| Term    | Layer                      | Usage                               | Primary users                    |
| ------- | -------------------------- | ----------------------------------- | -------------------------------- |
| **dep** | Type-level / DI layer      | dependency declaration, DI metadata | infrastructure team / architects |
| **ctx** | Value-level / Effect layer | runtime context, Effect execution   | application developers           |

**Key differences**: (1) separation of concerns (what you need vs how you use it) (2) different
teams (architecture vs business) (3) symmetric 3-character names.

**Runtime resolution output**: Injector resolves `dep` into a runtime dict named
`resolved_dependencies` (do not use `deps`).

**Example**:

```python
from typing import Any
from di_effect_core.effect.core import Effect
from di_effect_core.exceptions.base import Error
from di_effect_core.result.base import Result


class User:
    pass


class Database:
    def find_user(self, user_id: int) -> Any:
        return Result.success(User())


class AppContext:
    def __init__(self, db: Database) -> None:
        self.db = db


## ctx: Effect layer (application)
def get_user(id: int) -> Effect[AppContext, Error, User]:
    def _run(ctx: AppContext) -> Result[Error, User]:  # ctx = runtime value
        return ctx.db.find_user(id)

    return Effect(_run)


ctx = AppContext(db=Database())
result = get_user(42).run(ctx)
```

**Type note**: In `Effect[R, E, T]`, R is a generic type (e.g., AppContext) and ctx is its runtime
value.

**Reference**: [DR-0002](../../decisions/dr-0002-effect-five-layer.md),
[DR-0004](../../decisions/dr-0004-di-run-return.md)

---

## Architecture Concepts

### Dependency Graph

| Standard term (EN) | Gloss (EN)       | Forbidden terms | Notes                       |
| ------------------ | ---------------- | --------------- | --------------------------- |
| DependencyGraph    | dependency graph | -               | Class name                  |
| topological_sort   | topological sort | topo_sort       | Method name (full spelling) |
| detect_cycles      | cycle detection  | find_cycles     | Method name                 |

### Registry

| Standard term (EN) | Gloss (EN)     | Forbidden terms | Notes                             |
| ------------------ | -------------- | --------------- | --------------------------------- |
| Registry           | registry       | Container       | Class name                        |
| register           | register       | add, put        | Method of `Injector` and Registry |
| resolve            | resolve        | lookup          | Method of `Injector`              |
| override           | override       | replace         | Keyword argument of `register`    |
| get_global_version | global version | version, ver    | Method of `Registry`              |

**Example**:

```python
from di_effect_core.injector.variants.core import Injector


class UserService:
    pass


injector = Injector()
mock = UserService()

injector.register(UserService)
injector.resolve(UserService)
injector.register(UserService, lambda: mock, override=True)
```

---

## Concurrency Model

### Async

| Standard term (EN) | Gloss (EN)     | Forbidden terms         | Notes       |
| ------------------ | -------------- | ----------------------- | ----------- |
| async              | async          | asynchronous            | Keyword     |
| await              | await          | -                       | Keyword     |
| AsyncInjector      | async injector | AsyncEffect, TaskEffect | Class name  |
| run                | async run      | run_async, arun         | Method name |

**Example**:

```python
import asyncio

from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.result.base import Result


async def fetch_data() -> Result[Exception, dict]:
    return Result.success({"url": "https://example.com/data"})


async def run_flow() -> Result[Exception, dict]:
    async_injector = AsyncInjector()
    return await async_injector.run(fetch_data)


result = asyncio.run(run_flow())
```

---

## Error Handling

### Exception Types

| Standard term (EN)      | Gloss (EN)                 | Forbidden terms                                | Notes           |
| ----------------------- | -------------------------- | ---------------------------------------------- | --------------- |
| DependencyNotFoundError | dependency not found error | MissingDependencyError                         | Exception class |
| DependencyCycleError    | circular dependency error  | CircularDependencyError, CyclicDependencyError | Exception class |
| InjectionError          | injection error            | -                                              | Exception class |

The injector raises these errors; each inherits from `di_effect_core.exceptions.base.Error`.

**Example**:

```python
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.injector.variants.core import Injector


class Database:
    pass


try:
    Injector().resolve(Database)
except DependencyNotFoundError as error:
    message = str(error)  # "Cannot resolve: Database"
```

**Reference**: [DR-0007](../../decisions/dr-0007-exceptions-implementation.md)

---

## Type System

### Generic Types - single-letter scheme

> **Core**: R = Requirement, E = Error, T = Type (initial-letter convention)

| Term  | Meaning                   | Notes                  |
| ----- | ------------------------- | ---------------------- |
| **R** | dependency type (generic) | initial of Requirement |
| **E** | error type (generic)      | initial of Error       |
| **T** | value type (generic)      | initial of Type        |

**Standard signatures**: `Effect[R, E, T]` | `Result[E, T]` | `Computation[R, E, T]`

**Rationale**: (1) matching initials (2) FP tradition (Haskell/Scala/Rust) (3) concise (4)
separation of type/value (R vs ctx). **See** [DR-0002](../../decisions/dr-0002-effect-five-layer.md)

**Type-level vs value-level**: R is the generic type; ctx is the runtime value.

**Example**:

```python
from typing import Any
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from di_effect_core.effect.core import Effect


class User:
    def __init__(self, user_id: int) -> None:
        self.user_id = user_id


class Database:
    def find_user(self, user_id: int) -> Any:
        return User(user_id)


class UserNotFound(Exception):
    pass


def get_user(id: int) -> Effect[Database, UserNotFound, User]:
    def _run(ctx: Database) -> Result[UserNotFound, User]:  # ctx is runtime value of R
        return Success(ctx.find_user(id))

    return Effect(_run)
```

---

## Testing Terminology

### Testing Tools

| Standard term (EN) | Gloss (EN) | Forbidden terms | Notes              |
| ------------------ | ---------- | --------------- | ------------------ |
| override           | override   | replace         | Temporary override |

**Example**:

```python
from di_effect_core.injector.variants.core import Injector


class EmailService:
    def __init__(self) -> None:
        self.sent = []

    def send(self, to: str, msg: str) -> None:
        self.sent.append((to, msg))


mock_email = EmailService()
injector = Injector()
injector.register(EmailService, lambda: mock_email, override=True)

## Test isolation via new Injector
test_injector = Injector()
```

### Validation and Parity

| Standard term (EN)            | Gloss (EN)                    | Forbidden terms                              | Notes                                                                                        |
| ----------------------------- | ----------------------------- | -------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Deterministic export ordering | deterministic export ordering | export determinism, deterministic exports    | Stable adapter export identifiers and ordering with fixed tie-breakers                       |
| Local parity                  | local parity                  | local equivalence, local/orchestrator parity | Local Injector behavior matches adapter export semantics                                     |
| Adapter parity                | adapter parity                | cross-orchestrator parity                    | Exports across orchestrators preserve equivalent semantics                                   |
| Strict validation             | strict validation             | hard validation                              | `strict=True`: invalid metadata is an error; the registry's default, `strict = false`, warns |
| Runtime context               | runtime context (adapter)     | run context                                  | Normalized `run_id/task_id/schedule_time/attempt/upstream_tasks`                             |

---

## FAQ

### Why use `dep` instead of `dependencies`?

**A**: 3 characters symmetric with `ctx`; high-frequency usage benefits from brevity.

### What is the difference between `R` and `ctx`?

**A**: **Type-level vs value-level**: R is the generic parameter (`Effect[R, E, T]`), ctx is the
runtime value (`_run(ctx: R)`). Analogy: R = "car" type, ctx = "my red Tesla" instance.

### Why Success/Failure instead of Ok/Err?

**A**: **Enterprise self-documentation**: code reviews are instantly clear; onboarding is easier;
long-term readability. Ok/Err assumes Rust knowledge and can be ambiguous.

### Will `dep` and `ctx` be confused?

**A**: No. **Different layers**: dep = DI metadata layer (infrastructure team), ctx = Effect layer
(application developers).

### What does `Effect[R, E, T]` mean?

**A**: **Initials**: R = Requirement (dependencies), E = Error, T = Type (value). Mnemonic: R-E-T.

### When to use `Computation` vs `Effect`?

**A**: **Pure vs injected**: Effect = pure business logic composition; Computation = a function with
its Effect and the dependency map `dep` that an injector resolves before it runs the effect.
Relationship: `Computation = function + Effect + dep`. **See**
[DR-0002](../../decisions/dr-0002-effect-five-layer.md)

### Why forbid `IoC`?

**A**: **Precision**: IoC is too abstract (design principle); DI is concrete (implementation).
Martin Fowler: "DI is a form of IoC." Analogy: say "singleton pattern" rather than "design pattern."

### Why single-letter `R,E,T` instead of `Ctx, Err, Type`?

**A**: **Initials tradition**: (1) matching initials (2) FP standard (Haskell/Scala/Rust) (3)
concise (4) type/value separation (R vs ctx) (5) consistency. **See**
[DR-0002](../../decisions/dr-0002-effect-five-layer.md)

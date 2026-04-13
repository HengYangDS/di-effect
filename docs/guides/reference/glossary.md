# Glossary

- **Version**: 2.9 - dataset identifiers and artifact terminology
- **Last Updated**: 2026-03-01
- **Purpose**: Standard terminology for the di-effect-core enterprise framework
- **Perspective**: Enterprise framework core (foundation for unlimited extensibility)
- **Status**: Active
- **Reference map**: [Reference Guides Index](README.md)

**Core terms**:

- **Type-level (generics)**: `R, E, T` - single-letter initials scheme
- **Metadata (DI layer)**: `dep` - dependency declaration (symmetric with `ctx`)
- **Value-level (runtime)**: `ctx` - Effect runtime context

## Section Index

This document is split into focused sections:

- [Usage Notes](#usage-notes)
- [Quick Index](#quick-index)
- [Core Concepts](#core-concepts)
- [Effect System](#effect-system)
- [Architecture Concepts](#architecture-concepts)
- [Concurrency Model](#concurrency-model)
- [Error Handling](#error-handling)
- [ADR Terminology](#adr-terminology)
- [ADR-007: Exceptions Implementation
  Strategy](#adr-007-exceptions-implementation-strategy)
- [Architecture Decision 030 # use ADR](#architecture-decision-030--use-adr)
- [Performance Terminology](#performance-terminology)
- [Type System](#type-system)
- [Testing Terminology](#testing-terminology)
- [Documentation Terminology](#documentation-terminology)
- [Forbidden Abbreviations](#forbidden-abbreviations)
- [Terminology Quick Map - EN Gloss](#terminology-quick-map---en-gloss)
- [FAQ](#faq)
- [Version History](#version-history)
- [Terminology Review Process](#terminology-review-process)

For cross-links and navigation, use the section index above.

______________________________________________________________________

## Usage Notes

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

This document defines the standard terminology used across all design docs and code, following
**enterprise framework design principles**:

- **Completeness over brevity**: cover all enterprise scenarios
- **Self-documentation over minimalism**: prioritize collaboration and code review
- **Long-term maintenance over short-term convenience**: 10+ year lifecycle
- **Extensibility over purity**: reserve all extension points for the future

______________________________________________________________________

## Naming Principles

Follow the classic translation triad:

- **Faithfulness**: convey the concept accurately
- **Expressiveness**: clear and readable
- **Elegance**: concise and conventional

### Requirements

1. **Must use** terms in the "Standard term" column
1. **Must not use** terms in the "Forbidden terms" column
1. Prefer English terms in code; keep comments in English for consistency

______________________________________________________________________

## Quick Index

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

> **How to use**: locate terms quickly by alphabet or frequency; use comparisons to resolve common
> confusions

______________________________________________________________________

## Core Terms - learn first

| Term                | Gloss (EN)  | Section  | Notes                                          |
| ------------------- | ----------- | -------- | ---------------------------------------------- |
| **Effect[R, E, T]** | effect      | 2.1, 8.1 | Core monad; R=dependencies / E=error / T=value |
| **Result[E, T]**    | result      | 2.2      | Success/Failure enterprise standard            |
| **dep**             | dependency  | 2.3      | DI metadata (3 chars, symmetric with ctx)      |
| **ctx**             | context     | 2.4      | Effect runtime value                           |
| **Computation**     | computation | 2.3      | Policy wrapper over Effect + metadata          |

- **Alphabet index**: C([Computation](#computation), [`ctx`](#dep-vs-ctx---dual-abstraction)) |
  D([Dependency Injection](#dependency-injection), [`dep`](#computation),
  [Dependency Graph](#dependency-graph)) | E([Effect Monad](#effect-monad),
  [Generic Types](#generic-types---single-letter-scheme)) | F([Result Monad](#result-monad)) |
  I([Dependency Injection](#dependency-injection), [Registry](#registry)) |
  L([Lazy Loading](#lazy-loading)) | R([Result Monad](#result-monad), [Registry](#registry),
  [Generic Types](#generic-types---single-letter-scheme)) | S([Result Monad](#result-monad),
  [Scope](#scope)) | T([Generic Types](#generic-types---single-letter-scheme))
- **Category index**: Dependency injection ([Dependency Injection](#dependency-injection),
  [Registry](#registry)) | Type system ([Effect Monad](#effect-monad),
  [Result Monad](#result-monad), [Generic Types](#generic-types---single-letter-scheme)) |
  Lifecycle ([Scope](#scope)) | Architecture ([Dependency Graph](#dependency-graph)) |
  Enterprise features ([Result Monad](#result-monad))

### Data Platform Terms

| Term                              | Gloss (EN)                    | Section | Notes                                       |
| --------------------------------- | ----------------------------- | ------- | ------------------------------------------- |
| **ds://**                         | dataset identifier            | 9.2     | Logical dataset id for metadata and lineage |
| **dfs://**                        | DolphinDB database path       | 9.2     | Physical DolphinDB database path            |
| **Deterministic export ordering** | deterministic export ordering | 9.2     | Adapter export stability gate               |
| **Local parity**                  | local parity                  | 9.2     | Local Injector vs adapter equivalence       |
| **Adapter parity**                | adapter parity                | 9.2     | Cross-orchestrator export equivalence       |
| **Strict validation**             | strict validation             | 9.2     | CI policy mode, errors on invalid metadata  |
| **Runtime context**               | runtime context               | 9.2     | Normalized AdapterContext fields            |

### Common Confusions

| Comparison                       | Key difference                                                      | See                                                        |
| -------------------------------- | ------------------------------------------------------------------- | ---------------------------------------------------------- |
| **R vs ctx**                     | Type-level (generic) vs value-level (runtime)                       | [dep vs ctx](#dep-vs-ctx---dual-abstraction), [FAQ](#faq)  |
| **dep vs ctx**                   | DI metadata layer vs Effect runtime layer                           | [dep vs ctx](#dep-vs-ctx---dual-abstraction), [FAQ](#faq)  |
| **dep vs resolved_dependencies** | Declared dep map (type-level) vs runtime resolved values            | [dep vs ctx](#dep-vs-ctx---dual-abstraction)               |
| **Effect vs Computation**        | Pure composition vs policy wrapper with metadata (dep/policy/hooks) | [Computation](#computation), [FAQ](#faq)                   |
| **Success/Failure vs Ok/Err**    | Enterprise self-documenting vs open-source shorthand                | [Result Monad](#result-monad), [FAQ](#faq)                 |
| **DI vs IoC**                    | Concrete implementation vs abstract design principle                | [Dependency Injection](#dependency-injection), [FAQ](#faq) |

______________________________________________________________________

## Quick Map Core Concepts

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

> **Section goal**: define standard terms for DI, lifecycle, and lazy evaluation

______________________________________________________________________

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
[Computation](#computation)).

**See also**:

- [Computation](#computation): `Computation.dep`
- [dep vs ctx - dual abstraction](#dep-vs-ctx---dual-abstraction): `dep` vs `ctx`

### Dependency Identity - ADR-030

| Standard term (EN) | Gloss (EN)     | Forbidden terms                    | Notes                 |
| ------------------ | -------------- | ---------------------------------- | --------------------- |
| DepKey             | dependency key | raw string keys                    | SSOT identity wrapper |
| TypeKey            | type key       | implicit type \<-> name conversion | Wraps Python type     |
| NameKey            | name key       | ad-hoc string IDs                  | Wraps canonical name  |

**Rules**:

1. Use explicit key wrappers (`TypeKey`/`NameKey`) for identity.
1. Bare Python types are allowed as shorthand at API boundaries and normalized to `TypeKey`.
1. No implicit conversion between type and name keys.

**Example**:

```python
## Correct
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector

injector = Injector()
di = di.use(injector)


@di.register
class UserService:
    pass


## Incorrect
@di.component  # Do not use Spring terminology
class UserServicePrior:
    pass
```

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
## Scope examples
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

di = di.use(Injector())


## Correct
@di.register(scope=Scope.SINGLETON)
class Database:
    pass


@di.register(scope=Scope.REQUEST)
class RequestContext:
    pass


## Incorrect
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

### Lazy Loading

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


## Correct
class Consumer:
    def __init__(self, service: Lazy[Inject["ServiceB"]]) -> None:
        self.service = service  # deferred evaluation


## Incorrect
class ConsumerPrior:
    def __init__(
        self, service: Provider["ServiceB"]
    ) -> None:  # Do not use JSR-330 terms
        pass
```

______________________________________________________________________

## Effect System

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Effect Monad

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
from di_effect_core.runtime.effect import Effect

effect = Effect.pure(1)

## Correct
effect.flat_map(lambda x: Effect.pure(x * 2))
effect.map(lambda x: x + 1)
Effect.pure(42)
ctx = {}
effect.run(ctx)

## Incorrect (avoid non-standard aliases)
effect.chain(lambda x: Effect.pure(x * 2))  # Alias term
effect.flatMap(lambda x: x * 2)  # Scala term
effect >>= lambda x: x * 2  # Haskell operator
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
error_chain/tracing/audit. **See** FAQ Q3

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
- **Extension combinators**: map_or/map_or_else, apply, zip/zip_with, swap (only when Success holds
  Exception), ensure (`di_effect_core.result.combinators`); inspections via
  inspect_success/inspect_failure (`di_effect_core.result.inspectors`).
- **Types**: `class Result(Generic[E, T]): pass` | `class Success(Result[E, T]): pass` |
  `class Failure(Result[E, T]): pass`

**Reference**: ADR-023

### Computation

| Standard term (EN) | Gloss (EN)    | Forbidden terms                 | Notes                                        |
| ------------------ | ------------- | ------------------------------- | -------------------------------------------- |
| Computation        | computation   | Program, Action                 | Type name                                    |
| from_function      | from function | of, lift                        | Constructor                                  |
| **dep**            | dependency    | dependencies, deps, requirement | Attribute name (concise enterprise standard) |
| return_type        | return type   | result_type                     | Attribute name                               |

**Policy boundary**: Computation is a policy wrapper over Effect (metadata/policy/hooks), not a
separate FP abstraction.

**Example**:

```python
from di_effect_core.computation.core import Computation
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


class Database:
    pass


## Correct
def handler(db: Inject[Database]) -> Result[Exception, Database]:
    return Result.success(db)


comp = Computation.from_function(handler)
dep = comp.dep  # concise name

## Incorrect (avoid aliases)
comp = Computation.of(handler)  # do not add aliases
```

**Naming rationale**:

- `dep`: concise (3 chars), common abbreviation, unambiguous
- Balances readability and brevity (same philosophy as `ctx`)

**Reference**:

- ADR-002: Five-Layer Effect Architecture
- [dep vs ctx - dual abstraction](#dep-vs-ctx---dual-abstraction)

### dep vs ctx - dual abstraction

> **Core**: dep = DI metadata layer (infrastructure), ctx = Effect layer (application)

| Term    | Layer                      | Usage                               | Primary users                    |
| ------- | -------------------------- | ----------------------------------- | -------------------------------- |
| **dep** | Type-level / DI layer      | dependency declaration, DI metadata | infrastructure team / architects |
| **ctx** | Value-level / Effect layer | runtime context, Effect execution   | application developers           |

**Key differences**: (1) separation of concerns (what you need vs how you use it) (2) different
teams (architecture vs business) (3) symmetric 3-character names. **See** FAQ Q4

**Runtime resolution output**: Injector resolves `dep` into a runtime dict named
`resolved_dependencies` (do not use `deps`).

**Example**:

```python
## dep: DI metadata layer (infrastructure)
from typing import Any
from di_effect_core.runtime.di import di
from di_effect_core.runtime.effect import Effect
from di_effect_core.exceptions.base import Error
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


class Database:
    def find_user(self, user_id: int) -> Any:
        return User()


class PostgreSQL(Database):
    pass


class User:
    pass


class AppContext:
    def __init__(self, db: Database) -> None:
        self.db = db


injector = Injector()
di = di.use(injector)


@di.register
class UserService:
    def __init__(self, db: Inject[Database]) -> None:
        self.db = db


## dep: DI metadata layer (infrastructure)
comp = injector.get_computation(UserService)
dep = comp.dep  # MapBackend snapshot {'db': Database} - type-level


## ctx: Effect layer (application)
def get_user(id: int) -> Effect[AppContext, Error, User]:
    def _run(ctx: AppContext) -> Result[Error, User]:  # ctx = runtime value
        return ctx.db.find_user(id)

    return Effect(_run)


ctx = AppContext(db=PostgreSQL())
result = get_user(42).run(ctx)
```

**Type note**: In `Effect[R, E, T]`, R is a generic type (e.g., AppContext) and ctx is its runtime
value. **See** [Generic Types - single-letter scheme](#generic-types---single-letter-scheme) and
[FAQ](#faq).

**Reference**: [ADR-002](../../adr/accepted/adr-002-effect-five-layer.md),
[ADR-004](../../adr/accepted/adr-004-di-run-return.md)

______________________________________________________________________

## Architecture Concepts

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Dependency Graph

| Standard term (EN) | Gloss (EN)        | Forbidden terms  | Notes                       |
| ------------------ | ----------------- | ---------------- | --------------------------- |
| DependencyGraph    | dependency graph  | -                | Class name                  |
| topological_sort   | topological sort  | topo_sort        | Method name (full spelling) |
| detect_cycles      | cycle detection   | find_cycles      | Method name                 |
| recursion_stack    | recursion stack   | rec_stack, stack | Variable name               |
| cycle_start_index  | cycle start index | idx, start       | Variable name               |
| visited            | visited set       | -                | Variable name               |

**Example**:

```python
## Correct
from typing import Any

node = "A"


def detect_cycles_correct(self) -> Any:
    recursion_stack = []  # full name
    cycle_start_index = recursion_stack.index(node)
    return cycle_start_index


## Incorrect (avoid abbreviations)
def detect_cycles_incorrect(self) -> Any:
    rec_stack = []  # do not abbreviate
    idx = rec_stack.index(node)  # do not abbreviate
    return idx
```

**Naming rationale**:

- Full descriptive names improve readability and reduce cognitive load

### Registry

| Standard term (EN) | Gloss (EN)     | Forbidden terms | Notes         |
| ------------------ | -------------- | --------------- | ------------- |
| Registry           | registry       | Container       | Class name    |
| register           | register       | add, put        | Method name   |
| resolve            | resolve        | get, lookup     | Method name   |
| override           | override       | replace         | Method name   |
| global_version     | global version | version, ver    | Property name |

**Example**:

```python
from di_effect_core.registry.registry import Registry


class UserService:
    pass


registry = Registry()

## Correct
factory = lambda: UserService()
mock = lambda: UserService()
registry.register(UserService, factory)
registry.resolve(UserService)
registry.override(UserService, mock)

## Incorrect
registry.add(UserService, factory)  # unclear semantics
registry.get(UserService)  # confused with dict
```

______________________________________________________________________

## Concurrency Model

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Thread Safety

| Standard term (EN) | Gloss (EN)   | Forbidden terms             | Notes          |
| ------------------ | ------------ | --------------------------- | -------------- |
| thread_safe        | thread-safe  | threadsafe, concurrent_safe | Parameter name |
| thread_local       | thread-local | threadlocal                 | Storage type   |
| lock               | lock         | mutex                       | Variable name  |
| atomic             | atomic       | -                           | Adjective      |

**Example**:

```python
## Correct
import threading
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

di = di.use(Injector())


@di.register(scope=Scope.SINGLETON)
class Service:
    def __init__(self) -> None:
        self._lock = threading.Lock()


## Incorrect
@di.register(threadsafe=True)  # use underscore separation
class BadService:
    pass
```

### Async

| Standard term (EN) | Gloss (EN)     | Forbidden terms         | Notes       |
| ------------------ | -------------- | ----------------------- | ----------- |
| async              | async          | asynchronous            | Keyword     |
| await              | await          | -                       | Keyword     |
| AsyncInjector      | async injector | AsyncEffect, TaskEffect | Class name  |
| run                | async run      | run_async, arun         | Method name |

**Example**:

```python
## Correct
from typing import Any


class _HttpClient:
    async def get(self, url: str) -> Any:
        return {"url": url}


http_client = _HttpClient()
url = "https://example.com/data"


async def fetch_data() -> Any:
    result = await http_client.get(url)
    return result


from di_effect_core.injector.asyncio import AsyncInjector


async def run_flow() -> Any:
    async_injector = AsyncInjector()
    return await async_injector.run(fetch_data)


## Incorrect (deprecated name not allowed)
## await async_injector.run_async(fetch_data)
```

______________________________________________________________________

## Error Handling

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Exception Types

| Standard term (EN)      | Gloss (EN)                 | Forbidden terms                                | Notes           |
| ----------------------- | -------------------------- | ---------------------------------------------- | --------------- |
| DependencyNotFoundError | dependency not found error | MissingDependencyError                         | Exception class |
| DependencyCycleError    | circular dependency error  | CircularDependencyError, CyclicDependencyError | Exception class |
| CompilationError        | compilation error          | BuildError                                     | Exception class |
| InjectionError          | injection error            | -                                              | Exception class |

**Example**:

```python
## Exceptions
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.exceptions.cycle import DependencyCycleError


class MissingDependencyError(Exception):
    pass


## Correct
dep_type = "Database"
cycle = ["UserService", "Database"]
raise DependencyNotFoundError(f"Cannot find {dep_type}")
raise DependencyCycleError(f"Cycle: {cycle}")

## Incorrect
raise MissingDependencyError("Database")  # less precise semantics
```

______________________________________________________________________

## ADR Terminology

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Architectural Decision Records

| Standard term (EN) | Gloss (EN)                    | Forbidden terms       | Notes                 |
| ------------------ | ----------------------------- | --------------------- | --------------------- |
| ADR                | architectural decision record | Architecture Decision | Abbreviation          |
| decision           | decision                      | -                     | Noun                  |
| rationale          | rationale                     | reason                | Decision rationale    |
| consequences       | consequences                  | impacts               | Decision consequences |
| status             | status                        | -                     | Decision status       |
| accepted           | accepted                      | approved              | Status value          |
| rejected           | rejected                      | declined              | Status value          |
| deprecated         | deprecated                    | -                     | Status value          |

**Example**:

```markdown
## Correct
```

______________________________________________________________________

## ADR-007: Exceptions Implementation Strategy

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

All framework errors inherit from Error; tests verify context and fingerprint.

______________________________________________________________________

## Incorrect

### Architecture Decision 030 # use ADR

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Performance Terminology

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Optimization

| Standard term (EN) | Gloss (EN)        | Forbidden terms      | Notes                        |
| ------------------ | ----------------- | -------------------- | ---------------------------- |
| compilation        | compilation       | build                | Dependency graph compilation |
| cache              | cache             | -                    | Noun                         |
| performance check  | performance check | benchmark, perf_test | Noun                         |
| throughput         | throughput        | -                    | Performance metric           |
| latency            | latency           | -                    | Performance metric           |

**Example**:

```python
## Correct
from typing import Any

compilation_time = 10  # ms
cache_hit_rate = 0.95


def run_performance_check() -> Any:
    return {"compilation_time": compilation_time, "cache_hit_rate": cache_hit_rate}


performance_result = run_performance_check()

## Incorrect
build_time = 10  # compilation is not build
```

______________________________________________________________________

## Type System

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Generic Types - single-letter scheme

> **Core**: R = Requirement, E = Error, T = Type (initial-letter convention)

| Term  | Meaning                   | Notes                  |
| ----- | ------------------------- | ---------------------- |
| **R** | dependency type (generic) | initial of Requirement |
| **E** | error type (generic)      | initial of Error       |
| **T** | value type (generic)      | initial of Type        |

**Standard signatures**: `Effect[R, E, T]` | `Result[E, T]` | `Computation[R, E, T]`

**Rationale**: (1) matching initials (2) FP tradition (Haskell/Scala/Rust) (3) concise (4)
separation of type/value (R vs ctx). v2.2 deprecated the multi-letter Ctx scheme. **See**
[FAQ](#faq), [ADR-002](../../adr/accepted/adr-002-effect-five-layer.md)

**Type-level vs value-level**: R is the generic type; ctx is the runtime value. **See**
[FAQ](#faq), [dep vs ctx - dual abstraction](#dep-vs-ctx---dual-abstraction)

**Example**:

```python
## Type definition
from typing import Callable, Generic, TypeVar, Any
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success

R = TypeVar("R")
E = TypeVar("E")
T = TypeVar("T")


class Database:
    def find_user(self, user_id: int) -> Any:
        return User(user_id)


class UserNotFound(Exception):
    pass


class User:
    def __init__(self, user_id: int) -> None:
        self.user_id = user_id


## Type definition
class Effect(Generic[R, E, T]):
    _run: Callable[[R], Result[E, T]]


## Usage
def get_user(id: int) -> Effect[Database, UserNotFound, User]:
    def _run(ctx: Database) -> Result[UserNotFound, User]:  # ctx is runtime value of R
        return Success(ctx.find_user(id))

    return Effect(_run)
```

**Reference**: ADR-002

______________________________________________________________________

## Testing Terminology

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Testing Tools

| Standard term (EN) | Gloss (EN) | Forbidden terms | Notes              |
| ------------------ | ---------- | --------------- | ------------------ |
| mock               | mock       | fake, stub      | Test double        |
| override           | override   | replace         | Temporary override |
| reset              | reset      | clear           | Reset state        |
| snapshot           | snapshot   | backup          | Saved state        |

**Example**:

```python
## Correct
from di_effect_core.injector.core import Injector


class EmailService:
    def __init__(self) -> None:
        self.sent = []

    def send(self, to: str, msg: str) -> None:
        self.sent.append((to, msg))


mock_email = EmailService()

injector = Injector()
injector.register(EmailService, lambda: mock_email, override=True)

## Test isolation via new Injector (reset/snapshot semantics)
test_injector = Injector()
```

### Validation and Parity

| Standard term (EN)            | Gloss (EN)                    | Forbidden terms                              | Notes                                                                  |
| ----------------------------- | ----------------------------- | -------------------------------------------- | ---------------------------------------------------------------------- |
| Deterministic export ordering | deterministic export ordering | export determinism, deterministic exports    | Stable adapter export identifiers and ordering with fixed tie-breakers |
| Local parity                  | local parity                  | local equivalence, local/orchestrator parity | Local Injector behavior matches adapter export semantics               |
| Adapter parity                | adapter parity                | cross-orchestrator parity                    | Exports across orchestrators preserve equivalent semantics             |
| Strict validation             | strict validation             | hard validation                              | CI mode: invalid metadata -> error; runtime warns                      |
| Runtime context               | runtime context (adapter)     | run context                                  | Normalized `run_id/task_id/schedule_time/attempt/upstream_tasks`       |

______________________________________________________________________

## Documentation Terminology

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Document Types

| Standard term (EN)   | Gloss (EN)             | Forbidden terms        | Notes                  |
| -------------------- | ---------------------- | ---------------------- | ---------------------- |
| SSOT                 | single source of truth | Single Source of Truth | Abbreviation preferred |
| Glossary             | glossary               | Dictionary, Terms      | Document name          |
| Quick Reference      | quick reference        | Cheat Sheet            | Document name          |
| Implementation Guide | implementation guide   | How-to Guide           | Document name          |

### Repo Artifacts

| Standard term (EN) | Gloss (EN)       | Forbidden terms      | Notes                                        |
| ------------------ | ---------------- | -------------------- | -------------------------------------------- |
| Artifact           | generated output | build output, assets | Stored under `var/artifacts/`, not committed |

______________________________________________________________________

## Forbidden Abbreviations

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Variable Naming

| Full name       | Forbidden abbreviation | Notes           |
| --------------- | ---------------------- | --------------- |
| recursion_stack | rec_stack              | recursion stack |
| configuration   | config, cfg            | configuration   |
| exception       | exc, ex                | exception       |
| argument        | arg                    | argument        |
| parameter       | param                  | parameter       |
| function        | func, fn               | function        |
| index           | idx, i (except loops)  | index           |

**Special exceptions (enterprise terms)**:

- `dep` - dependency (3 chars, symmetric with `ctx`, enterprise standard)
- `ctx` - context (3 chars, enterprise standard)
- `R, E, T` - generic type variables (single-letter initials)

**Allowed exceptions**:

- Loop variables may use `i`, `j`, `k`
- Standard symbols in math formulas (e.g., `x`, `y`, `n`)
- Enterprise framework core terms (above)

**Example**:

```python
## Correct
from typing import TypeVar, Any

R = TypeVar("R")

recursion_stack = []


def load_config() -> Any:
    return {"env": "dev"}


class _Comp:
    dep = {"db": "Database"}


comp = _Comp()
configuration = load_config()

## Correct (enterprise exceptions)
dep = comp.dep  # dep is enterprise standard


def _run(ctx: R) -> Any:  # ctx is enterprise standard
    return ctx


## Incorrect
rec_stack = []
cfg = load_config()

## Allowed exception (loop)
for i in range(10):
    _ = i
```

______________________________________________________________________

## Terminology Quick Map - EN Gloss

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Core Concepts

| Term                 | Gloss (EN)                      | Category                                 |
| -------------------- | ------------------------------- | ---------------------------------------- |
| Dependency Injection | dependency injection            | Design pattern                           |
| Effect               | effect                          | Monad type                               |
| Result               | result                          | Monad type                               |
| **Success**          | success branch                  | Result constructor (enterprise standard) |
| **Failure**          | failure branch                  | Result constructor (enterprise standard) |
| Computation          | computation                     | Abstract type                            |
| Injector             | injector                        | Core class                               |
| Registry             | registry                        | Core class                               |
| Scope                | scope                           | Lifecycle                                |
| Lazy                 | lazy proxy                      | Utility type                             |
| **R**                | dependency type (generic)       | Type variable (Requirement)              |
| **E**                | error type (generic)            | Type variable (Error)                    |
| **T**                | value type (generic)            | Type variable (Type)                     |
| **dep**              | dependency (metadata attribute) | Term (infrastructure team)               |
| **ctx**              | context (runtime value)         | Term (application developers)            |

### Operation Terms

| Term         | Gloss (EN)    | Category                                |
| ------------ | ------------- | --------------------------------------- |
| flat_map     | flat map      | Monad operation                         |
| map          | map           | Functor operation                       |
| pure         | pure          | Constructor operation                   |
| run          | run           | Execution operation                     |
| register     | register      | Registry operation                      |
| resolve      | resolve       | Registry operation                      |
| override     | override      | Testing operation                       |
| is_success   | check success | Result operation (enterprise standard)  |
| is_failure   | check failure | Result operation (enterprise standard)  |
| error_chain  | error chain   | Result operation (enterprise extension) |
| with_tracing | add tracing   | Result operation (enterprise feature)   |
| with_audit   | add audit     | Result operation (enterprise extension) |

______________________________________________________________________

## FAQ

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

> **Section goal**: answer 10 key questions (dep/R/ctx/Success naming decisions)

______________________________________________________________________

## Why use `dep` instead of `dependencies`?

**A**: 3 characters symmetric with `ctx`; high-frequency usage benefits from brevity. **See**
[Computation](#computation), [Variable Naming](#variable-naming)

### What is the difference between `R` and `ctx`?

**A**: **Type-level vs value-level**: R is the generic parameter (`Effect[R, E, T]`), ctx is the
runtime value (`_run(ctx: R)`). Analogy: R = "car" type, ctx = "my red Tesla" instance. **See**
[dep vs ctx - dual abstraction](#dep-vs-ctx---dual-abstraction),
[Generic Types - single-letter scheme](#generic-types---single-letter-scheme)

### Why Success/Failure instead of Ok/Err?

**A**: **Enterprise self-documentation**: code reviews are instantly clear; onboarding is easier;
long-term readability. Ok/Err assumes Rust knowledge and can be ambiguous. **See**
[Result Monad](#result-monad)

### Will `dep` and `ctx` be confused?

**A**: No. **Different layers**: dep = DI metadata layer (infrastructure team), ctx = Effect layer
(application developers). **See** [dep vs ctx - dual abstraction](#dep-vs-ctx---dual-abstraction)

### What does `Effect[R, E, T]` mean?

**A**: **Initials**: R = Requirement (dependencies), E = Error, T = Type (value). Mnemonic: R-E-T.
**See** [Generic Types - single-letter scheme](#generic-types---single-letter-scheme)

### When to use `Computation` vs `Effect`?

**A**: **Pure vs policy**: Effect = pure business logic composition; Computation = policy wrapper
over Effect with DI metadata, compilation hooks, and adapter policies (requires dep metadata).
Relationship: `Computation = Effect + metadata/policy`. **See** [Computation](#computation),
[ADR-002](../../adr/accepted/adr-002-effect-five-layer.md)

### Why forbid `IoC`?

**A**: **Precision**: IoC is too abstract (design principle); DI is concrete (implementation).
Martin Fowler: "DI is a form of IoC." Analogy: say "singleton pattern" rather than "design pattern."
**See** [Dependency Injection](#dependency-injection)

### Why single-letter `R,E,T` instead of `Ctx, Err, Type`?

**A**: **Initials tradition**: (1) matching initials (2) FP standard (Haskell/Scala/Rust) (3)
concise (4) type/value separation (R vs ctx) (5) consistency. v2.2 deprecated the multi-letter Ctx
scheme. **See** [Generic Types - single-letter scheme](#generic-types---single-letter-scheme),
[ADR-002](../../adr/accepted/adr-002-effect-five-layer.md)

### How to find terms quickly?

**A**: Use `Ctrl+F`, check [Terminology Quick Map - EN Gloss](#terminology-quick-map---en-gloss),
or use the [Quick Index](#quick-index) at the top.

### "See" vs "Reference"?

**A**: No essential difference. Use "See" for cross-links; "Reference" for ADRs. The goal is fast
navigation.

______________________________________________________________________

## Version History

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

| Version | Date       | Key changes                                                                    |
| ------- | ---------- | ------------------------------------------------------------------------------ |
| 2.9     | 2026-02-11 | Add dataset identifier and artifact terminology                                |
| 2.8     | 2026-01-31 | Rename dependency cycle error to DependencyCycleError; forbid deprecated alias |
| 2.7     | 2026-01-27 | Add data platform parity/validation terms                                      |
| 2.6     | 2026-01-23 | Phase 2 DRY: Section 2/Section 8/Section 14 compressed (-30%)                  |
| 2.0     | 2026-01-23 | Enterprise upgrade: Success/Failure replace Ok/Err                             |

______________________________________________________________________

## Terminology Review Process

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](glossary.md)

______________________________________________________________________

## Adding a term

1. Submit a term proposal (English term, gloss, rationale)
1. Team review (consistency, necessity)
1. Update glossary.md
1. Global search/replace old terms

### Deprecating a term

1. Add to the "Forbidden terms" column
1. Replace across all docs
1. Update version history

- **Document owner**: DI+Effect framework team
- **Review cadence**: Required before every release

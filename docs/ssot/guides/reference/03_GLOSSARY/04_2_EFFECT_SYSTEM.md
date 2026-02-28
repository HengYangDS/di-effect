# 2. Effect System

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

### 2.1 Effect Monad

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

# Correct
effect.flat_map(lambda x: Effect.pure(x * 2))
effect.map(lambda x: x + 1)
Effect.pure(42)
ctx = {}
effect.run(ctx)

# Incorrect (avoid non-standard aliases)
effect.chain(lambda x: Effect.pure(x * 2))  # Alias term
effect.flatMap(lambda x: x * 2)  # Scala term
effect >>= lambda x: x * 2  # Haskell operator
```

**Naming rationale**:

- `flat_map`: Python community standard (RxPY, returns)
- `map`: consistent with built-in `map()`
- `pure`: functional programming convention
- `run`: conveys "execute effects"

### 2.2 Result Monad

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

### 2.3 Computation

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


# Correct
def handler(db: Inject[Database]) -> Result[Exception, Database]:
    return Result.success(db)


comp = Computation.from_function(handler)
dep = comp.dep  # concise name

# Incorrect (avoid aliases)
comp = Computation.of(handler)  # do not add aliases
```

**Naming rationale**:

- `dep`: concise (3 chars), common abbreviation, unambiguous
- Balances readability and brevity (same philosophy as `ctx`)

**Reference**:

- ADR-002: Five-Layer Effect Architecture
- Section 2.4: dep vs ctx

### 2.4 dep vs ctx - dual abstraction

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
# dep: DI metadata layer (infrastructure)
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


# dep: DI metadata layer (infrastructure)
comp = injector.get_computation(UserService)
dep = comp.dep  # MapBackend snapshot {'db': Database} - type-level


# ctx: Effect layer (application)
def get_user(id: int) -> Effect[AppContext, Error, User]:
    def _run(ctx: AppContext) -> Result[Error, User]:  # ctx = runtime value
        return ctx.db.find_user(id)

    return Effect(_run)


ctx = AppContext(db=PostgreSQL())
result = get_user(42).run(ctx)
```

**Type note**: In `Effect[R, E, T]`, R is a generic type (e.g., AppContext) and ctx is its runtime
value. **See** Section 8.1, FAQ Q2

**Reference**: ADR-002, ADR-004

---

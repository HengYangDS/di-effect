# Framework Overview

- **Last Updated**: 2026-03-23
- **Status**: Active

Project status, quick start concepts, examples, FAQ, and glossary for the DI + Effect framework.

## Documentation Audit

- **Back**: [DI + Effect Framework - Project Status Report](#di--effect-framework---project-status-report)

---

## Scope

This report summarizes freshness compliance for governed documentation. Rules are defined in
`.config/tooling/docs/governance.toml` and enforced by
`python -m scripts.checks.check_doc_freshness`.

<!-- DOC-AUTO: doc_freshness_audit -->

- Governed docs: 356
- Stale (age): 0
- Missing metadata: 1

| Path                                                    | Class | Last Updated | Age (days) | Issue            |
| ------------------------------------------------------- | ----- | ------------ | ---------- | ---------------- |
| docs/studies/legacy-control-plane-operating-model-v1.md | core  | missing      |            | missing metadata |

<!-- /DOC-AUTO -->

---

## How to use

- Run `python -m scripts.maintenance.update_doc_auto_blocks` to refresh this report.
- Run `python -m scripts.checks.check_doc_freshness --all` for full enforcement.

---

## DI + Effect Framework - Project Status Report

### Project Status

This report is based on retained repo evidence (tests, coverage, ADR index, package count). Treat
test and coverage lines as current only when the retained report commit matches current `HEAD`. For
freshness signals and review obligations across docs, see
[Documentation Audit](#documentation-audit).

<!-- DOC-AUTO: status_metrics -->

- Tests (latest junit): 395 total, 1 failed, 0 errors, 0 skipped
- Test collection: collection summary unavailable
- Coverage (line-rate): 86.43% vs fail-under 95.00% (below threshold)
- ADRs: 37 total (37 Accepted, 0 Draft, 0 Superseded)
- Packages: 31 under packages/
- Python support: 3.6 - 3.13 (default 3.12)
- Test evidence: failed, end 2026-03-10T11:53:46Z, report commit d4c5e3ef, current head 38846ed7, report dirty true, stale vs current HEAD

<!-- /DOC-AUTO -->

### Executive Summary

- Monorepo packages live under `packages/` (see inventory below); shared tooling lives in
  `scripts/`.
- Core runtime lives in `packages/di-effect-core`; extension packages live alongside core.
- SSOT governance is enforced via policy gates and pre-commit hooks (see runbook registry).
- Roadmap and release status live under [planning](../planning/README.md) and
  [release](../operations/release/README.md).

### Package Inventory (auto-generated)

<!-- DOC-AUTO: package_inventory -->

| Package                   | Path                             |
| ------------------------- | -------------------------------- |
| `di-effect-ai`            | packages/di-effect-ai            |
| `di-effect-api`           | packages/di-effect-api           |
| `di-effect-async`         | packages/di-effect-async         |
| `di-effect-cli`           | packages/di-effect-cli           |
| `di-effect-cloud`         | packages/di-effect-cloud         |
| `di-effect-collections`   | packages/di-effect-collections   |
| `di-effect-compat`        | packages/di-effect-compat        |
| `di-effect-core`          | packages/di-effect-core          |
| `di-effect-data`          | packages/di-effect-data          |
| `di-effect-dataeng`       | packages/di-effect-dataeng       |
| `di-effect-dataframe`     | packages/di-effect-dataframe     |
| `di-effect-db`            | packages/di-effect-db            |
| `di-effect-distributed`   | packages/di-effect-distributed   |
| `di-effect-events`        | packages/di-effect-events        |
| `di-effect-fp`            | packages/di-effect-fp            |
| `di-effect-governance`    | packages/di-effect-governance    |
| `di-effect-observability` | packages/di-effect-observability |
| `di-effect-orchestration` | packages/di-effect-orchestration |
| `di-effect-perf`          | packages/di-effect-perf          |
| `di-effect-reactive`      | packages/di-effect-reactive      |
| `di-effect-saga`          | packages/di-effect-saga          |
| `di-effect-security`      | packages/di-effect-security      |
| `di-effect-serialization` | packages/di-effect-serialization |
| `di-effect-stdlib`        | packages/di-effect-stdlib        |
| `di-effect-stream`        | packages/di-effect-stream        |
| `di-effect-system`        | packages/di-effect-system        |
| `di-effect-test`          | packages/di-effect-test          |
| `di-effect-text`          | packages/di-effect-text          |
| `di-effect-tooling`       | packages/di-effect-tooling       |
| `di-effect-validators`    | packages/di-effect-validators    |
| `di-effect-web`           | packages/di-effect-web           |

<!-- /DOC-AUTO -->

### Document List

#### Core design documents

Large documents are split into section folders that share the parent file name (without `.md`). Use
the parent file as the entry point.

| Document                                                                                                                                                                                                                                                                                 | Scope                                          |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| [Quick Start Guide](#quick-start)                                                                                                                                                                                                                                                        | 26                                             |
| [Examples and FAQ](#examples-and-faq)                                                                                                                                                                                                                                                    | 158                                            |
| [Architecture Layers and DSL](architecture-layers.md) + [Module Dependencies and Extensions](architecture-layers/module-dependencies-and-extensions.md)                                                                                                                                  | Architecture, concurrency model, data flow     |
| [Core Type System Specification](type-system.md) + [Supporting Types](type-system/computation-injector-and-supporting-types.md)                                                                                                                                                          | Type system, five-layer architecture, generics |
| [Core Type Implementation](implementation-reference/core-type-implementation.md) + [Dependency Injection System Implementation](implementation-reference/dependency-injection-system-implementation.md) + [Utility Implementations](implementation-reference/utility-implementations.md) | Core implementation modules                    |
| [Hooks and Plugin System](implementation-reference/hooks-and-plugin-system.md) + [Testing and Acceptance Standards](implementation-reference/testing-and-acceptance-standards.md)                                                                                                        | Plugin system, testing standards               |
| [Compilation Optimization and Caching](lifecycle-and-diagnostics.md#compilation-optimization-and-caching) + [Lifecycle and Diagnostics](lifecycle-and-diagnostics.md#lifecycle-and-diagnostics)                                                                                          | Performance and diagnostics implementation     |
| [Implementation Guide](implementation-roadmap.md)                                                                                                                                                                                                                                        | 178                                            |
| [Architecture Decision Records (ADR)](../adr/README.md)                                                                                                                                                                                                                                  | 175                                            |
| [Planning Directory](../planning/README.md)                                                                                                                                                                                                                                              | 61                                             |

### ADR Summary

- Canonical list: [ADR Index (di-effect-core)](../adr/adr-index.md).
- Status counts are tracked in the status metrics block above.

### Technical Architecture

#### Module structure (core runtime)

Source: `packages/di-effect-core/src/di_effect_core` (auto-generated).

<!-- DOC-AUTO: core_module_tree -->

```text
di_effect_core/
  collections/
  compiler/
  computation/
  concurrency/
  config/
  diagnostics/
  events/
  exceptions/
  graph/
  hooks/
  injector/
  keys/
  markers/
  normalize/
  optional/
  policy/
  registry/
  result/
  runtime/
  scope/
  serde/
  typing/
  __init__.py
  constants.py
  py.typed
  types.py
```

<!-- /DOC-AUTO -->

#### High-level dependency sketch (non-exhaustive)

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  exceptions["exceptions"] --> result["result"]
  result --> runtime["runtime"]
  runtime --> injector["injector"]
  registry["registry"] --> injector
  scope["scope"] --> injector
  hooks["hooks"] --> injector
  dep_graph["graph"] --> injector
```

#### Key technology stack

| Area             | Technology        | Purpose                   | Notes               |
| ---------------- | ----------------- | ------------------------- | ------------------- |
| Core             | di-effect-compat  | Compatibility shims       | Internal dependency |
| Core             | typing-extensions | Typing support            | Required            |
| Core             | packaging         | Version/metadata handling | Required            |
| Data structures  | pyrsistent        | Persistent collections    | Required            |
| Plugin runtime   | pluggy            | Hook system               | Required            |
| Laziness         | lazy-object-proxy | Lazy wrappers             | Required            |
| Caching          | cachetools        | Plan cache and TTLs       | Required            |
| Graph (optional) | networkx          | Graph analysis            | `graph` extra       |
| Perf (optional)  | makefun           | Signature preservation    | `makefun` extra     |
| Serde (optional) | orjson            | Faster JSON               | `orjson` extra      |
| Wrapping (opt)   | wrapt             | Decorator helpers         | `wrapt` extra       |

### Quality Assurance

#### Test layout

<!-- DOC-AUTO: test_layout_tree -->

```text
tests/
  benchmarks/
  e2e/
  integration/
  property/
  snapshots/
  unit/
  __init__.py
  _allure.py
  _connectors_helpers.py
  _factories.py
  _snapshots.py
  allure_categories.json
  conftest.py
```

<!-- /DOC-AUTO -->

#### Gates and checks

- RUN-01: policy gates (SSOT + docs + tooling)
- RUN-90: mypy
- RUN-91: ruff lint
- RUN-92: ruff format
- RUN-94: coverage

See [Runbook Registry](../guides/reference/runbook-registry.md) for details.

### Risks and Challenges

#### Technical risks

| Risk                                   | Probability | Impact | Mitigation                            |
| -------------------------------------- | ----------- | ------ | ------------------------------------- |
| Concurrency bugs are hard to reproduce | Medium      | High   | Extensive automated concurrency tests |
| Performance targets not met            | Low         | Medium | Progressive optimization, profiling   |
| Graph algorithm bottlenecks            | Low         | Low    | O(V+E) validated as acceptable        |
| ADR decision changes                   | Low         | High   | Versioning, fast rollback             |

#### Delivery risks

| Risk                    | Probability | Impact | Mitigation                        |
| ----------------------- | ----------- | ------ | --------------------------------- |
| Schedule estimate drift | Medium      | Medium | Buffer in milestones              |
| Insufficient resources  | Low         | High   | Phased delivery, clear priorities |
| Testing gaps            | Medium      | High   | Tests first, policy gates         |

### Next Actions

- Active milestones and owners live in [Planning Directory](../planning/README.md).
- Release status and notes live in [Release Hub](../operations/release/README.md) and
  [Changelog](../operations/release/CHANGELOG.md).
- Doc freshness and review obligations live in [Documentation Audit](#documentation-audit).

### Appendix

Historical change logs and prior fix notes are maintained in release notes and ADR history.

---

## Minimal Onboarding Path (Week 1)

> **Section Goal**: Provide a lowest-friction path that covers roughly 20% of materials and reaches
> 80% day-to-day contribution readiness.

### Must Read (in order)

1. [DI+Effect Framework - SSOT Design Documentation](../README.md) - project map and package
   entry points
1. [DI + Effect Framework - Project Status Report](#di--effect-framework---project-status-report) - current implementation status
   and quality baseline
1. [Architecture Layers and DSL](architecture-layers.md) - five-layer mental model
1. [ADR-002](../adr/current/adr-002-effect-five-layer.md) - architecture decision anchor
1. [Testing Strategy](../guides/reference/testing-strategy.md)
   \- test and verification expectations

#### Day-1 Command Checklist

```bash
## Environment and dependency baseline
python -m pip install -U pip
python -m pip install -e ".[dev,test]"

## Fast safety checks (changed-only)
python -m scripts.run.run_policy --mode fast --changed-only

## Core smoke tests
python -m pytest tests/unit/di_effect_core -q
```

#### Exit Criteria (End of Week 1)

- Can explain `Result -> Effect -> Computation -> Dependency -> Injector` in own words.
- Can add one dependency-injected service and pass existing unit tests.
- Can run policy gates locally and interpret first failing check.

---

## Why This Framework

> **Section Goal**: Understand the core problems solved by the DI + Effect framework and the value
> it provides.

### Problems Solved

#### Problem 1: Dependency management is messy

```python
## Manual dependency wiring (traditional approach)

import sys
from typing import Any


class Config:
    db_url = "postgres://"
    redis_url = "redis://"


def load_config() -> Config:
    return Config()


class PostgresDB:
    def __init__(self, url: str) -> None:
        self.url = url


class RedisCache:
    def __init__(self, url: str) -> None:
        self.url = url


class OrderRepository:
    def __init__(self, db: PostgresDB) -> None:
        self.db = db


class OrderService:
    def __init__(self, repo: OrderRepository, cache: RedisCache) -> None:
        self.repo = repo
        self.cache = cache


class OrderHandler:
    def __init__(self, service: OrderService) -> None:
        self.service = service


def create_order_handler() -> Any:
    config = load_config()
    db = PostgresDB(config.db_url)
    cache = RedisCache(config.redis_url)
    repo = OrderRepository(db)
    service = OrderService(repo, cache)
    return OrderHandler(service)


## Problems:
## - Explosion of code with 10+ dependencies (20-level nesting)
## - Manual singleton management (globals or singleton pattern)
## - Testing is hard (cannot mock intermediate dependencies)
## - Lifecycle confusion (when to close connections?)
```

##### DI framework solution

```python
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result


class Config:
    db_url = "postgres://"
    redis_url = "redis://"


def load_config() -> Config:
    return Config()


class Database:
    def save(self, order: "Order") -> None:
        raise NotImplementedError("Implement in a concrete database")


class Cache:
    def invalidate(self, key: str) -> None:
        raise NotImplementedError("Implement in a concrete cache")


class PostgresDB(Database):
    def __init__(self, url: str) -> None:
        self.url = url
        self.saved = []

    def save(self, order: "Order") -> None:
        self.saved.append(order)


class RedisCache(Cache):
    def __init__(self, url: str) -> None:
        self.url = url
        self.invalidated = []

    def invalidate(self, key: str) -> None:
        self.invalidated.append(key)


class Order:
    def __init__(self, **data: object) -> None:
        self.id = data.get("id", 0)


config = load_config()

## Automatic dependency resolution
injector = Injector()

## Declare dependencies
injector.register(Database, lambda: PostgresDB(config.db_url))
injector.register(Cache, lambda: RedisCache(config.redis_url))


@di.injectable
def create_order(
    db: Inject[Database],
    cache: Inject[Cache],
    order_data: Param[dict],
) -> Result[Exception, Order]:
    # Dependencies are injected; focus on business logic
    order = Order(**order_data)
    db.save(order)
    cache.invalidate(f"order:{order.id}")
    return Result.success(order)


## Execute (db and cache are resolved automatically)
result = injector.run(create_order, order_data={"item": "laptop"})
if result.is_success():
    order = result.value
else:
    raise result.error
```

Note: `redis_url` may point to any Redis-protocol engine (for example, Dragonfly) when you stay
within core Redis commands.

#### Problem 2: Error handling is cumbersome

```python
## Traditional exception handling

from typing import Any


class NetworkError(Exception):
    pass


class DatabaseError(Exception):
    pass


class User:
    def __init__(self, user_id: Any) -> None:
        self.id = user_id


class DB:
    def get_user(self, user_id: Any) -> Any:
        if user_id is None:
            return None
        return User(user_id)


class API:
    def fetch_orders(self, user_id: Any) -> Any:
        return []


class Logger:
    def error(self, message: str) -> Any:
        sys.stderr.write(message + "\n")


db = DB()
api = API()
logger = Logger()


def process_user(user_id: Any) -> Any:
    try:
        user = db.get_user(user_id)
        if not user:
            return None, "User not found"

        try:
            orders = api.fetch_orders(user.id)
        except NetworkError as e:
            logger.error(f"API failed: {e}")
            return None, "API error"

        return (user, orders), None
    except DatabaseError as e:
        logger.error(f"DB failed: {e}")
        return None, "Database error"


## Problems:
## - Nested try/except is hard to maintain
## - Error codes and exceptions are mixed
## - Not type-safe (returns (data, error) tuple)
```

##### Effect framework solution

```python
from typing import Tuple

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result
from di_effect_core.runtime.di import di


class User:
    def __init__(self, user_id: int) -> None:
        self.id = user_id
        self.name = f"user-{user_id}"


class Orders(list):
    pass


class Database:
    def get_user(self, user_id: int) -> Result[Exception, User]:
        return Result.success(User(user_id))


class API:
    def fetch_orders(self, user_id: int) -> Result[Exception, Orders]:
        return Result.success(Orders())


## Functional error handling with Result composition
injector = Injector()


@di.injectable
def process_user(
    user_id: Param[int],
    db: Inject[Database],
    api: Inject[API],
) -> Result[Exception, Tuple[User, Orders]]:
    return (
        Result.success(user_id)
        .flat_map(db.get_user)  # Result[Exception, User]
        .flat_map(
            lambda user: api.fetch_orders(user.id).map(lambda orders: (user, orders))
        )  # Result[Exception, Tuple]
    )


## Use
result = injector.run(process_user, user_id=1)

if result.is_success():
    user, orders = result.value
    message = f"Got {len(orders)} orders for {user.name}"  # Dev/debug; use logger.info in production
else:
    message = f"Error: {result.error}"  # Type-safe; use logger.error in production
```

#### Core Advantages

| Capability                | Traditional              | DI + Effect Framework                                            |
| ------------------------- | ------------------------ | ---------------------------------------------------------------- |
| **Dependency management** | Manual creation, globals | Automatic resolution, lifecycle management                       |
| **Error handling**        | Nested try/except        | Result[E, T] monad                                               |
| **Testing**               | Hard (global state)      | Isolated (override injection)                                    |
| **Type safety**           | Partial                  | 100% (RUN-90)                                                    |
| **Concurrency**           | Manual locks             | Three-tier model                                                 |
| **Performance**           | N/A                      | Targets in `guides/perf/benchmarks.md` (progressive compilation) |
| **Maintainability**       | Low (tight coupling)     | High (loose coupling)                                            |

---

## Core Concepts

### Five-Layer Architecture - ADR-002

> **Section Goal**: Understand the five-layer separation of responsibilities and the user-facing
> path.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 L0["Layer 0 Result"]
 L1["Layer 1 Effect"]
 L2["Layer 2 Comp"]
 L3["Layer 3 Reg/Scope"]
 L4["Layer 4 Injector"]
 L0 --> L1 --> L2 --> L3 --> L4
 classDef layer0 fill:#f8fafc,stroke:#94a3b8,stroke-width:2px,color:#0f172a
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class L0 layer0
 class L1 layer1
 class L2 layer2
 class L3 layer2
 class L4 layer3
```

**Explanation**: The five layers cleanly separate responsibilities. Layer 0 defines the
error/success boundary, Layer 1 provides pure composition semantics, Layer 2 is a policy wrapper
over Effect carrying dependencies and extension metadata, Layer 3 handles dependency management, and
Layer 4 orchestrates runtime resolution and execution.

| Layer   | Component              | Responsibility                              | Notes                               |
| ------- | ---------------------- | ------------------------------------------- | ----------------------------------- |
| Layer 0 | `Result[E, T]`         | Explicit error boundary                     | Variance rules in ADR-009           |
| Layer 1 | `Effect[R, E, T]`      | Pure composition (ctx + Result)             | Compose only, no execution          |
| Layer 2 | `Computation[R, E, T]` | Dependency declaration + extension metadata | Policy wrapper over Effect          |
| Layer 3 | Registry/Scope         | Registry/Scope/Provider                     | Dependency management and lifecycle |
| Layer 4 | `Injector`             | Resolution + execution orchestration        | Concurrency support                 |

```python
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


class Database:
    def __init__(self) -> None:
        self.last_saved = None

    def save(self, order: "Order") -> None:
        self.last_saved = order


class Order:
    def __init__(self, order_id: int) -> None:
        self.id = order_id


## Layer 1: pure Effect
effect = Effect.pure(10).map(lambda x: x * 2)
result = effect.run({})  # Result[Exception, int]
effect_message = result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)

## Layers 2-4: DI injection
injector = Injector()


@di.injectable
def handler(db: Inject[Database]) -> Result[Exception, str]:
    order = Order(order_id=1)
    db.save(order)
    return Result.success(f"Saved order {order.id}")


result = injector.run(handler)  # Resolve db automatically and execute
handler_message = result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)
```

**Note**: `unwrap()` raises `UnwrapError` on Failure (carrying the interrupted Result). Use it only
at boundaries or in tests. Business flows should prefer `fold` or combinators
(`map`/`flat_map`/`or_else`).

#### Key ADR Decisions

**ADR-002**: Five-layer architecture

- **Decision**: Decouple pure composition from runtime execution, with clear layers.
- **Reason**: Stable semantics, testable, evolvable.
- **Impact**: Composition layers do not depend on injector or executor.

**ADR-004**: `Injector.run()` returns Result

- **Decision**: `Injector.run() -> Result[E, T]`; framework errors still raise exceptions.
- **Reason**: Business errors are composable; framework errors fail fast.
- **Impact**: No nested Result, no exception swallowing.

**ADR-010 + ADR-012**: Three-tier concurrency model

- **Tier 1**: Injector (single-threaded, default)
- **Tier 2**: ThreadSafeInjector (multi-threaded, lock-free reads, locked Scope writes)
- **Tier 3**: AsyncInjector (async, `asyncio.gather` concurrency)

**ADR-007**: Exception taxonomy

- **Decision**: Framework errors inherit from `di_effect_core.exceptions.Error`.
- **Benefit**: Structured context and consistent observability; business errors stay in Result.

---

## Quick Start

> **Section Goal**: Get up and running with DI + Effect in 5 minutes.

### Install

```bash
## The framework is implemented in di-effect-core
## Dependency versions in pyproject.toml are the SSOT
ENV-10

## Optional capabilities (examples)
## ENV-11
```

#### Hello World - DI

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result

## Create injector
injector = Injector()


## Register dependencies
class Database:
    def query(self, sql: str) -> str:
        return f"Result of {sql}"


injector.register(Database, lambda: Database(), Scope.SINGLETON)


## Declare dependency function
@di.injectable
def get_users(db: Inject[Database], limit: Param[int] = 10) -> Result[Exception, str]:
    return Result.success(db.query(f"SELECT * FROM users LIMIT {limit}"))


## Execute (db is injected automatically)
result = injector.run(get_users, limit=5)
query_result = (
    result.unwrap()
)  # Example output; in production use logger.info('query_result', result=result)
```

#### Hello World - Effect

```python
from di_effect_core.runtime.effect import Effect

## Create Effect
effect = (
    Effect.pure(10)
    .map(lambda x: x * 2)  # 20
    .map(lambda x: x + 5)  # 25
    .map(lambda x: f"Result: {x}")
)

## Execute (lazy evaluation)
result = effect.run({})
value_or_error = result.fold(lambda error: f"Error: {error}", lambda value: value)
```

#### DI + Effect Composition

```python
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result
from di_effect_core.runtime.di import di

injector = Injector()


## Example service
class UserService:
    def get(self, user_id: int) -> Result[ValueError, dict]:
        if user_id > 0:
            return Result.success({"id": user_id, "name": "Alice"})
        return Result.failure(ValueError("Invalid user_id"))


injector.register(UserService, lambda: UserService())


## Business logic (Result + DI)
@di.injectable
def process_user(
    user_service: Inject[UserService],
    user_id: Param[int],
) -> Result[ValueError, str]:
    result = user_service.get(user_id)

    if result.is_success():
        user = result.value
        return Result.success(f"Hello, {user['name']}")
    else:
        return Result.failure(result.error)


## Execute
result = injector.run(process_user, user_id=1)
success_value = result.value  # Example: success case

result = injector.run(process_user, user_id=-1)
failure_error = result.error  # Example: error case
```

---

## ADR Decision Summary

> **Section Goal**: Quick overview of key architecture decisions.

**About output in examples**: These examples capture output as return values to keep data-only
flows. In production, use structured logging (such as structlog) or return data objects. See
**ADR-011: Observability Strategy**.

### Core ADRs - first 11

| ADR     | Decision                       | Key Impact                                                      |
| ------- | ------------------------------ | --------------------------------------------------------------- |
| **001** | Pyrsistent immutability        | DependencyGraph uses pmap/pset                                  |
| **002** | Five-layer Effect architecture | Result/Effect/Computation/Registry/Scope/Injector split         |
| **003** | Effect standardization         | Keep it simple, no Effect expansion in 1.0                      |
| **004** | Injector.run returns Result    | Business errors are explicit; framework errors raise exceptions |
| **005** | Scope abstraction              | SINGLETON/TRANSIENT/REQUEST/SESSION lifecycles                  |
| **006** | Constructor injection          | @di.injectable/@di.register decorators                          |
| **007** | Exception taxonomy             | Framework errors inherit Error base                             |
| **008** | Backports integration          | Python 3.6-3.13 compatibility                                   |
| **009** | Type variable management       | Central TypeVar registry (R, E, T; A/B only theoretical)        |
| **010** | Async processing               | AsyncInjector with `asyncio.gather`                             |
| **011** | Observability strategy         | Return, Do Not Print (return data objects)                      |

### Auto-Accepted Items - 6 non-controversial

| Item    | Content                              | Effort  |
| ------- | ------------------------------------ | ------- |
| **B-1** | signature cache (compat.cache.cache) | 0.5 day |
| **B-2** | reflection safety limits             | 0.5 day |
| **B-3** | Lazy[T] breaks cycles                | 3 days  |
| **B-4** | generic constraint (E: bound)        | 0.5 day |
| **B-5** | Lifecycle protocol                   | 2 days  |
| **B-6** | detailed diagnostics                 | 3 days  |

### Other Key Decisions - ADR-007 to ADR-033

| ADR     | Decision                     | Notes                                                                    |
| ------- | ---------------------------- | ------------------------------------------------------------------------ |
| **007** | Exception taxonomy           | Framework errors inherit Error base                                      |
| **008** | Backports integration        | Python 3.6-3.13 compatibility                                            |
| **009** | Type variable management     | Central TypeVar registry (R, E, T; A/B only theoretical)                 |
| **010** | Async processing             | AsyncInjector with `asyncio.gather`                                      |
| **011** | Observability strategy       | Return, Do Not Print (return data objects)                               |
| **012** | Thread safety                | ThreadSafeInjector (lock-free reads, locked Scope writes)                |
| **013** | Progressive compilation      | Versioned plan, speedup targets in `guides/perf/benchmarks.md`           |
| **014** | Parallel resolution          | Not in 1.0 (use AsyncInjector)                                           |
| **015** | OpenTelemetry                | Pluggy hooks support (extension-only)                                    |
| **016** | Global cache                 | Optional GlobalCache overlay (process-local; HybridCache extension-only) |
| **017** | HKT simulation               | Not in 1.0 (ecosystem not mature)                                        |
| **018** | Graph export + visualization | Mermaid + JSON formats + stats output                                    |
| **020** | Enterprise architecture      | Multi-repo strategy plan                                                 |
| **021** | Config adapter               | Typed config via dynaconf/python-dotenv; no custom parser                |
| **022** | Operator laws                | Result/Effect operator laws + law checks                                 |
| **023** | Result definition            | Success/Failure algebra; explicit error channel                          |
| **024** | Result extensions            | Non-core combinators live in extensions                                  |
| **025** | Optional dependencies        | Lazy imports; adapter rules; no core bloat                               |
| **026** | Serialization                | Safe JSON encoding with size/recursion bounds                            |
| **027** | Hook taxonomy                | Hook names + payload contracts (core emits)                              |
| **028** | Error channel strategy       | Business errors in Result; framework errors as exceptions                |
| **029** | MapBackend strategy          | Compat-owned backends; core uses stable map API                          |
| **030** | DepKey policy                | TypeKey/NameKey + alias rules (deterministic identity)                   |
| **031** | Field capability absorption  | No facade; absorb capabilities into core contracts                       |
| **032** | Compat boundary              | `di-effect-compat` is public; no core re-exports                         |
| **033** | Cycle policy                 | Deterministic cycle handling + Lazy[T] rules                             |

### Extension Boundary ADRs - Accepted

| ADR     | Decision                       | Notes                                                              |
| ------- | ------------------------------ | ------------------------------------------------------------------ |
| **034** | Pipeline DSL specification     | Extension-only PipelineSpec/StepSpec + metadata schema             |
| **035** | Orchestration adapter contract | Deterministic export ordering + parity tests; adapter policy rules |

---

## API Reference

> **Section Goal**: Understand the core APIs and type signatures.

### Decorator Terminology

> **Important**: The framework provides three decorators for different purposes.

| Decorator        | Purpose                     | Target       | ADR     |
| ---------------- | --------------------------- | ------------ | ------- |
| `@di.injectable` | Declare dependency function | **Function** | ADR-006 |
| `@di.pure`       | Wrap pure computation       | **Function** | ADR-006 |
| `@di.register`   | Register dependency class   | **Class**    | ADR-006 |

```python
## @di.injectable - decorate a function to declare dependencies
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result

di = di.use(Injector())


class Database:
    def query(self, sql: str) -> list:
        return []


@di.injectable
def get_users(db: Inject[Database], limit: Param[int] = 10) -> Result[Exception, list]:
    """Explicit dependency markers on parameters declare dependencies."""
    return Result.success(db.query(f"SELECT * FROM users LIMIT {limit}"))


## @di.register - decorate a class to register with injector
@di.register(scope=Scope.SINGLETON)
class UserRepository:
    """Explicit dependency markers on __init__ parameters declare dependencies."""

    def __init__(self, db: Inject[Database]) -> None:
        self.db = db
```

#### Injector API

```python
from typing import Any, Callable, Optional, Union

from di_effect_core.computation.core import Computation
from di_effect_core.injector.config import DIConfig
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result


class Injector:
    """DI injector (single-threaded)."""

    def __init__(self, config: Optional[DIConfig] = None) -> None:
        """Create injector."""

    def register(
        self,
        dep_key: Optional[DepKey] = None,
        factory: Optional[Callable[..., Any]] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ):
        """Register a dependency or use as a class decorator."""

    def resolve(self, dep_key: DepKey) -> Any:
        """Resolve a single dependency."""

    def run(
        self,
        computation: Union[Computation, Callable[..., Any]],
        **overrides: Any,
    ) -> Result:
        """Execute a computation."""

        # Decorator APIs live in di_effect_core.runtime.di (ADR-006).
```

#### Effect API

```python
from typing import Callable, Generic, TypeVar

from di_effect_compat.attrs import frozen
from di_effect_core.types import R, E, T
from di_effect_core.result.base import Result

U = TypeVar("U")


@frozen
class Effect(Generic[R, E, T]):
    """Pure composition (ctx + Result). Variance rules in ADR-009."""

    _thunk: Callable[[R], Result[E, T]]

    @classmethod
    def pure(cls, value: T) -> "Effect[R, E, T]":
        """Lift a value into Effect."""
        return cls(lambda _: Result.success(value))

    def map(self, f: Callable[[T], U]) -> "Effect[R, E, U]":
        """Functor map (U is a local type variable)."""
        return Effect(lambda ctx: self._thunk(ctx).map(f))

    def flat_map(self, f: Callable[[T], "Effect[R, E, U]"]) -> "Effect[R, E, U]":
        """Monad flat_map (preserve Effect structure)."""

        def _next(ctx: R) -> Result[E, U]:
            return self._thunk(ctx).flat_map(lambda value: f(value)._thunk(ctx))

        return Effect(_next)

    def run(self, ctx: R) -> Result[E, T]:
        """Execute the computation."""
        return self._thunk(ctx)
```

#### Result API

```python
from typing import Callable, Generic, TypeVar

from di_effect_compat.attrs import frozen
from di_effect_core.types import E, T

F = TypeVar("F", bound=Exception)
U = TypeVar("U")


class Result(Generic[E, T]):
    def map(self, f: Callable[[T], U]) -> "Result[E, U]":
        if isinstance(self, Success):
            return Success(f(self.value))
        return self

    def flat_map(self, f: Callable[[T], "Result[E, U]"]) -> "Result[E, U]":
        if isinstance(self, Success):
            return f(self.value)
        return self

    def map_error(self, f: Callable[[E], F]) -> "Result[F, T]":
        if isinstance(self, Failure):
            return Failure(f(self.error))
        return self

    def or_else(self, f: Callable[[E], "Result[F, T]"]) -> "Result[F, T]":
        if isinstance(self, Failure):
            return f(self.error)
        return self

    def fold(self, on_failure: Callable[[E], U], on_success: Callable[[T], U]) -> U:
        if isinstance(self, Success):
            return on_success(self.value)
        return on_failure(self.error)

    def unwrap(self) -> T:
        if isinstance(self, Success):
            return self.value
        raise self.error


@frozen(slots=True)
class Success(Result[E, T]):
    """Success result."""

    value: T


@frozen(slots=True)
class Failure(Result[E, T]):
    """Failure result."""

    error: E
```

#### Scope Enum

```python
from enum import Enum


class Scope(Enum):
    SINGLETON = "singleton"  # One instance per process
    TRANSIENT = "transient"  # New instance each time
    REQUEST = "request"  # One instance per request/task
    SESSION = "session"  # One instance per session/tenant
```

---

## Quick Start Guide

- **Document Series**: 00 Overview (Part 1/2)
- **Next**: [Examples and FAQ](#examples-and-faq)
- **Reading Time**: 20 minutes

### Section Index

This document is split into focused sections:

- Quick Navigation
- Table of Contents
- Minimal Onboarding Path (Week 1)
- Why This Framework
- Core Concepts
- Quick Start
- ADR Decision Summary
- API Reference
- Next Steps

For cross-links and navigation, use the section index above.

---

## Examples and FAQ

- **Document Series**: 00 Overview (Part 2/2)
- **Previous**: [Quick Start Guide](#quick-start)
- **Next**: [Architecture Layers and DSL](architecture-layers.md) - Layers and DSL design
- **Reading Time**: 25 minutes

### This Document Covers

- Section 6. End-to-end examples
- Section 7. Performance checks
- Section 8. FAQ
- Section 9. Next steps

### Target Audience

Developers who have finished the quick start and want real-world examples and common questions.

### Prerequisites

- Read [Quick Start Guide](#quick-start)
- Understand basic DI and Effect concepts

**Note on output in examples**: These samples return or collect data objects rather than printing.
In production:

- Use structured logging: `logger.info('event_name', **data.to_dict())`
- Or return framework data objects like `GraphStatistics`, `BenchmarkResult`
- See [ADR-011: Observability Strategy](../adr/current/adr-011-observability-strategy.md)

### End-to-End Examples

Moved to [Examples and FAQ Appendix](#examples-and-faq-appendix).

### Performance Characteristics

> **Section Goal**: Understand performance behavior and optimization guidance.

#### Benchmark Results

| Scenario                            | Performance        | Comparison                              |
| ----------------------------------- | ------------------ | --------------------------------------- |
| DI resolution (not compiled)        | Baseline           | Baseline                                |
| DI resolution (compiled, ADR-013)   | Faster             | Targets in `guides/perf/benchmarks.md`  |
| Compilation overhead (one-time)     | Workload-dependent | Measure via `guides/perf/benchmarks.md` |
| AsyncInjector concurrent resolution | Faster             | I/O overlap benefit                     |
| Effect.map chain (10 steps)         | In-memory          | Measure via `guides/perf/benchmarks.md` |
| ThreadSafeInjector overhead         | Bounded            | Measure via `guides/perf/benchmarks.md` |

#### Memory Usage

```text
Injector:
- Registry: O(N) entries (dependency count)
- DependencyGraph: O(N + E) nodes/edges (structural sharing via pyrsistent)
- Compilation cache: O(F) plans (function count)

Rule of thumb: memory is proportional to graph size and plan count; measure in your environment.
Targets and sample workloads live in `guides/perf/benchmarks.md`.
```

#### Optimization Suggestions

1. **Use compilation**: enable `auto_compile=True` by default
1. **Choose scope wisely**: Database -> SINGLETON; Request -> TRANSIENT; RequestContext -> REQUEST;
   TenantState -> SESSION.
1. **AsyncInjector**: use `asyncio.gather` for I/O-bound workloads
1. **Avoid overusing DI**: simple functions do not need DI

### FAQ

Moved to [Examples and FAQ Appendix](#examples-and-faq-appendix).

### Next Steps

> **Section Goal**: Plan the learning path and ways to contribute.

#### Deepen Understanding

1. **Architecture**: Read [Architecture Layers and DSL](architecture-layers.md) and
   [Module Dependencies and Extensions](architecture-layers/module-dependencies-and-extensions.md). Focus: five-layer
   architecture,
   three-tier concurrency model, DependencyGraph algorithms.
1. **Type system**: Read [Core Type System Specification](type-system.md) and
   [Supporting Types](type-system/computation-injector-and-supporting-types.md). Focus: Monad law validation, generic
   constraints, variance rules.
1. **Implementation**: Read
   [Core Type Implementation](implementation-reference/core-type-implementation.md) +
   [Dependency Injection System Implementation](implementation-reference/dependency-injection-system-implementation.md) + [Utility
   Implementations](implementation-reference/utility-implementations.md).
   Focus: core algorithms, optimization techniques, edge case handling.

#### Implementation Guide

See [Implementation Guide](implementation-roadmap.md):

**Phase 1 (1-2 weeks)**: Core DI + Effect

- Injector + Effect + Computation
- Basic dependency resolution
- Unit tests

**Phase 2 (2-3 weeks)**: Concurrency + compilation

- ThreadSafeInjector + AsyncInjector
- Progressive compilation
- Performance testing

**Phase 3 (1-2 weeks)**: Advanced features

- Lazy[T] + cycle detection
- Global cache
- Plugin system

#### Contribute

Development happens in the `di-effect` monorepo. Clone the repo and enter it, then:

```bash
## Install dev dependencies
ENV-04

## Optional: editable core package
ENV-12

## Run tests
RUN-10 --pytest-args tests/

## Type checking
RUN-90
```

### ADR Quick Index

Moved to [Examples and FAQ Appendix](#examples-and-faq-appendix).

### Glossary

Moved to [Examples and FAQ Appendix](#examples-and-faq-appendix).

---

## End-to-End Examples

> **Section Goal**: Understand usage in web apps, testing, and multi-threading through concrete
> examples.

### Example Scripts (runnable)

- `examples/core/basic_di.py`: minimal sync Injector flow.
- `examples/core/async_di.py`: AsyncInjector concurrency example.
- Full list: `examples/README.md`.

#### Web App - FastAPI + AsyncInjector

```python
from typing import Any
from fastapi import FastAPI
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result


class _PoolConn:
    async def __aenter__(self) -> Any:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> Any:
        return False

    async def fetch(self, sql: str) -> Any:
        return []


class _Pool:
    def acquire(self) -> _PoolConn:
        return _PoolConn()


def create_pool() -> _Pool:
    return _Pool()


class aioredis:
    class Redis:
        async def get(self, key: str) -> Any:
            return None

        async def set(self, key: str, value: Any, ttl: int = None) -> Any:
            return None


## Create async injector
async_injector = AsyncInjector()


## Database connection pool
class Database:
    def __init__(self) -> None:
        self.pool = create_pool()

    async def query(self, sql: str) -> Any:
        async with self.pool.acquire() as conn:
            return await conn.fetch(sql)


async_injector.register(Database, lambda: Database(), Scope.SINGLETON)


## Cache
class Cache:
    def __init__(self) -> None:
        self.client = aioredis.Redis()

    async def get(self, key: str) -> Any:
        return await self.client.get(key)

    async def set(self, key: str, value: Any, ttl: int = None) -> Any:
        await self.client.set(key, value, ttl=ttl)


async_injector.register(Cache, lambda: Cache(), Scope.SINGLETON)


## Business logic
@di.injectable
async def get_user_orders(
    user_id: Param[int],
    db: Inject[Database],
    cache: Inject[Cache],
) -> Result[Exception, list]:
    # Check cache
    cached = await cache.get(f"orders:{user_id}")
    if cached:
        return Result.success(cached)

    # Query database
    try:
        orders = await db.query(f"SELECT * FROM orders WHERE user_id={user_id}")
        await cache.set(f"orders:{user_id}", orders, ttl=3600)
        return Result.success(orders)
    except Exception as e:
        return Result.failure(e)


## FastAPI route
app = FastAPI()


@app.get("/users/{user_id}/orders")
async def orders_endpoint(user_id: int) -> Any:
    # AsyncInjector resolves db and cache concurrently
    result = await async_injector.run(get_user_orders, user_id=user_id)

    if result.is_success():
        return {"orders": result.value}
    else:
        return {"error": result.error}, 500
```

Note: Redis cache backends can be Redis-protocol engines (for example, Dragonfly) when you stay
within core Redis commands.

#### Testing - Override Injection

```python
from typing import Any
import pytest
from unittest.mock import AsyncMock
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result


class Database:
    async def query(self, user_id: int) -> list:
        raise NotImplementedError("Provide a concrete async database")


class Cache:
    async def get(self, key: str) -> object:
        raise NotImplementedError("Provide a concrete cache backend")

    async def set(self, key: str, value: object) -> None:
        raise NotImplementedError("Provide a concrete cache backend")


async def get_user_orders(
    user_id: Param[int],
    db: Inject[Database],
    cache: Inject[Cache],
) -> Result[Exception, list]:
    cached = await cache.get(f"orders:{user_id}")
    if cached is not None:
        return Result.success(cached)
    rows = await db.query(user_id)
    await cache.set(f"orders:{user_id}", rows)
    return Result.success(rows)


@pytest.mark.asyncio
async def test_get_user_orders() -> Any:
    # Create test injector
    test_di = AsyncInjector()

    # Mock dependencies
    mock_db = AsyncMock(spec=Database)
    mock_db.query.return_value = [{"id": 1, "item": "laptop"}]

    mock_cache = AsyncMock(spec=Cache)
    mock_cache.get.return_value = None

    test_di.register(Database, lambda: mock_db)
    test_di.register(Cache, lambda: mock_cache)

    # Run test
    result = await test_di.run(get_user_orders, user_id=1)

    # Assertions
    assert result.is_success()
    assert result.value == [{"id": 1, "item": "laptop"}]

    # Verify calls
    mock_cache.get.assert_called_once_with("orders:1")
    mock_db.query.assert_called_once_with(1)
    mock_cache.set.assert_called_once_with("orders:1", [{"id": 1, "item": "laptop"}])
```

#### Circular Dependency Handling - Lazy[T]

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject

injector = Injector()


## Problem: A -> B, B -> A (cycle)
class ServiceA0:
    def __init__(self, b: "ServiceB0") -> None:
        self.b = b


class ServiceB0:
    def __init__(self, a: ServiceA0) -> None:
        self.a = a


## Direct registration raises DependencyCycleError
## injector.register(ServiceA0, lambda: ServiceA0(injector.resolve(ServiceB0)))
## injector.register(ServiceB0, lambda: ServiceB0(injector.resolve(ServiceA0)))


## Use Lazy[T] to break the cycle
class ServiceA:
    def __init__(self, b: Lazy[Inject["ServiceB"]]) -> None:  # Lazy loading
        self._b = b

    @property
    def b(self) -> "ServiceB":
        return self._b.get()  # Deferred resolution


class ServiceB:
    def __init__(self, a: Inject[ServiceA]) -> None:
        self.a = a


## Register
injector.register(
    ServiceA,
    lambda: ServiceA(Lazy(ServiceB, lambda: injector.resolve(ServiceB))),
)
injector.register(ServiceB, lambda: ServiceB(injector.resolve(ServiceA)))
## Lazy edges are not treated as cycles
```

#### Multi-Threading - ThreadSafeInjector

```python
import threading
from typing import List, Any

from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.injector.threading import ThreadSafeInjector


class PostgresDB:
    def query(self, sql: str) -> Any:
        return []


@di.injectable
def get_user_orders_sync(
    user_id: Param[int],
    db: Inject[PostgresDB],
) -> Result[Exception, List[object]]:
    try:
        return Result.success(db.query(f"SELECT * FROM orders WHERE user_id={user_id}"))
    except Exception as exc:
        return Result.failure(exc)


## Flask/Django scenario
injector = ThreadSafeInjector()  # Thread-safe version

## Register (same as Injector); choose an explicit scope for clarity
## Shared singletons must be thread-safe if accessed by multiple threads
injector.register(PostgresDB, lambda: PostgresDB(), scope=Scope.SINGLETON)

## Concurrent calls (sync handler, for example get_user_orders_sync)

results = []
results_lock = threading.Lock()


def worker() -> Any:
    result = injector.run(get_user_orders_sync, user_id=1)
    with results_lock:
        results.append(result)


threads = [threading.Thread(target=worker) for _ in range(10)]
for t in threads:
    t.start()
for t in threads:
    t.join()

## ThreadSafeInjector serializes registry mutations and scope writes; concurrent runs are safe.
```

#### App-Layer Minimization - Enterprise

For minimal application code with strong testability and deterministic behavior:

- Patterns SSOT: guides/usage/enterprise-positioning.md Section 9
- Canonical examples: guides/usage/code-examples.md Section 11

---

## FAQ

> **Section Goal**: Answer common questions about the framework.

### When should I use Effect vs returning Result directly?

**Use Effect**:

- Need compositional orchestration (map, flat_map)
- Need explicit dependency context
- Lazy execution and testable composition

**Return Result directly**:

- Simple logic with low composition needs
- Clear success/failure boundary
- No dependency context injection

#### How does DI handle cycles?

**Detection**: Detected at registration time, raises DependencyCycleError immediately.

**Solutions**:

```python
## Option 1: Lazy[T]
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject


class B:
    pass


class AWithLazy:
    def __init__(self, b: Lazy[Inject[B]]) -> None:
        self._b = b


## Option 2: Refactor to remove the cycle
class SharedService:
    pass


class ANoCycle:
    def __init__(self, shared: Inject[SharedService]) -> None:
        self.shared = shared
```

#### Which injector should I choose?

| Scenario                           | Choose             |
| ---------------------------------- | ------------------ |
| CLI tools, single-threaded scripts | Injector           |
| Flask/Django (WSGI)                | ThreadSafeInjector |
| FastAPI/aiohttp                    | AsyncInjector      |

#### How large is the overhead?

- **DI resolution**: baseline (not compiled), targets in `guides/perf/benchmarks.md` (compiled)
- **Compilation cost**: one-time and low (depends on dependency graph size)
- **Effect cost**: in-memory scale (linear to chain length); measure with performance-target micro
  measurements

**Conclusion**: Compare DI overhead against your real workload and confirm with
`guides/perf/benchmarks.md`.

#### How do I debug resolution issues?

```python
## Enable tracing via hooks (extension-only)
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin
from di_effect_core.injector.core import Injector

get_global_hooks().register(OpenTelemetryPlugin())
injector = Injector()

## Inspect dependency graph
mermaid = injector.dependency_graph.to_mermaid()
## graph TD
## UserService --> Database
## UserService --> Cache

## Detailed error info (automatic)
## DependencyNotFoundError:
## Cannot resolve Database
## Path: UserService -> Database
## Suggestion: Did you mean DatabasePool?
```

#### Which Python versions are supported?

- **Supported versions**: Python 3.6-3.13 (via compat modules)
- **compat modules** (`di_effect_compat` + metadata):
- `cache`, `cached_property` -> `di_effect_compat.cache`
- `singledispatchmethod` -> `di_effect_compat.dispatch`
- `asynccontextmanager`, `nullcontext` -> `di_effect_compat.contextlib`
- `importlib.metadata` -> `di_effect_compat.metadata`
- `importlib.resources` -> `di_effect_compat.resources`

**Continued**:

- `zoneinfo` -> `di_effect_compat.zoneinfo`
- `tomllib` -> `di_effect_compat.toml`
- **Notes**:
- `graphlib` uses stdlib import path (older versions depend on graphlib_backport)
- `asyncio.to_thread` uses a local shim (not in compat modules)
- Typing extensions always come from `typing_extensions` (ADR-009)
- **Type checking**: RUN-90 passes 100%

#### How do I migrate existing code?

**Incremental migration**:

```python
## Step 1: Create injector
from typing import Any
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


class Database:
    def ping(self) -> str:
        return "ok"


injector = Injector()

## Step 2: Register existing singletons
existing_db_singleton = Database()
injector.register(Database, lambda: existing_db_singleton)


## Step 3: Convert functions gradually
@di.injectable  # Add decorator
def my_function(db: Inject[Database]) -> Result[Exception, str]:  # Add explicit markers
    # Business logic unchanged
    return Result.success(db.ping())


## Step 4: Replace direct calls with Injector.run
## Old: value = my_function(db)
## New: result = injector.run(my_function); value = result.fold(on_failure, on_success)
```

**Tip**: `unwrap()` raises `UnwrapError` on failure (carries the Result). Use only at boundaries or
in tests; prefer `fold` or combinators (`map`/`flat_map`/`or_else`) in business paths.

#### How does it compare with other DI frameworks?

| Feature                 | di_effect_core          | injector | dependency_injector |
| ----------------------- | ----------------------- | -------- | ------------------- |
| Effect system           | Yes (built-in)          | No       | No                  |
| Async support           | Yes (native)            | No       | Partial             |
| Progressive compilation | Yes                     | No       | No                  |
| Cycle detection         | Yes (registration time) | Runtime  | Runtime             |
| Type safety             | Yes (100%)              | Partial  | Partial             |

---

## ADR Quick Index

**Core architecture**:

- [ADR-001](../adr/current/adr-001-immutability.md) - Core Data Structure Immutability
- [ADR-002](../adr/current/adr-002-effect-five-layer.md) - Five-Layer Effect Architecture
- [ADR-003](../adr/current/adr-003-effect-standardization.md) - Core Effect Type
  Standardization

**Concurrency model**:

- [ADR-010](../adr/current/adr-010-async-processing.md) - Async Injector Architecture
- [ADR-012](../adr/current/adr-012-thread-safety.md) - Thread Safety Strategy

**Performance optimization**:

- [ADR-013](../adr/current/adr-013-progressive-compilation.md) - Progressive Execution Plan
  Compilation
- [ADR-016](../adr/current/adr-016-global-cache.md) - Cross-Injector Global Cache Strategy

**Dependency integration**:

- [ADR-007](../adr/current/adr-007-exceptions-implementation.md) - Framework Exceptions
  Taxonomy
- [ADR-008](../adr/current/adr-008-backports-integration.md) - Backports Integration

---

## Glossary

| Term             | Definition                                                            |
| ---------------- | --------------------------------------------------------------------- |
| **DI**           | Dependency Injection (DI)                                             |
| **Effect**       | Pure composition abstraction (ctx + Result)                           |
| **Computation**  | Policy wrapper over Effect + dependency metadata + extension hooks    |
| **Monad**        | Type constructor that satisfies left/right identity and associativity |
| **flat_map**     | Monad flat_map (>>=)                                                  |
| **Result[E, T]** | Sum type (Success/Failure)                                            |
| **Injector**     | Dependency injector (resolver)                                        |
| **Scope**        | Dependency lifecycle strategy                                         |
| **Lazy[T]**      | Lazy proxy (breaks cycles)                                            |

- **Copyright**: (c) 2026 di-effect Project
- **License**: Apache 2.0
- **Maintenance**: Active Development

---

## Examples and FAQ Appendix

- **Document Series**: 00 Overview (Appendix)
- **Parent**: [Examples and FAQ](#examples-and-faq)

### Section Index

This document is split into focused sections:

- End-to-End Examples
- FAQ
- ADR Quick Index
- Glossary

For cross-links and navigation, use the section index above.

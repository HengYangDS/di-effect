# Developer Cheat Sheet

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Reference Guides Index](README.md)

**Quick reference** | Print this page for day-to-day development

---

## Section Index

This document is split into focused sections:

- [Core Concepts - 30-Second Version](02_DEVELOPER_CHEATSHEET/01_CORE_CONCEPTS_30_SECOND_VERSION.md)
- [Module Imports](02_DEVELOPER_CHEATSHEET/02_MODULE_IMPORTS.md)
- [Module Layout Quick Rules](02_DEVELOPER_CHEATSHEET/03_MODULE_LAYOUT_QUICK_RULES.md)
- [Common Patterns](02_DEVELOPER_CHEATSHEET/04_COMMON_PATTERNS.md)
- [CLI Troubleshooting](02_DEVELOPER_CHEATSHEET/05_CLI_TROUBLESHOOTING.md)
- [App-Layer Minimization - Quick
  Picks](02_DEVELOPER_CHEATSHEET/06_APP_LAYER_MINIMIZATION_QUICK_PICKS.md)
- [Testing Patterns](02_DEVELOPER_CHEATSHEET/07_TESTING_PATTERNS.md)
- [Integration Test Environment](02_DEVELOPER_CHEATSHEET/08_INTEGRATION_TEST_ENVIRONMENT.md)
- [Debugging Tips](02_DEVELOPER_CHEATSHEET/09_DEBUGGING_TIPS.md)
- [Performance Tuning](02_DEVELOPER_CHEATSHEET/10_PERFORMANCE_TUNING.md)
- [Concurrency Safety](02_DEVELOPER_CHEATSHEET/11_CONCURRENCY_SAFETY.md)
- [ADR Quick Index](02_DEVELOPER_CHEATSHEET/12_ADR_QUICK_INDEX.md)
- [Documentation Consistency Checks - when updating ADR/core
  docs](02_DEVELOPER_CHEATSHEET/13_DOCUMENTATION_CONSISTENCY_CHECKS_WHEN_UPDATING_ADR_CORE_DOCS.md)
- [Package Metadata Checks - when updating
  pyproject.toml](02_DEVELOPER_CHEATSHEET/14_PACKAGE_METADATA_CHECKS_WHEN_UPDATING_PYPROJECT_TOML.md)
- [Common Pitfalls](02_DEVELOPER_CHEATSHEET/15_COMMON_PITFALLS.md)
- [Coding Conventions](02_DEVELOPER_CHEATSHEET/16_CODING_CONVENTIONS.md)
- [Quick Links](02_DEVELOPER_CHEATSHEET/17_QUICK_LINKS.md)

For cross-links and navigation, use the section index above.

## Core Concepts - 30-Second Version

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

```python
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.core import Injector


class Databasee:
    pass


## Result[E, T] - type-safe error handling
result = Result.success(42).map(lambda x: x * 2)  # Success(84)
result = Result.failure(ValueError("error")).map(
    lambda x: x * 2
)  # Failure(ValueError('error'))
## Result core: map/flat_map/map_error/or_else/fold + sequence/traverse
## Result extensions: di_effect_core.result.combinators (map_or/map_or_else, apply, zip/zip_with, swap (only when Success holds Exception), ensure)
## Result inspections: di_effect_core.result.inspectors (inspect_success/inspect_failure)

## Effect[R, E, T] - pure composition with explicit ctx + Result
effect = Effect.pure(42).flat_map(lambda x: Effect.pure(x * 2))
result = effect.run({})  # Result[Exception, int]
effect_message = result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)

## Injector - dependency injection
injector = Injector()
injector.register(Databasee, lambda: Databasee())
db = injector.resolve(Databasee)
```

## Module Imports

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

```python
## Exceptions
from di_effect_core.exceptions.base import Error
from di_effect_core.exceptions.missing import DependencyNotFoundError

## Result
from di_effect_core.result.base import Result

## Effect
from di_effect_core.runtime.effect import Effect

## Computation
from di_effect_core.computation.core import Computation

## Injector
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_core.injector.threading import ThreadSafeInjector
from di_effect_core.injector.asyncio import AsyncInjector

## Dependency graph
from di_effect_core.graph.core import DependencyGraph

## Lazy
from di_effect_core.runtime.lazy import Lazy

## Keep symbols visible for quick reference tools.
_imports = (
    Error,
    DependencyNotFoundError,
    Result,
    Effect,
    Computation,
    Injector,
    Scope,
    ThreadSafeInjector,
    AsyncInjector,
    DependencyGraph,
    Lazy,
)
```

## Module Layout Quick Rules

- **Status**: Active

- **Last Updated**: 2026-03-02

- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

- Section headers are a closed, context-specific vocabulary. Canonical names and order live in
  `rules/lint/module_layout.schema.json`.

- Use exact Title Case names; header names are case-sensitive. Allowed alias: `Types & Constants`
  -> `Types and Constants`.

- New headers require schema + rules updates; do not invent new header names in code.

- Header order (canonical):

| Context                           | Header order                                                                                                                                                                |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Library (packages/)               | Imports -> Type Checking -> Dependency Guard -> Local Imports -> Exports -> Types and Constants -> Exceptions -> Protocols -> Public API -> Private Helpers -> Module State |
| Entrypoint (packages/ entrypoint) | Imports -> Type Checking -> Local Imports -> Exports -> Types and Constants -> Config -> CLI -> Public API -> Helpers -> Module State -> Main                               |
| Script (scripts/)                 | Imports -> Type Checking -> Local Imports -> Exports -> Types and Constants -> Config -> CLI -> Public API -> Helpers -> Definitions -> Tests -> Module State -> Main       |
| Tool (tools/)                     | same as Script                                                                                                                                                              |
| Example (examples/)               | same as Script                                                                                                                                                              |
| Test (tests/)                     | Imports -> Type Checking -> Test Data -> Fixtures -> Fakes -> Helpers -> Tests -> Module State                                                                              |

- Section header names are strict: library modules use `Private Helpers`;
  entrypoints/scripts/tools/examples/tests use `Helpers` (do not mix).

- Unknown headers are violations in library/entrypoint/script/tool/test/example modules.

- No composite or catch-all headers (no "Imports & Config", "Misc", or "Utilities").

- Exports live only in `Exports` (`__all__` stays there; never in `Public API`).

- Exceptions, Protocols, and Types always stay in their own sections, even if public.

- When dividers are present, `__all__` must be defined inside `Exports`, and `Exports` contains no
  other top-level statements.

- Public API is behavior only (functions/classes), not constants or type aliases.

- Entrypoints/scripts/tools/examples: `Main` section contains only `main()` and the
  `if __name__ == '__main__':`
  guard.

- `main()` returns `int` and is invoked with `raise SystemExit(main())`.

- Helpers, factories, and definitions live outside `Main` (prefer `_` prefix for non-CLI helpers).

- Public = no leading underscore. Scripts/tools should only expose CLI callbacks and `main()`;
  everything else is private.

- Module State is runtime/mutable state only; constants and config defaults are not Module State.

- Bootstrap sys.path only via `bootstrap_repo_paths(Path(__file__))`; avoid ad-hoc `sys.path` edits.

- Divider blocks are `# ============================================================================`,
  `# Section Name`, and `# ============================================================================`.

- No blank lines between divider lines.

- Divider spacing: two blank lines before a divider when adjacent to a top-level def/class, one
  blank line otherwise.

- No empty or repeated section headers.

- If reordering or spacing would be noisy, use
  `python -m scripts.maintenance.normalize_module_layout --apply`.

- Run RUN-95 after layout work; use `DI_EFFECT_MODULE_LAYOUT_FULL=1` for full scans.

## Script/Example Skeleton

```python
"""Short module summary."""

## ============================================================================
## Imports
## ============================================================================

from pathlib import Path

## ============================================================================
## Helpers
## ============================================================================


def _helper(path: Path) -> None:
    _ = path


## ============================================================================
## Main
## ============================================================================


def main() -> int:
    _helper(Path("."))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## Common Patterns

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

## Register Dependencies

```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Databasee:
    def __init__(self, conn: str) -> None:
        self.conn = conn


class Logger:
    pass


class RequestContext:
    pass


class TenantState:
    pass


## Create an Injector
injector = Injector()

## SINGLETON (default)
injector.register(Databasee, lambda: Databasee("conn"))

## TRANSIENT (new instance each time)
injector.register(Logger, lambda: Logger(), Scope.TRANSIENT)

## REQUEST (request scope)
injector.register(RequestContext, lambda: RequestContext(), Scope.REQUEST)

## SESSION (session scope)
injector.register(TenantState, lambda: TenantState(), Scope.SESSION)
```

### Resolve Dependencies

```python
from typing import Any
from di_effect_core.injector.core import Injector


class Databasee:
    pass


class Cache:
    pass


## Create an Injector
injector = Injector()

## Resolve directly
db = injector.resolve(Databasee)

## Resolve in batch
resolved_dependencies = injector.resolve_all({"db": Databasee, "cache": Cache})

## Resolve with overrides (use run)
test_config = object()


def handler(config: Any) -> Any:
    return config


result = injector.run(handler, config=test_config)
```

### Circular Dependencies

```python
from typing import Any
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject


## Incorrect: direct cycle
class A1:
    def __init__(self, b: Inject["B1"]) -> None:
        self.b = b


class B1:
    def __init__(self, a: Inject[A1]) -> None:
        self.a = a


## Correct: break the cycle with Lazy
class A:
    def __init__(self, b: Lazy[Inject["B"]]) -> None:
        self.b = b

    def use_b(self) -> Any:
        return self.b.get().method()  # deferred resolve


class B:
    def __init__(self, a: Inject[A]) -> None:
        self.a = a
```

## CLI Troubleshooting

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

- Config precedence: CLI options > env vars > config file > defaults.

- Non-interactive output: set `RICH_DISABLE=1` to force stdlib logging. See Environment Flags in
  [Runbook Registry](../05_RUNBOOK_REGISTRY.md).

- Reference: [CLI Config Precedence](../08_CLI_CONFIG_PRECEDENCE.md).

- Template:
  `di-effect doctor config --template --script scripts/run/run_policy.py --config-section policy`.

- Export:
  `di-effect doctor config --export --script scripts/run/run_policy.py --export-output var/config/policy.resolved.toml`.

- Plugin health: `di-effect doctor plugins --check` for a non-zero exit on failures.

- Plugin debug: `di-effect doctor plugins --verbose` or `--json` for structured output.

- Graph export: `di-effect doctor graph --strong-only` for strong edges only.

- Graph summary: `di-effect doctor graph --edges-summary` for strong/lazy counts.

- Plan cache: `di-effect doctor plan` (`--json`, `--check`, `--prune`, `--prune-strict`, `--filter`,
  `--export`, `--import`).

- Gate list: `python -m scripts.run.run_policy --list` for a dry-run view of policy gates (`--json`
  for machine-readable output).

- Bootstrap:

  ```bash
  di-effect init --script scripts/run/run_policy.py --config var/config/policy.toml --config-section policy
  ```

- Preview: add `--dry-run` to `di-effect init` before writing; add `--force` to overwrite.

## App-Layer Minimization - Quick Picks

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

**SSOT**: guides/usage/03_ENTERPRISE_POSITIONING.md Section 9

- **Module packs**: use `register_<domain>(registry)` functions for reusable registration bundles.
- **Typed config adapter**: inject a single `Config` object; avoid raw env dicts in app code.
- **DepKey alias map**: explicit TypeKey \<-> NameKey bridge to cut glue code.
- **Provider templates**: reuse lifecycle-aware providers (`__post_init__` / `__pre_destroy__`).
- **Result pipelines**: compose business flow with Result combinators, not try/except ladders.
- **Hooks diagnostics**: core emits data-only hooks; extensions format/export.
- **Registry overlays**: base + environment override packs with `override=True`.

**Continued**:

- **Optional adapters**: integrations live in extensions, lazy-loaded per ADR-025.
- **Test harness packs**: shared `build_test_injector()` helpers with overrides.
- **Package reuse**: prefer cachetools/tenacity/structlog/toolz over bespoke utilities.
- **Provider manifests**: declare ProviderSpec lists and loop-register (data-driven, diff-friendly).
- **Hook packs**: aggregate hookimpls into one plugin and register once.
- **Bootstrap blueprint**: explicit build_injector(spec) for one-line app startup.
- **SystemSpec**: merge spec data, then compile to Injector (diffable composition root).

**Continued**:

- **Spec validation**: deterministic checks before compile to avoid runtime surprises.
- **Spec packs**: reusable SystemSpec builders for pure data composition.
- **Spec order**: merge base -> env -> test explicitly; use override=True for conflicts.
- **Spec fingerprint cache**: compute deterministic hash and reuse compiled injectors.

## Testing Patterns

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

## Unit Test

```python
from typing import Any
from di_effect_core.injector.core import Injector


class Databasee:
    pass


def test_singleton() -> Any:
    injector = Injector()
    injector.register(Databasee, lambda: Databasee())

    db1 = injector.resolve(Databasee)
    db2 = injector.resolve(Databasee)

    assert db1 is db2  # Singleton
```

### Mock Injection

```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject


class Databasee:
    pass


class MockDatabasee(Databasee):
    pass


class UserService:
    def __init__(self, db: Inject[Databasee]) -> None:
        self.db = db


def test_with_mock() -> Any:
    injector = Injector()
    injector.register(Databasee, lambda: MockDatabasee())
    injector.register(UserService)

    service = injector.resolve(UserService)
    assert isinstance(service.db, MockDatabasee)
```

### Exception Test

```python
from typing import Any
import pytest
from di_effect_core.injector.core import Injector
from di_effect_core.exceptions.missing import DependencyNotFoundError


class NonExistent:
    pass


def test_not_found() -> Any:
    injector = Injector()

    with pytest.raises(DependencyNotFoundError) as exc:
        injector.resolve(NonExistent)

    assert "suggestions" in exc.value.context
```

## Integration Test Environment

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

Integration tests and smoke scripts always run. By default they use deterministic stubs; set
`DI_EFFECT_IT_REAL=1` and provide env vars to enable real connectors.

| Env var                         | Purpose                                                 | Example                                                                         |
| ------------------------------- | ------------------------------------------------------- | ------------------------------------------------------------------------------- |
| DI_EFFECT_IT_REAL               | Enable real integration connectors (default uses stubs) | 1                                                                               |
| DI_EFFECT_IT_POSTGRES_DSN       | PostgreSQL DSN                                          | postgres://admin:SET_ME@host:5432/db                                            |
| DI_EFFECT_IT_MYSQL_HOST         | MySQL host                                              | host                                                                            |
| DI_EFFECT_IT_MYSQL_USER         | MySQL user                                              | admin                                                                           |
| DI_EFFECT_IT_MYSQL_PASSWORD     | MySQL password                                          | SET_ME                                                                          |
| DI_EFFECT_IT_MYSQL_DATABASE     | MySQL database                                          | app_db                                                                          |
| DI_EFFECT_IT_MYSQL_PORT         | MySQL port                                              | 3306                                                                            |
| DI_EFFECT_IT_MSSQL_DSN          | MSSQL DSN                                               | Driver=ODBC Driver 17 for SQL Server;Server=host;Databasee=db;UID=sa;PWD=SET_ME |
| DI_EFFECT_IT_DUCKDB_PATH        | DuckDB file path                                        | ./var/data/duckdb/warehouse.duckdb                                              |
| DI_EFFECT_IT_REDIS_URL          | Redis URL                                               | redis://host:6379/0                                                             |
| DI_EFFECT_IT_KAFKA_BOOTSTRAP    | Kafka bootstrap                                         | host:9092                                                                       |
| DI_EFFECT_IT_RABBITMQ_URL       | RabbitMQ URL                                            | amqp://admin:SET_ME@host:5672                                                   |
| DI_EFFECT_IT_DOLPHINDB_URL      | DolphinDB URL                                           | host:8848                                                                       |
| DI_EFFECT_IT_DOLPHINDB_USER     | DolphinDB user                                          | admin                                                                           |
| DI_EFFECT_IT_DOLPHINDB_PASSWORD | DolphinDB password                                      | SET_ME                                                                          |

Notes:

- Integration tests do not skip; stubs are used unless `DI_EFFECT_IT_REAL=1` is set.
- E2E tests are deselected unless `DI_EFFECT_IT_REAL=1` and required service env vars are set.
- Optional dependencies must be installed for the corresponding connector.
- Redis URL can target Redis-protocol engines (for example, Dragonfly).
- See `.config/env/integration/.env.integration.example` for a template; RUN-41 in
  [Runbook Registry](../05_RUNBOOK_REGISTRY.md) reads
  `.config/env/integration/.env.integration.local` when present.
- Use RUN-40 in [Runbook Registry](../05_RUNBOOK_REGISTRY.md) with `up --profile heavy` to
  start MSSQL/DolphinDB (optional but recommended for full coverage).

## Debugging Tips

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

## Inspect Dependency Graph

```python
from di_effect_core.injector.core import Injector

## Create an Injector
injector = Injector()

## Statistics (Return, Don't Print)
stats = injector.dependency_graph.get_statistics()
stats_snapshot = stats.to_dict()

## Export Mermaid/JSON
mermaid = injector.dependency_graph.to_mermaid(include_lazy=False)
graph_json = injector.dependency_graph.to_json(include_lazy=True)
```

### Detect Cycles

```python
from di_effect_core.injector.core import Injector

## Create an Injector
injector = Injector()

cycles = injector.dependency_graph.detect_cycles()
if cycles:
    cycle_count = len(cycles)
    cycle_summaries = [" -> ".join(t.__name__ for t in cycle) for cycle in cycles]
```

### Error Diagnostics

```python
from di_effect_core.injector.core import Injector
from di_effect_core.exceptions.missing import DependencyNotFoundError


class Databasee:
    pass


class Database:
    pass


## Create an Injector
injector = Injector()

try:
    injector.resolve(Database)  # typo
except DependencyNotFoundError as e:
    error_message = e.message
    suggestions = e.suggestions
    # Output: Did you mean: ['Databasee']
```

## Performance Tuning

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

## Use Caches

```python
## ADR-008: backports
from typing import Any
import inspect
from di_effect_compat.cache import cache, cached_property


@cache  # target: see BENCHMARK_SPEC
def expensive_analysis(fn: Any) -> Any:
    return inspect.signature(fn)


def analyze(fn: Any) -> Any:
    return expensive_analysis(fn)


class Computation:
    @cached_property  # lazy
    def dep(self) -> Any:
        return analyze(self._fn)
```

### Progressive Compilation

```python
from typing import Any
from di_effect_core.injector.core import Injector

## ADR-013: progressive compilation targets (see BENCHMARK_SPEC)
injector = Injector(auto_compile=True)


def handler() -> Any:
    return 1


## Call 1-2: interpreted (cold)
injector.run(handler).fold(lambda error: None, lambda value: None)

## Call 3+: compiled (warm)
injector.run(handler).fold(lambda error: None, lambda value: None)
```

### Async Concurrency

```python
from typing import Any
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result


class Databasee:
    pass


class Cache:
    pass


## ADR-010: asyncio.gather for concurrent resolution
async_injector = AsyncInjector()
async_injector.register(Databasee, lambda: Databasee(), scope=Scope.SINGLETON)
async_injector.register(Cache, lambda: Cache(), scope=Scope.SINGLETON)


@di.injectable
async def handler(
    db: Inject[Databasee], cache: Inject[Cache]
) -> Result[Exception, str]:
    _ = cache
    return Result.success(f"ready:{db.__class__.__name__}")


async def run_request() -> Any:
    # db and cache resolved concurrently
    result = await async_injector.run(handler)
    result.fold(lambda error: None, lambda value: None)
```

## Concurrency Safety

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

## Single-threaded - default

```python
from di_effect_core.injector.core import Injector

injector = Injector()  # no locks, fastest
```

### Multi-threaded

```python
from typing import Any
from di_effect_core.injector.threading import ThreadSafeInjector
from di_effect_core.registry.scope import Scope
import threading


class Databasee:
    pass


## ADR-012: lock-free reads + scope write locks
injector = ThreadSafeInjector()

injector.register(Databasee, lambda: Databasee(), scope=Scope.SINGLETON)


def worker() -> Any:
    db = injector.resolve(Databasee)
    _ = db


threads = [threading.Thread(target=worker) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
```

### Async

```text
## ADR-010: AsyncInjector + ScopeManager + contextvars
async_injector = AsyncInjector()
result = await async_injector.run(handler)
```

## ADR Quick Index

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

| ADR | Decision                    | Code Surface                         |
| --- | --------------------------- | ------------------------------------ |
| 001 | Immutability                | `di_effect_compat.attrs.frozen`      |
| 002 | Five-layer architecture     | effect/computation/injector layering |
| 003 | Effect standardization      | Result + Effect + Computation        |
| 004 | Injector.run returns Result | `def run() -> Result[E, T]`          |
| 005 | Scope management            | Scope/ScopeManager                   |
| 010 | AsyncInjector               | `asyncio.gather`                     |
| 012 | ThreadSafeInjector          | lock-free reads + scope write locks  |
| 013 | Progressive compilation     | `registry._version`                  |
| 018 | Mermaid + JSON              | `to_mermaid()`, `to_json()`          |

## Documentation Consistency Checks - when updating ADR/core docs

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

- Result type order is always `Result[E, T]`

- Success/Failure are the only constructors (no Ok/Err aliases)

- Dependency naming follows `dep` / `ctx` / `resolved_dependencies`

- SSOT metadata block is required after H1 (SSOT-26 in `05_RUNBOOK_REGISTRY.md`)

## Package Metadata Checks - when updating pyproject.toml

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

- SSOT policy: `07_PACKAGE_METADATA_POLICY.md`

- Extras are MECE; `all` is the full union

- Run RUN-02..RUN-05, RUN-08, and RUN-65..RUN-67 (see `05_RUNBOOK_REGISTRY.md`)

## Common Pitfalls

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

## Incorrect flat_map Return Type

```python
from typing import Callable, Any
from di_effect_core.runtime.effect import Effect


## Incorrect: returns Result instead of Effect
def flat_map_incorrect(effect: Effect, f: Callable) -> Any:
    ctx = {}
    return effect._fn(ctx).map(
        lambda value: f(value)._fn(ctx)
    )  # loses Effect structure


## Correct: returns Effect[R, E, U]
def flat_map_correct(effect: Effect, f: Callable) -> Effect:
    def _chained(ctx: Any) -> Any:
        result = effect._fn(ctx)
        if result.is_success():
            return f(result.value)._fn(ctx)
        return result

    return Effect(_chained)
```

### Forgot to Cache Signatures

```python
from typing import Any
import inspect
from di_effect_compat.cache import cache


## Incorrect: reflect every time (slow)
def analyze_uncached(fn: Any) -> Any:
    return inspect.signature(fn)


## Correct: cached
@cache
def analyze(fn: Any) -> Any:
    return inspect.signature(fn)  # cached (see BENCHMARK_SPEC)
```

### REQUEST Dependency Leakage

```python
import asyncio
from typing import Any
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.registry.scope import Scope


class UserService:
    def __init__(self) -> None:
        self.calls = 0

    async def do_something(self) -> None:
        await asyncio.sleep(0)
        self.calls += 1


## Incorrect: use REQUEST outside scope
async def run_request_flow() -> Any:
    async_injector = AsyncInjector()
    async_injector.register(UserService, lambda: UserService(), scope=Scope.REQUEST)

    async with async_injector.scope(user_id=123):
        service = await async_injector.resolve(UserService)

    # Outside scope (incorrect)
    # await service.do_something() # user_id already invalid

    # Correct: complete work inside scope
    async with async_injector.scope(user_id=123):
        service = await async_injector.resolve(UserService)
        await service.do_something()
```

## Coding Conventions

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

## Naming

```python
from typing import Any
from di_effect_core.types import R, E, T

## Type variables
## R/E/T use centralized registry (import from di_effect_core.types)
TypeVars = (R, E, T)


## Private methods
def _cached_signature() -> Any:  # underscore prefix
    return None


## Magic methods
def __post_init__() -> Any:  # lifecycle
    return None


def __pre_destroy__() -> Any:
    return None
```

### Docstring Format

```python
from typing import Type, TypeVar

T = TypeVar("T")


def resolve(self, dep_type: Type[T]) -> T:
    """Resolve a dependency.

    Args:
        dep_type: Dependency type.

    Returns:
        T: Dependency instance.

    Raises:
        DependencyNotFoundError: Dependency not registered.

    Example:
        >>> db = injector.resolve(Database)
    """
```

Rules of thumb:

- `packages/`: public top-level APIs always have docstrings; private helpers default to one-line.
- `scripts/` + `tools/`: all top-level functions/classes are documented (private included).
- `examples/`: all top-level functions/classes are documented; module docstring uses the example
  template.
- Signature-level docstring lint (pydoclint) targets `packages/` only; scripts/tools/examples use
  module layout enforcement for presence and private multi-line reasons.

## Quick Links

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

- **Docs**: [Guides Index](../../README.md)

- **API reference**: [Quick Start Guide](../../../core/00/01_QUICK_START.md)

- **Implementation**:

  [Core Type Implementation](../../../core/03/01_CORE_TYPES_IMPLEMENTATION.md)

- **ADR decisions**: [Architecture Decision Records (ADR)](../../../adr/README.md)

**Tip**: Print this page and keep it near your monitor.

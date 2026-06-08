# Developer Cheat Sheet

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Reference Guides Index](README.md)

**Quick reference** | Print this page for day-to-day development

## Section Index

This document is split into focused sections:

- [Core Concepts - 30-Second Version](#core-concepts---30-second-version)
- [Module Imports](#module-imports)
- [Module Layout Quick Rules](#module-layout-quick-rules)
- [Common Patterns](#common-patterns)
- [CLI Troubleshooting](#cli-troubleshooting)
- [App-Layer Minimization - Quick Picks](#app-layer-minimization---quick-picks)
- [Testing Patterns](#testing-patterns)
- [Integration Test Environment](#integration-test-environment)
- [Debugging Tips](#debugging-tips)
- [Performance Tuning](#performance-tuning)
- [Concurrency Safety](#concurrency-safety)
- [ADR Quick Index](#adr-quick-index)
- [Documentation Consistency Checks - when updating ADR/core
  docs][guide-documentation-consistency-checks-when-updating-adrcore-docs]
- [Package Metadata Checks - when updating
  pyproject.toml][guide-package-metadata-checks-when-updating-pyprojecttoml]
- [Common Pitfalls](#common-pitfalls)
- [Coding Conventions](#coding-conventions)
- [Quick Links](#quick-links)

For cross-links and navigation, use the section index above.

---

## Core Concepts - 30-Second Version

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)

```python
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.variants.core import Injector


class Database:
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
injector.register(Database, lambda: Database())
db = injector.resolve(Database)
```

---

## Module Imports

- **Status**: Active
- **Last Updated**: 2026-04-20
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)
- Import symbols from their owning concrete module: `from package.module import Symbol`.
- Bind module namespaces with the full concrete module path:
  `import package.subpackage.module as local_name`.
- Do not write absolute module projections such as `from package import module as local_name`.
- Relative same-package module imports are the only module-binding exception:
  `from . import sibling` and `from .subpackage import child as child_module`.

```python
## Exceptions
from di_effect_core.exceptions.base import Error
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError

## Result
from di_effect_core.result.base import Result

## Effect
from di_effect_core.runtime.effect import Effect

## Computation
from di_effect_core.computation.core import Computation

## Injector
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_core.injector.variants.threading import ThreadSafeInjector
from di_effect_core.injector.variants.asyncio import AsyncInjector

## Dependency graph
from di_effect_core.graph.core import DependencyGraph

## Lazy
from di_effect_core.runtime.lazy import Lazy

## Module namespaces
import di_effect_core.injector.variants.threading as threading_injector_module
import di_effect_core.runtime.lazy as lazy_module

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
    threading_injector_module,
    lazy_module,
)
```

---

## Module Layout Quick Rules

- **Status**: Active
- **Last Updated**: 2026-04-21
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)
- Section headers are a closed, context-specific vocabulary. Canonical names and order live in
  [`rules/lint/module_layout.schema.json`][config-module-layout-schema].
- Use exact Title Case names; header names are case-sensitive. Allowed aliases:
  `Types`/`Types & Constants`/`Constants` -> `Types and Constants`, `Models`/`Nodes` ->
  `Public API`, `Early Helpers`/`Policy Loader` -> `Private Helpers`.
- New headers require schema + rules updates; do not invent new header names in code.
- Header order (canonical):

| Context                                                                                                                                         | Header order                                                                                                                                                                |
| ----------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Library ([packages/](../../../packages))                                                                                                        | Imports -> Type Checking -> Dependency Guard -> Local Imports -> Exports -> Types and Constants -> Exceptions -> Protocols -> Public API -> Private Helpers -> Module State |
| Entrypoint ([packages/](../../../packages) entrypoint)                                                                                          | Imports -> Type Checking -> Local Imports -> Exports -> Types and Constants -> Config -> CLI -> Public API -> Helpers -> Module State -> Main -> Entrypoint                 |
| Package CLI ([packages/di-effect-tooling/src/di_effect_tooling/repo/**/cli/**](../../../packages/di-effect-tooling/src/di_effect_tooling/repo)) | same as Entrypoint                                                                                                                                                          |
| Script (command-plane entries)                                                                                                                  | Imports -> Type Checking -> Local Imports -> Exports -> Types and Constants -> Config -> CLI -> Public API -> Helpers -> Definitions -> Tests -> Module State -> Main       |
| Tool ([tools/](../../../tools/README.md))                                                                                                       | same as Script                                                                                                                                                              |
| Example ([examples/](../../../examples/README.md))                                                                                              | same as Script                                                                                                                                                              |
| Pytest Plugin ([tests/conftest.py](../../../tests/conftest.py))                                                                                 | same as Test                                                                                                                                                                |
| Test ([tests/](../../../tests))                                                                                                                 | Imports -> Type Checking -> Test Data -> Fixtures -> Fakes -> Private Helpers -> Tests -> Module State                                                                      |
| Test Support (`tests/_*.py`, `tests/**/_*.py`)                                                                                                  | Imports -> Type Checking -> Test Data -> Fixtures -> Fakes -> Public API -> Private Helpers -> Module State                                                                 |

- Section header names are strict: use the helper section declared by the schema for the resolved
  context; active contexts use `Private Helpers` rather than `Helpers`.
- Test support modules are proof-shared support surfaces: public shared helpers/classes live in
  `Public API`; `Private Helpers` is private-only.
- Unknown headers are violations in
  library/entrypoint/package-cli/script/tool/pytest-plugin/test/example modules.
- No composite or catch-all headers (no "Imports & Config", "Misc", or "Utilities").
- Concrete modules outside approved compatibility boundaries do not use `__all__` or Exports
  sections.
- Public-looking top-level library symbols must be deliberate by name, semantic section placement,
  and public API registry ownership when they are externally supported. Otherwise rename them
  private.
- Exceptions, Protocols, and Types always stay in their own sections, even if public.
- Public API is behavior only (functions/classes), not constants or type aliases.
- Public callable/class aliases may stay in `Public API`; public data/object bindings, including
  direct name-to-name module/data aliases, still belong in `Types and Constants`.
- Changed-only and explicit-path module-layout checks enforce this split for divider-structured
  library modules; public data symbols in `Public API` or `Module State` are rejected.
- Entrypoints/package CLI/command modules/tools/examples: `Main` contains only `main()`;
  `Entrypoint` contains only the `if __name__ == '__main__':` guard.
- `main()` returns `int` and is invoked with `raise SystemExit(main())`.
- Helpers, factories, definitions, and the `__main__` block live outside `Main` (prefer `_` prefix
  for non-CLI helpers).
- Public = no leading underscore. Scripts/tools should only expose CLI callbacks and `main()`;
  everything else is private.
- Module State is runtime/mutable state only; constants and config defaults are not Module State.
- Repo scripts bootstrap sys.path only via `bootstrap_entrypoint(Path(__file__))`; root startup
  hooks use `repo_path_bootstrap.bootstrap_repo_paths(...)`; avoid ad-hoc `sys.path` edits.
- Divider blocks are
  `# ============================================================================`,
  `# Section Name`, and
  `# ============================================================================`.
- No blank lines between divider lines.
- Divider spacing: exactly one blank line around divider blocks; ordinary code-block spacing stays
  with the Python formatter and blank-line gate.
- No empty or repeated section headers.
- If reordering or spacing would be noisy, use [`module.py`][implementation-cli].
- Module-layout normalization does not own generic import sorting or ordinary code-block whitespace;
  rebuild/scaffold output preserves formatter-stable import group gaps and top-level definition
  spacing, and `di-effect repo check layout python-blank-lines` rejects excessive blank-line runs.
- Run `di-effect repo check layout module-layout` after layout work. For direct
  [RUN-95](runbook-registry.md) invocation, use `DI_EFFECT_MODULE_LAYOUT_FULL=1` to force full
  scans; [`RUN-01 --mode full`](runbook-registry.md) already preserves repo-wide module-layout
  semantics.

---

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

---

## Common Patterns

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)

---

## Register Dependencies

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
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
injector.register(Database, lambda: Database("conn"))

## TRANSIENT (new instance each time)
injector.register(Logger, lambda: Logger(), scope=Scope.TRANSIENT)

## REQUEST (request scope)
injector.register(RequestContext, lambda: RequestContext(), scope=Scope.REQUEST)

## SESSION (session scope)
injector.register(TenantState, lambda: TenantState(), scope=Scope.SESSION)
```

### Resolve Dependencies

```python
from typing import Any
from di_effect_core.injector.variants.core import Injector


class Database:
    pass


class Cache:
    pass


## Create an Injector
injector = Injector()

## Resolve directly
db = injector.resolve(Database)

## Resolve in batch
resolved_dependencies = injector.resolve_all({"db": Database, "cache": Cache})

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

---

## CLI Troubleshooting

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)
- Config precedence: CLI options > env vars > config file > defaults.
- Non-interactive output: set `RICH_DISABLE=1` to force stdlib logging. See Environment Flags in
  [Runbook Registry](runbook-registry.md).
- Config guide: [CLI Config Precedence](cli-config-precedence.md).
- Policy surface:
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py`][implementation-run].
- Template: `di-effect doctor config --template --surface policy.run --config-section policy`.
- Export resolved config with `di-effect doctor config --export --surface policy.run` and
  `--export-output var/config/policy.resolved.toml`.
- Plugin health: `di-effect doctor plugins --check` for a non-zero exit on failures.
- Plugin debug: `di-effect doctor plugins --verbose` or `--json` for structured output.
- Graph export: `di-effect doctor graph --strong-only` for strong edges only.
- Graph summary: `di-effect doctor graph --edges-summary` for strong/lazy counts.
- Plan cache: `di-effect doctor plan` (`--json`, `--check`, `--prune`, `--prune-strict`, `--filter`,
  `--export`, `--import`).
- Gate list: `di-effect policy run --list` for a dry-run view of policy gates (`--json` for
  machine-readable output).

Bootstrap command:

```bash
di-effect init --surface policy.run --config var/config/policy.toml --config-section policy
```

Preview: add `--dry-run` to `di-effect init` before writing; add `--force` to overwrite.

---

## App-Layer Minimization - Quick Picks

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)

**SSOT**: [Application-Layer Minimization Patterns - SSOT][guide-enterprise-positioning]

- **Module packs**: use `register_<domain>(registry)` functions for reusable registration bundles.
- **Typed config adapter**: inject a single `Config` object; avoid raw env dicts in app code.
- **DepKey alias map**: explicit TypeKey \<-> NameKey bridge to cut glue code.
- **Provider templates**: reuse lifecycle-aware providers (`__post_init__` / `__pre_destroy__`).
- **Result pipelines**: compose business flow with Result combinators, not try/except ladders.
- **Hooks diagnostics**: core emits data-only hooks; extensions format/export.
- **Registry overlays**: base + environment override packs with `override=True`.

**Continued**:

- **Optional adapters**: integrations live in extensions, lazy-loaded per
  [ADR-025](../../decisions/adr/accepted/adr-025-optional-dependencies.md).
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

---

## Testing Patterns

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)

---

## Unit Test

```python
from typing import Any
from di_effect_core.injector.variants.core import Injector


class Database:
    pass


def test_singleton() -> Any:
    injector = Injector()
    injector.register(Database, lambda: Database())

    db1 = injector.resolve(Database)
    db2 = injector.resolve(Database)

    assert db1 is db2  # Singleton
```

### Mock Injection

```python
from typing import Any
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject


class Database:
    pass


class MockDatabase(Database):
    pass


class UserService:
    def __init__(self, db: Inject[Database]) -> None:
        self.db = db


def test_with_mock() -> Any:
    injector = Injector()
    injector.register(Database, lambda: MockDatabase())
    injector.register(UserService)

    service = injector.resolve(UserService)
    assert isinstance(service.db, MockDatabase)
```

### Exception Test

```python
from typing import Any
import pytest
from di_effect_core.injector.variants.core import Injector
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError


class NonExistent:
    pass


def test_not_found() -> Any:
    injector = Injector()

    with pytest.raises(DependencyNotFoundError) as exc:
        injector.resolve(NonExistent)

    assert "suggestions" in exc.value.context
```

---

## Integration Test Environment

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)

Integration tests and smoke scripts always run. By default they use deterministic stubs; set
`DI_EFFECT_IT_REAL=1` and provide env vars to enable real connectors.

| Env var                         | Purpose                                                 | Example                                                                             |
| ------------------------------- | ------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| DI_EFFECT_IT_REAL               | Enable real integration connectors (default uses stubs) | 1                                                                                   |
| DI_EFFECT_IT_POSTGRES_DSN       | PostgreSQL DSN                                          | postgres://admin:SET_ME@localhost:5432/db                                           |
| DI_EFFECT_IT_MYSQL_HOST         | MySQL host                                              | localhost                                                                           |
| DI_EFFECT_IT_MYSQL_USER         | MySQL user                                              | admin                                                                               |
| DI_EFFECT_IT_MYSQL_PASSWORD     | MySQL password                                          | SET_ME                                                                              |
| DI_EFFECT_IT_MYSQL_DATABASE     | MySQL database                                          | app_db                                                                              |
| DI_EFFECT_IT_MYSQL_PORT         | MySQL port                                              | 3306                                                                                |
| DI_EFFECT_IT_MSSQL_DSN          | MSSQL DSN                                               | Driver=ODBC Driver 17 for SQL Server;Server=localhost;Database=db;UID=sa;PWD=SET_ME |
| DI_EFFECT_IT_DUCKDB_PATH        | DuckDB file path                                        | ./var/data/duckdb/warehouse.duckdb                                                  |
| DI_EFFECT_IT_REDIS_URL          | Redis URL                                               | redis://localhost:6379/0                                                            |
| DI_EFFECT_IT_KAFKA_BOOTSTRAP    | Kafka bootstrap                                         | localhost:9092                                                                      |
| DI_EFFECT_IT_RABBITMQ_URL       | RabbitMQ URL                                            | amqp://admin:SET_ME@localhost:5672                                                  |
| DI_EFFECT_IT_DOLPHINDB_URL      | DolphinDB URL                                           | localhost:8848                                                                      |
| DI_EFFECT_IT_DOLPHINDB_USER     | DolphinDB user                                          | admin                                                                               |
| DI_EFFECT_IT_DOLPHINDB_PASSWORD | DolphinDB password                                      | SET_ME                                                                              |

Notes:

- Integration tests do not skip; stubs are used unless `DI_EFFECT_IT_REAL=1` is set.
- E2E tests are deselected unless `DI_EFFECT_IT_REAL=1` and required service env vars are set.
- Optional dependencies must be installed for the corresponding connector.
- Redis URL can target Redis-protocol engines (for example, Dragonfly).
- See [`.config/env/integration/.env.integration.example`][config-env-integration-example] for a
  template; [RUN-41](runbook-registry.md) reads `.config/env/integration/.env.integration.local`
  when present.
- Use [RUN-40](runbook-registry.md) with `up --profile heavy` to start MSSQL/DolphinDB (optional but
  recommended for full coverage).

---

## Debugging Tips

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)

---

## Inspect Dependency Graph

```python
from di_effect_core.injector.variants.core import Injector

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
from di_effect_core.injector.variants.core import Injector

## Create an Injector
injector = Injector()

cycles = injector.dependency_graph.detect_cycles()
if cycles:
    cycle_count = len(cycles)
    cycle_summaries = [" -> ".join(t.__name__ for t in cycle) for cycle in cycles]
```

### Error Diagnostics

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError


class DatabaseService:
    pass


class Database:
    pass


## Create an Injector
injector = Injector()
injector.register(DatabaseService, lambda: DatabaseService())

try:
    injector.resolve(Database)  # missing registration with a close registered key
except DependencyNotFoundError as e:
    error_message = e.message
    suggestions = e.context.get("suggestions", [])
    # Output: Did you mean: ['DatabaseService']
```

---

## Performance Tuning

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)

---

## Use Caches

```python
## ADR-008: retired runtime-backport boundary
from typing import Any
import inspect
from functools import cache, cached_property


@cache  # target: see Benchmark Guide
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
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.core import Injector

## ADR-013: progressive compilation targets (see Benchmark Guide)
injector = Injector(config=DIConfig(auto_compile=True))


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
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result


class Database:
    pass


class Cache:
    pass


## ADR-010: asyncio.gather for concurrent resolution
async_injector = AsyncInjector()
async_injector.register(Database, lambda: Database(), scope=Scope.SINGLETON)
async_injector.register(Cache, lambda: Cache(), scope=Scope.SINGLETON)


@di.injectable
async def handler(db: Inject[Database], cache: Inject[Cache]) -> Result[Exception, str]:
    _ = cache
    return Result.success(f"ready:{db.__class__.__name__}")


async def run_request() -> Any:
    # db and cache resolved concurrently
    result = await async_injector.run(handler)
    result.fold(lambda error: None, lambda value: None)
```

---

## Concurrency Safety

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)

---

## Single-threaded - default

```python
from di_effect_core.injector.variants.core import Injector

injector = Injector()  # no locks, fastest
```

### Multi-threaded

```python
from typing import Any
from di_effect_core.injector.variants.threading import ThreadSafeInjector
from di_effect_core.registry.scope import Scope
import threading


class Database:
    pass


## ADR-012: lock-free reads + scope write locks
injector = ThreadSafeInjector()

injector.register(Database, lambda: Database(), scope=Scope.SINGLETON)


def worker() -> Any:
    db = injector.resolve(Database)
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

---

## ADR Quick Index

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)

| ADR | Decision                    | Code Surface                         |
| --- | --------------------------- | ------------------------------------ |
| 001 | Immutability                | `attrs.frozen`                       |
| 002 | Five-layer architecture     | effect/computation/injector layering |
| 003 | Effect standardization      | Result + Effect + Computation        |
| 004 | Injector.run returns Result | `def run() -> Result[E, T]`          |
| 005 | Scope management            | Scope/ScopeManager                   |
| 010 | AsyncInjector               | `asyncio.gather`                     |
| 012 | ThreadSafeInjector          | lock-free reads + scope write locks  |
| 013 | Progressive compilation     | `registry._version`                  |
| 018 | Mermaid + JSON              | `to_mermaid()`, `to_json()`          |

---

## Documentation Consistency Checks - when updating ADR/core docs

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)
- Result type order is always `Result[E, T]`
- Success/Failure are the only constructors (no Ok/Err aliases)
- Dependency naming follows `dep` / `ctx` / `resolved_dependencies`
- SSOT metadata block is required after H1 ([SSOT-26](runbook-registry.md))

---

## Package Metadata Checks - when updating pyproject.toml

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)
- Root tooling metadata SSOT: [`pyproject.toml`](../../../pyproject.toml)
- SSOT policy: [Package Metadata Policy](package-metadata-policy.md)
- Extras are MECE; `all` is the full union
- Run [RUN-02](runbook-registry.md), [RUN-03](runbook-registry.md), [RUN-04](runbook-registry.md),
  [RUN-05](runbook-registry.md), [RUN-08](runbook-registry.md), [RUN-65](runbook-registry.md),
  [RUN-66](runbook-registry.md), and [RUN-67](runbook-registry.md)

---

## Common Pitfalls

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)

---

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
from functools import cache


## Incorrect: reflect every time (slow)
def analyze_uncached(fn: Any) -> Any:
    return inspect.signature(fn)


## Correct: cached
@cache
def analyze(fn: Any) -> Any:
    return inspect.signature(fn)  # cached (see Benchmark Guide)
```

### REQUEST Dependency Leakage

```python
import asyncio
from typing import Any
from di_effect_core.injector.variants.asyncio import AsyncInjector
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

---

## Coding Conventions

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)

---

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

- [`packages/`](../../../packages): public top-level APIs always have docstrings; private helpers
  default to one-line.
- command-plane entries + [`tools/`](../../../tools/README.md): all top-level functions/classes are
  documented (private included).
- [`examples/`](../../../examples/README.md): all top-level functions/classes are documented; module
  docstring uses the example template.
- Signature-level docstring lint (`pydoclint`) and docstring coverage target
  [`packages/`](../../../packages) only; command modules/tools/examples/`.githooks` use module
  layout enforcement for presence and private multi-line reasons.

---

## Quick Links

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](developer-cheatsheet.md)
- **Docs**: [Guides Index](../../README.md)
- **API reference**: [Quick Start Guide][guide-framework-overview]
- **Implementation**:

  [Core Type Implementation](../../architecture/implementation-reference.md)
- **ADR decisions**: [Architecture Decision Records (ADR)](../../decisions/adr/README.md)

**Tip**: Print this page and keep it near your monitor.

[config-env-integration-example]: ../../../.config/env/integration/.env.integration.example
[config-module-layout-schema]: ../../../rules/lint/module_layout.schema.json
[guide-documentation-consistency-checks-when-updating-adrcore-docs]: #documentation-consistency-checks---when-updating-adrcore-docs
[guide-enterprise-positioning]: ../usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot
[guide-framework-overview]: ../../architecture/framework-overview.md#quick-start-guide
[guide-package-metadata-checks-when-updating-pyprojecttoml]: #package-metadata-checks---when-updating-pyprojecttoml
[implementation-cli]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/normalization/cli.py
[implementation-run]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py

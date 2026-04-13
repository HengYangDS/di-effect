# DI+Effect Framework - Quick Reference

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Reference Guides Index](README.md)

**5-minute overview** | [Full document](../../architecture/framework-overview.md)

## Section Index

This document is split into focused sections:

- [CLI Config](#cli-config)
- [CLI Completions](#cli-completions)
- [Core Concepts](#core-concepts)
- [Example Scripts](#example-scripts)
- [ADR At-a-Glance](#adr-at-a-glance)
- [Code Quick Lookup](#code-quick-lookup)
- [Concurrency Model](#concurrency-model)
- [Performance Notes](#performance-notes)
- [Policy Gates (SSOT)](#policy-gates-ssot)
- [Format Selection](#format-selection)
- [Implementation Timeline](#implementation-timeline)
- [Quick Navigation](#quick-navigation)

For cross-links and navigation, use the section index above.

______________________________________________________________________

## CLI Config

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)
- Precedence: CLI options > env vars > config file > defaults.
- Non-interactive output: set `RICH_DISABLE=1` to force stdlib logging. See Environment Flags in
  [Runbook Registry](runbook-registry.md).
- Details: [CLI Config Precedence](cli-config-precedence.md).
- Policy runner: [`scripts/run/run_policy.py`](../../../scripts/run/run_policy.py).
  Template:

```bash
di-effect doctor config --template --script scripts/run/run_policy.py --config-section policy
```

Scaffold:

```bash
di-effect init --script scripts/run/run_policy.py --config var/config/policy.toml --config-section policy
```

Export:

```bash
di-effect doctor config --export --script scripts/run/run_policy.py --export-output var/config/policy.resolved.toml
```

______________________________________________________________________

## CLI Completions

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)
- Generate: see [RUN-37](runbook-registry.md) in [Runbook Registry](runbook-registry.md) or use
  [`scripts/generate/generate_completions.py`](../../../scripts/generate/generate_completions.py).
- Check: see [SSOT-10D](runbook-registry.md) in [Runbook Registry](runbook-registry.md) or use
  [`scripts/checks/check_cli_completions.py`](../../../scripts/checks/check_cli_completions.py).
- Scaffold: `di-effect init --completions --shell powershell`.
- Preview: add `--dry-run` to `di-effect init` before writing.

______________________________________________________________________

## Core Concepts

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

______________________________________________________________________

## Five-Layer Effect Architecture

```python
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.core import Injector
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.registry import Registry
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param


class Databasee:
    def get_user(self, user_id: int) -> "User":
        return User(user_id)


class User:
    def __init__(self, user_id: int) -> None:
        self.id = user_id


## Layer 0: Result[E, T]
result = Result.success(42)

## Layer 1: Effect[R, E, T] - pure composition
effect = Effect.pure(42).map(lambda x: x * 2)
effect_result = effect.run({})  # Result[Exception, int]
effect_message = effect_result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)


## Layer 2: Computation[R, E, T] - policy wrapper over Effect + metadata/hooks
@di.injectable
def handler(db: Inject[Databasee], user_id: Param[int]) -> Result[Exception, User]:
    return Result.success(db.get_user(user_id))


## Layer 3: Dependency management (Registry/Scope) - inside Injector
registry = Registry()
db_key = TypeKey(Databasee)
registry.register(db_key, lambda: Databasee(), scope=Scope.SINGLETON)
reg = registry.get(db_key)
if reg is None:
    raise RuntimeError("Registration missing")
scope = ScopeManager(registry.get_global_version())
db = scope.get_instance(db_key, reg)

## Layer 4: Injector - orchestration
injector = Injector()
result = injector.run(handler, user_id=123)
user_message = result.fold(
    lambda error: f"Error: {error}",
    lambda user: f"User: {user}",
)
```

**Note**: For pure functions that return a plain value, use `di.pure` or `Computation.from_pure` to
wrap into a Result.

### Result Monad

```python
## Type-safe error handling
from di_effect_core.result.base import Result


def parse_int(s: str) -> Result[ValueError, int]:
    try:
        return Result.success(int(s))
    except ValueError as exc:
        return Result.failure(exc)


result = Result.success("42").flat_map(parse_int)
## Success(value=42)

result = Result.success("bad").flat_map(parse_int)
## Failure(error=ValueError('Not a number'))
```

- **Result core combinators**: map/flat_map/map_error/or_else/fold + sequence/traverse (fail-fast).
- **Result extensions**: `di_effect_core.result.combinators` (map_or/map_or_else, apply,
  zip/zip_with, swap (only when Success holds Exception), ensure) +
  `di_effect_core.result.inspectors` (inspect_success/inspect_failure).

### Result vs Exception Boundaries

| Boundary                 | Use Result                                                 | Use Exceptions                                                    | Notes                                 |
| ------------------------ | ---------------------------------------------------------- | ----------------------------------------------------------------- | ------------------------------------- |
| Business/domain failures | expected validation errors, missing data, policy decisions | -                                                                 | Result carries business failures      |
| Platform/system failures | -                                                          | infra outages, adapter bugs, misconfiguration, programming errors | Exceptions bubble to failure boundary |
| Boundary crossing        | Result -> exception only at adapter boundaries             | Exception -> Failure only when explicitly captured                | Keep classification stable            |

### Dependency Injection

```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result
from di_effect_core.registry.scope import Scope
from di_effect_core.runtime.di import di


class Databasee:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def save(self, order: "Order") -> None:
        _ = order
        return None


class Cache:
    def invalidate(self, key: str) -> None:
        _ = key
        return None


class Order:
    def __init__(self, order_id: int) -> None:
        self.id = order_id


injector = Injector()

## Register
injector.register(Databasee, lambda: Databasee("conn"), Scope.SINGLETON)
injector.register(Cache, lambda: Cache(), Scope.TRANSIENT)

## Resolve
db = injector.resolve(Databasee)


## Auto-inject
@di.injectable
def create_order(
    db: Inject[Databasee],
    cache: Inject[Cache],
    data: Param[dict],
) -> Result[Exception, Order]:
    order = Order(**data)
    db.save(order)
    cache.invalidate(f"order:{order.id}")
    return Result.success(order)


result = injector.run(create_order, data={"order_id": 1})
order_message = result.fold(
    lambda error: f"Error: {error}",
    lambda order: f"Order: {order}",
)
```

**Note**: Bare Python types are shorthand for `TypeKey`. Use `NameKey` for named/config
dependencies; no implicit type/name conversion. **Note**: `@di.register` uses a bound facade; bind
first with `di = di.use(Injector())`.

______________________________________________________________________

## Example Scripts

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)
- [`examples/foundations/injector_basics.py`](../../../examples/foundations/injector_basics.py)
  (run: [RUN-80](runbook-registry.md) `examples.foundations.injector_basics`)
- [`examples/foundations/injector_async.py`](../../../examples/foundations/injector_async.py)
  (run: [RUN-80](runbook-registry.md) `examples.foundations.injector_async`)
- Full list: [`examples/README.md`](../../../examples/README.md)

______________________________________________________________________

## ADR At-a-Glance

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

- 35 ADRs registered (34 Accepted / 0 Draft / 1 Superseded), see
  [Architecture Decision Records (ADR)](../../adr/README.md)

- Key decisions:

  - [ADR-001 immutability](../../adr/accepted/adr-001-immutability.md)
  - [ADR-002 five-layer architecture](../../adr/accepted/adr-002-effect-five-layer.md)
  - [ADR-004 Injector.run returns Result](../../adr/accepted/adr-004-di-run-return.md)
  - [ADR-009 TypeVar registry](../../adr/accepted/adr-009-type-variable-management.md)
  - [ADR-020 enterprise architecture](../../adr/accepted/adr-020-enterprise-architecture.md)
  - [ADR-023 Result definition](../../adr/accepted/adr-023-result-type-definition.md)
  - [ADR-028 error channel strategy](../../adr/accepted/adr-028-error-channel-policy.md)
  - [ADR-029 MapBackend](../../adr/accepted/adr-029-mapbackend-strategy.md)
  - [ADR-030 DepKey policy](../../adr/accepted/adr-030-dependency-key-policy.md)
  - [ADR-031 Field capability absorption (no facade)](../../adr/accepted/adr-031-field-capability-absorption.md)
  - [ADR-032 compat boundary](../../adr/accepted/adr-032-compatibility-base-boundary.md)
  - [ADR-033 cycle policy](../../adr/accepted/adr-033-dependency-cycle-policy.md)

______________________________________________________________________

## Code Quick Lookup

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

______________________________________________________________________

## Exception Handling

```python
## ADR-007: inherit from Error
from di_effect_core.injector.core import Injector
from di_effect_core.exceptions.base import Error
from di_effect_core.exceptions.missing import DependencyNotFoundError


class Database:
    pass


injector = Injector()

try:
    injector.resolve(Database)  # typo
except DependencyNotFoundError as e:
    assert isinstance(e, Error)
    suggestions = e.suggestions  # ['Databasee']
```

### Performance Optimization

```python
## ADR-008: backports
from typing import Any
import inspect
from di_effect_compat.cache import cache, cached_property


@cache  # target: see BENCHMARK_SPEC
def _cached_signature(fn: Any) -> Any:
    return inspect.signature(fn)


def analyze(fn: Any) -> Any:
    return _cached_signature(fn)


class Computation:
    @cached_property  # lazy
    def dep(self) -> Any:
        return analyze(self._fn)
```

### Registry Utilities

```python
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.builder import RegistryBuilder
from di_effect_core.registry.scope import Scope

builder = RegistryBuilder()
builder.register(TypeKey(Databasee), lambda: Databasee(), scope=Scope.SINGLETON)
registry = builder.freeze()  # prevent further mutation
```

### Diagnostics and Plan Cache

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector

config = DIConfig(plan_cache_policy="compatible", plan_cache_auto_prune=True)
injector = Injector(config=config)
stats = injector.plan_cache_stats()
pruned = injector.plan_cache_prune()
injector.plan_cache_clear()
snapshot = injector.diagnostics()
plan_snapshot = injector.plan_cache_snapshot()
```

```text
di-effect doctor graph --factory module:build_injector
di-effect doctor graph --mermaid -
di-effect doctor graph --graph-json var/artifacts/graph.json --strong-only
di-effect doctor graph --edges-summary
di-effect doctor plan
di-effect doctor plan --json
di-effect doctor plan --check
di-effect doctor plan --prune
di-effect doctor plan --prune-strict
di-effect doctor plan --filter incompatible
di-effect doctor plan --export var/artifacts/plan_cache.json
di-effect doctor plan --import var/artifacts/plan_cache.json
```

### Dependency Annotation Validation

```python
from di_effect_core.computation.core import Computation
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result


class Repo:
    pass


def handler(repo: Inject[Repo], limit: Param[int], missing) -> Result[Exception, str]:
    _ = missing
    return Result.success("ok")


report = Computation.from_function(handler, strict=False).validate_dependencies()
assert report.ok is False
```

### Circular Dependencies

```python
## B-3: Lazy[T]
from typing import Any
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject


class OrderService:
    def find_by_user(self, user_id: int) -> Any:
        return []


class UserService:
    def __init__(self, order_service: Lazy[Inject["OrderService"]]) -> None:
        self.order_service = order_service  # deferred resolution

    def get_orders(self, user_id: Any) -> Any:
        return self.order_service.get().find_by_user(user_id)
```

### Lifecycle

```python
## B-5: Lifecycle hooks
from typing import Any


def create_connection(*_args: Any, **_kwargs: Any) -> Any:
    class _Conn:
        def __init__(self) -> None:
            self.closed = False

        def close(self) -> Any:
            self.closed = True

    return _Conn()


class Databasee:
    def __post_init__(self) -> Any:
        """Called after injection."""
        self.conn = create_connection("postgres://")

    def __pre_destroy__(self) -> Any:
        """Cleanup before disposal."""
        self.conn.close()
```

### Visualization

```python
from di_effect_core.injector.core import Injector


class TextFormatter:
    def format(self, stats) -> str:
        return (
            "Dependency Graph Statistics:\n"
            f"Nodes: {stats.node_count}\n"
            f"Edges: {stats.edge_count}\n"
            f"DAG: {stats.is_dag}"
        )


injector = Injector()

## ADR-018: Mermaid/JSON
mermaid = injector.dependency_graph.to_mermaid(include_lazy=False)
graph_json = injector.dependency_graph.to_json(include_lazy=True)

## ADR-018: Graph statistics (Return, Don't Print)
stats = injector.dependency_graph.get_statistics()
## User-side formatting/output (core returns data only)
formatted = TextFormatter().format(stats)
```

### Monitoring

```python
## ADR-015: OpenTelemetry (extension-only)
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

plugin = OpenTelemetryPlugin(service_name="my-app")
get_global_hooks().register(plugin)
## -> automatic dependency resolution tracing
```

______________________________________________________________________

## Concurrency Model

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

______________________________________________________________________

## Single-threaded - default

```python
from di_effect_core.injector.core import Injector

injector = Injector()  # no locks, fastest
```

### Multi-threaded

```python
from di_effect_core.injector.threading import ThreadSafeInjector

injector = ThreadSafeInjector()  # ADR-012: lock-free reads + scope write locks
```

### Async

```python
from typing import Any
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.registry.scope import Scope


class Databasee:
    pass


class Cache:
    pass


async_injector = AsyncInjector()  # ADR-010
async_injector.register(Databasee, lambda: Databasee(), scope=Scope.SINGLETON)
async_injector.register(Cache, lambda: Cache(), scope=Scope.SINGLETON)


@di.injectable
async def handler(
    db: Inject[Databasee], cache: Inject[Cache]
) -> Result[Exception, str]:
    _ = cache
    return Result.success(f"ready:{db.__class__.__name__}")


async def run_async() -> Any:
    result = await async_injector.run(handler)
    async_message = result.fold(
        lambda error: f"Error: {error}",
        lambda value: f"Value: {value}",
    )
    # db, cache resolved concurrently (asyncio.gather)
    _ = async_message
```

______________________________________________________________________

## Performance Notes

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

| Optimization            | Notes                                         |
| ----------------------- | --------------------------------------------- |
| Signature cache         | Cached signature analysis (ADR-006)           |
| Progressive compilation | Plan reuse (ADR-013)                          |
| GlobalCache (optional)  | Cross-injector reuse (ADR-016)                |
| Async concurrency       | I/O-bound overlap via AsyncInjector (ADR-010) |

______________________________________________________________________

## Policy Gates (SSOT)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)
- Full policy gate: [RUN-01](runbook-registry.md) in [Runbook Registry](runbook-registry.md) via
  [`scripts/run/run_policy.py`](../../../scripts/run/run_policy.py).
- Preview gate list: `python -m scripts.run.run_policy --list` (`--json` for machine output;
  implementation: [run_policy.py](../../../scripts/run/run_policy.py)).
- Build target gate: [RUN-08](runbook-registry.md) (Hatch wheel include/sources) via
  [`scripts/checks/check_package_build_targets.py`](../../../scripts/checks/check_package_build_targets.py).
- Metadata sync: [RUN-66](runbook-registry.md) (package metadata) via
  [`scripts/sync/sync_package_metadata.py`](../../../scripts/sync/sync_package_metadata.py) and
  [RUN-67](runbook-registry.md) (build targets) via
  [`scripts/sync/sync_package_build_targets.py`](../../../scripts/sync/sync_package_build_targets.py).
- Script literal guard: `python -m scripts.checks.check_script_literals`
  ([check_script_literals.py](../../../scripts/checks/check_script_literals.py)).
- Format selection guard: `python -m scripts.checks.check_format_selection`
  ([check_format_selection.py](../../../scripts/checks/check_format_selection.py)).
- Metadata block lint: [SSOT-26](runbook-registry.md)
  ([check_ssot_metadata.py](../../../scripts/checks/check_ssot_metadata.py)) in
  [Runbook Registry](runbook-registry.md).

______________________________________________________________________

## Format Selection

- **Status**: Active
- **Last Updated**: 2026-03-05
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)
- Compliance report: `python -m scripts.run.run_compliance_report`
  ([run_compliance_report.py](../../../scripts/run/run_compliance_report.py)).
- Compliance diff: `python -m scripts.maintenance.diff_compliance_report --baseline <path>`
  ([diff_compliance_report.py](../../../scripts/maintenance/diff_compliance_report.py)).
- Migration audit: `python -m scripts.maintenance.format_migration_audit`
  ([format_migration_audit.py](../../../scripts/maintenance/format_migration_audit.py)).
- Migration audit by owner: `python -m scripts.maintenance.format_migration_audit --owner <owner>`
  ([format_migration_audit.py](../../../scripts/maintenance/format_migration_audit.py)).
- Template scaffold: `python -m scripts.maintenance.scaffold_format_templates`
  ([scaffold_format_templates.py](../../../scripts/maintenance/scaffold_format_templates.py)).
- Template schema check: `python -m scripts.checks.check_format_template_schema`
  ([check_format_template_schema.py](../../../scripts/checks/check_format_template_schema.py)).
- Format advisor: `di-effect doctor format --path <file>`.
- Format advisor JSON: `di-effect doctor format --path <file> --json` (add `--strict` to fail on
  violations).
- Format policy check (changed, blocking): `python -m scripts.checks.check_format_selection --changed-only`.
- Format policy check (full, blocking): `python -m scripts.checks.check_format_selection`.
- `.txt` is conditional (requirements/snapshots/approved exceptions only); prose docs use `.md`.
- `.log` and `.jsonl` are runtime artifacts and must stay under `var/`.

Example (JSON output + strict):

```bash
di-effect doctor format --path .config/lint/markdown/mermaid.json --json --strict
```

Sample policy file: [mermaid.json](../../../.config/lint/markdown/mermaid.json).

______________________________________________________________________

## Implementation Timeline

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

```text
Week 1-2: Phase 1 (MVP) 10 days ################
Week 3-5: Phase 2 (Core) 15 days ##########################
Week 6-7: Phase 3 (Advanced) 8 days ############
Week 8: Phase 4 (Production) 5 days ########

Total: 38 days (code) + 27-33 days (docs) = 65-71 days
```

______________________________________________________________________

## Quick Navigation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

| Need                | Document                                                                                  |
| ------------------- | ----------------------------------------------------------------------------------------- |
| Quick start         | [Quick Start Guide](../../architecture/framework-overview.md#quick-start-guide)           |
| Architecture        | [Architecture Layers and DSL](../../architecture/architecture-layers.md)                  |
| Type system         | [Core Type System Specification](../../architecture/type-system.md)                       |
| Implementation      | [Core Type Implementation](../../architecture/implementation-reference.md)                |
| Advanced features   | [Compilation Optimization and Caching](../../architecture/lifecycle-and-diagnostics.md)   |
| Implementation plan | [Implementation Guide](../../architecture/implementation-roadmap.md)                      |
| Package metadata    | [Package Metadata Policy (pyproject.toml)](package-metadata-policy.md)                    |
| ADR decisions       | [Architecture Decision Records (ADR)](../../adr/README.md)                                |
| Project status      | [DI + Effect Framework - Project Status Report](../../architecture/framework-overview.md) |

- **App-layer minimization**: see
  [Application-Layer Minimization Patterns - SSOT](../usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot)
  and [Core Code Examples - Application Patterns](../usage/application-patterns.md).
- **Spec pipeline**: SystemSpec -> validate -> compile (see
  [SystemSpec and Pipeline Patterns](../usage/application-patterns/system-spec-and-pipeline-patterns.md)).
  **SPEC_ERR\_\* codes**: stable strings for CI parsing (see
  [SystemSpec Validation - Deterministic Checks](../usage/application-patterns/system-spec-and-pipeline-patterns.md#systemspec-validation---deterministic-checks)).
- **SpecIssue**: see
  [SpecIssue Filter and Format - Minimal Example](../usage/application-patterns/system-spec-and-pipeline-patterns.md#specissue-filter-and-format---minimal-example)
  for the recommended diagnostics shape; it is not required by core runtime.
- **SpecIssue code**: must be stable for CI parsing; additional fields are allowed (see
  [SystemSpec Validation - Deterministic Checks](../usage/application-patterns/system-spec-and-pipeline-patterns.md#systemspec-validation---deterministic-checks)).
- **Spec cache**: fingerprint includes provider identity + spec version token (see
  [Spec Fingerprint and Injector Cache - Minimal Example](../usage/application-patterns/system-spec-and-pipeline-patterns.md#spec-fingerprint-and-injector-cache---minimal-example)).
- **Next step**: Read [Quick Start Guide](../../architecture/framework-overview.md#quick-start-guide) to go deeper.

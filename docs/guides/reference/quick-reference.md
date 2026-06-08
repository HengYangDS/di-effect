# DI+Effect Framework - Quick Reference

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Reference Guides Index](README.md)

**5-minute overview** | [Full document](../../architecture/framework-overview.md)

## Section Index

This document is split into focused sections:

- [CLI Config](#cli-config)
- [CLI Completions](#cli-completions)
- [Core Concepts](#core-concepts)
- [Example Workflows](#example-workflows)
- [ADR At-a-Glance](#adr-at-a-glance)
- [Code Quick Lookup](#code-quick-lookup)
- [Concurrency Model](#concurrency-model)
- [Performance Notes](#performance-notes)
- [Policy Gates (SSOT)](#policy-gates-ssot)
- [Format Selection](#format-selection)
- [Implementation Planning Boundary](#implementation-planning-boundary)
- [Quick Navigation](#quick-navigation)

For cross-links and navigation, use the section index above.

---

## CLI Config

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)
- Precedence: CLI options > env vars > config file > defaults.
- Non-interactive output: set `RICH_DISABLE=1` to force stdlib logging. See Environment Flags in
  [Runbook Registry](runbook-registry.md).
- Details: [CLI Config Precedence](cli-config-precedence.md).
- Policy surface:
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py`][implementation-run].
  Template:

```bash
di-effect doctor config --template --surface policy.run --config-section policy
```

Scaffold:

```bash
di-effect init --surface policy.run --config var/config/policy.toml --config-section policy
```

Export:

```bash
di-effect doctor config --export --surface policy.run --export-output var/config/policy.resolved.toml
```

---

## CLI Completions

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)
- Generate: see [RUN-37](runbook-registry.md) in [Runbook Registry](runbook-registry.md) or use
  `di-effect repo workspace completions`.
- Default generation writes the canonical Bash projection; pass `--shell` explicitly for other shell
  sets.
- Check: see [SSOT-10D](runbook-registry.md) in [Runbook Registry](runbook-registry.md) or use
  `di-effect repo check cli completions`.
- Scaffold: `di-effect init --completions --shell powershell`.
- Preview: add `--dry-run` to `di-effect init` before writing.

---

## Core Concepts

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

---

## Five-Layer Effect Architecture

```python
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.core import Registry
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param


class Database:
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
def handler(db: Inject[Database], user_id: Param[int]) -> Result[Exception, User]:
    return Result.success(db.get_user(user_id))


## Layer 3: Dependency management (Registry/Scope) - inside Injector
registry = Registry()
db_key = TypeKey(Database)
registry.register(db_key, lambda: Database(), scope=Scope.SINGLETON)
reg = registry.get(db_key)
if reg is None:
    raise RuntimeError("Registration missing")
scope = ScopeManager(registry.get_global_version())
db = scope.get_instance(db_key, reg, reg.factory)

## Layer 4: Injector - orchestration
injector = Injector()
injector.register(Database, lambda: Database(), scope=Scope.SINGLETON)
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
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result
from di_effect_core.registry.scope import Scope
from di_effect_core.runtime.di import di


class Database:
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
injector.register(Database, lambda: Database("conn"), scope=Scope.SINGLETON)
injector.register(Cache, lambda: Cache(), scope=Scope.TRANSIENT)

## Resolve
db = injector.resolve(Database)


## Auto-inject
@di.injectable
def create_order(
    db: Inject[Database],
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

---

## Example Workflows

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)
- [`examples/core/dependency_injection/injector_basics.py`][implementation-injector-basics] (covered
  by [RUN-20](runbook-registry.md))
- [`examples/core/dependency_injection/injector_async.py`][implementation-injector-async] (covered
  by [RUN-20](runbook-registry.md))
- Full list: [`examples/README.md`](../../../examples/README.md)

---

## ADR At-a-Glance

- **Status**: Active
- **Last Updated**: 2026-05-12
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)
- 41 ADRs registered (40 Accepted / 0 Draft / 1 Superseded), see
  [Architecture Decision Records (ADR)](../../decisions/adr/README.md)
- Key decisions:

  - [ADR-001 immutability](../../decisions/adr/accepted/adr-001-immutability.md)
  - [ADR-002 five-layer architecture][adr-effect-five-layer]
  - [ADR-004 Injector.run returns Result][adr-di-run-return]
  - [ADR-009 TypeVar registry][adr-type-variable-management]
  - [ADR-020 enterprise architecture][decision-adr-020-enterprise-architecture]
  - [ADR-023 Result definition][adr-result-type-definition]
  - [ADR-028 error channel strategy][adr-error-channel-policy]
  - [ADR-029 MapBackend](../../decisions/adr/accepted/adr-029-mapbackend-strategy.md)
  - [ADR-030 DepKey policy][adr-dependency-key-policy]
  - [ADR-031 Field capability absorption (no facade)][decision-adr-031-field-capability-absorption]
  - [ADR-032 Python-portability boundary][decision-adr-032-python-portability-boundary]
  - [ADR-033 cycle policy][adr-dependency-cycle-policy]
  - [ADR-038 repo
    ontology](../../decisions/adr/accepted/adr-038-repo-ontology-and-projection-control-plane.md)
  - [ADR-039 subject-transition
    kernel][decision-adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence]
  - [ADR-040 package topology][adr-package-topology]
  - [ADR-041 package
    ontology](../../decisions/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)

---

## Code Quick Lookup

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

---

## Exception Handling

```python
## ADR-007: inherit from Error
from di_effect_core.injector.variants.core import Injector
from di_effect_core.exceptions.base import Error
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError


class Database:
    pass


injector = Injector()

try:
    injector.resolve(Database)  # missing registration
except DependencyNotFoundError as e:
    assert isinstance(e, Error)
    suggestions = e.context.get("suggestions", [])
```

### Performance Optimization

```python
## ADR-008: retired runtime-backport boundary
from typing import Any
import inspect
from functools import cache, cached_property


@cache  # target: see Benchmark Guide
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
builder.register(TypeKey(Database), lambda: Database(), scope=Scope.SINGLETON)
registry = builder.freeze()  # prevent further mutation
```

### Diagnostics and Plan Cache

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.core import Injector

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


class Database:
    def __post_init__(self) -> Any:
        """Called after injection."""
        self.conn = create_connection("postgres://")

    def __pre_destroy__(self) -> Any:
        """Cleanup before disposal."""
        self.conn.close()
```

### Visualization

```python
from di_effect_core.injector.variants.core import Injector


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

---

## Concurrency Model

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

---

## Single-threaded - default

```python
from di_effect_core.injector.variants.core import Injector

injector = Injector()  # no locks, fastest
```

### Multi-threaded

```python
from di_effect_core.injector.variants.threading import ThreadSafeInjector

injector = ThreadSafeInjector()  # ADR-012: lock-free reads + scope write locks
```

### Async

```python
from typing import Any
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.registry.scope import Scope


class Database:
    pass


class Cache:
    pass


async_injector = AsyncInjector()  # ADR-010
async_injector.register(Database, lambda: Database(), scope=Scope.SINGLETON)
async_injector.register(Cache, lambda: Cache(), scope=Scope.SINGLETON)


@di.injectable
async def handler(db: Inject[Database], cache: Inject[Cache]) -> Result[Exception, str]:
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

---

## Performance Notes

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

| Optimization            | Notes                                                                         |
| ----------------------- | ----------------------------------------------------------------------------- |
| Signature cache         | Cached signature analysis (ADR-006; [Benchmark Guide](../perf/benchmarks.md)) |
| Progressive compilation | Plan reuse (ADR-013; [Benchmark Guide](../perf/benchmarks.md))                |
| GlobalCache (optional)  | Cross-injector reuse (ADR-016)                                                |
| Async concurrency       | I/O-bound overlap via AsyncInjector (ADR-010)                                 |

---

## Policy Gates (SSOT)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)
- Full policy gate: [RUN-01](runbook-registry.md) in [Runbook Registry](runbook-registry.md) via
  `di-effect policy run`.
- Preview gate list: `di-effect policy run --list` (`--json` for machine output).
- Build target gate: [RUN-08](runbook-registry.md) (Hatch wheel include/sources) via
  `packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/metadata/checks.py`
  ([implementation][implementation-checks]).
- Metadata sync: [RUN-66](runbook-registry.md) (package metadata) via
  `packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/consistency`
  `sync_metadata.py` ([implementation][implementation-sync-metadata]) and
  [RUN-67](runbook-registry.md) (build targets) via
  `packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/build` `sync_targets.py`
  ([implementation][implementation-sync-targets]).
- Command literal guard: `di-effect repo check policy command-literals`
  ([command_literals.py][implementation-literals]).
- Format selection guard: `di-effect repo check quality format-selection`
  ([selection.py][implementation-selection]).
- Metadata block lint: [SSOT-26](runbook-registry.md) ([quality.py][implementation-quality]) in
  [Runbook Registry](runbook-registry.md).

---

## Format Selection

- **Status**: Active
- **Last Updated**: 2026-03-05
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)
- Compliance report: `di-effect repo governance report compliance`
  ([control.py][implementation-control]).
- Compliance diff: `di-effect repo governance report compliance-diff --reference <path>`
  ([diff.py][implementation-diff]).
- Migration audit: `di-effect repo governance report format-migration`
  ([format_migration.py][implementation-format-migration]).
- Migration audit by owner: `di-effect repo governance report format-migration --owner <owner>`
  ([format_migration.py][implementation-format-migration]).
- Template scaffold: `di-effect repo scaffold format-templates`
  ([format_templates.py][implementation-module]).
- Template schema check: `di-effect repo check quality format-template-schema`
  ([template_schema.py][implementation-template-schema]).
- Format advisor: `di-effect doctor format --path <file>`.
- Format advisor JSON: `di-effect doctor format --path <file> --json` (add `--strict` to fail on
  violations).
- Format policy check (changed, blocking):
  `di-effect repo check quality format-selection --changed-only`.
- Format policy check (full, blocking): `di-effect repo check quality format-selection`.
- `.txt` is conditional (requirements/snapshots/approved exceptions only); prose docs use `.md`.
- `.log` and `.jsonl` are runtime artifacts and must stay under `var/`.

Example (JSON output + strict):

```bash
di-effect doctor format --path .config/lint/markdown/mermaid.json --json --strict
```

Sample policy file: [mermaid.json](../../../.config/lint/markdown/mermaid.json).

---

## Implementation Planning Boundary

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

Architecture no longer owns phase delivery plans. Use
[Planning Boundary](../../architecture/planning-boundary.md) to choose the right current surface:
OpenSpec for behavior changes, ADR/DEC for durable decisions, planning docs for execution plans, and
package sources for implemented truth.

---

## Quick Navigation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](quick-reference.md)

| Need              | Document                                                                                  |
| ----------------- | ----------------------------------------------------------------------------------------- |
| Quick start       | [Quick Start Guide](../../architecture/framework-overview.md#quick-start-guide)           |
| Architecture      | [Architecture Layers and DSL](../../architecture/architecture-layers.md)                  |
| Type system       | [Core Type System Specification](../../architecture/type-system.md)                       |
| Implementation    | [Core Type Implementation](../../architecture/implementation-reference.md)                |
| Advanced features | [Compilation Optimization and Caching](../../architecture/lifecycle-and-diagnostics.md)   |
| Planning boundary | [Planning Boundary](../../architecture/planning-boundary.md)                              |
| Package metadata  | [Package Metadata Policy (pyproject.toml)](package-metadata-policy.md)                    |
| ADR decisions     | [Architecture Decision Records (ADR)](../../decisions/adr/README.md)                      |
| Project status    | [DI + Effect Framework - Project Status Report](../../architecture/framework-overview.md) |

- **App-layer minimization**: see
  [Application-Layer Minimization Patterns - SSOT][guide-enterprise-positioning] and
  [Core Code Examples - Application Patterns](../usage/application-patterns.md).
- **Spec pipeline**: SystemSpec -> validate -> compile (see
  [SystemSpec and Pipeline Patterns][guide-system-spec-and-pipeline-patterns]). **SPEC_ERR\_\*
  codes**: stable strings for CI parsing (see
  [SystemSpec Validation - Deterministic Checks][guide-system-spec-and-pipeline-patterns-3]).
- **SpecIssue**: see
  [SpecIssue Filter and Format - Minimal Example][guide-system-spec-and-pipeline-patterns-4] for the
  recommended diagnostics shape; it is not required by core runtime.
- **SpecIssue code**: must be stable for CI parsing; additional fields are allowed (see
  [SystemSpec Validation - Deterministic Checks][guide-system-spec-and-pipeline-patterns-3]).
- **Spec cache**: fingerprint includes provider identity + spec version token (see
  [Spec Fingerprint and Injector Cache - Minimal
  Example][guide-system-spec-and-pipeline-patterns-5]).
- **Next step**: Read
  [Quick Start Guide](../../architecture/framework-overview.md#quick-start-guide) to go deeper.

[adr-dependency-cycle-policy]: ../../decisions/adr/accepted/adr-033-dependency-cycle-policy.md
[adr-dependency-key-policy]: ../../decisions/adr/accepted/adr-030-dependency-key-policy.md
[adr-di-run-return]: ../../decisions/adr/accepted/adr-004-di-run-return.md
[adr-effect-five-layer]: ../../decisions/adr/accepted/adr-002-effect-five-layer.md
[adr-error-channel-policy]: ../../decisions/adr/accepted/adr-028-error-channel-policy.md
[adr-package-topology]: ../../decisions/adr/accepted/adr-040-package-topology-and-canonical-host-convergence.md
[adr-result-type-definition]: ../../decisions/adr/accepted/adr-023-result-type-definition.md
[adr-type-variable-management]: ../../decisions/adr/accepted/adr-009-type-variable-management.md
[decision-adr-020-enterprise-architecture]: ../../decisions/adr/accepted/adr-020-enterprise-architecture.md
[decision-adr-031-field-capability-absorption]: ../../decisions/adr/accepted/adr-031-field-capability-absorption.md
[decision-adr-032-python-portability-boundary]: ../../decisions/adr/accepted/adr-032-python-portability-boundary.md
[decision-adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence]: ../../decisions/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
[guide-enterprise-positioning]: ../usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot
[guide-system-spec-and-pipeline-patterns]: ../usage/application-patterns/system-spec-and-pipeline-patterns.md
[guide-system-spec-and-pipeline-patterns-3]: ../usage/application-patterns/system-spec-and-pipeline-patterns.md#systemspec-validation---deterministic-checks
[guide-system-spec-and-pipeline-patterns-4]: ../usage/application-patterns/system-spec-and-pipeline-patterns.md#specissue-filter-and-format---minimal-example
[guide-system-spec-and-pipeline-patterns-5]: ../usage/application-patterns/system-spec-and-pipeline-patterns.md#spec-fingerprint-and-injector-cache---minimal-example
[implementation-checks]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/metadata/checks.py
[implementation-control]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/control.py
[implementation-diff]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/diff.py
[implementation-format-migration]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/format_migration.py
[implementation-injector-async]: ../../../examples/core/dependency_injection/injector_async.py
[implementation-injector-basics]: ../../../examples/core/dependency_injection/injector_basics.py
[implementation-literals]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/command_surfaces/literals.py
[implementation-module]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/scaffold/module.py
[implementation-quality]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[implementation-run]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py
[implementation-selection]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/format/selection.py
[implementation-sync-metadata]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/consistency/sync_metadata.py
[implementation-sync-targets]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/build/sync_targets.py
[implementation-template-schema]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/format/template_schema.py

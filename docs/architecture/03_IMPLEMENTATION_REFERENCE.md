# Implementation Reference

- **Last Updated**: 2026-03-23
- **Status**: Active

Core type implementation, dependency injection system, utilities, hooks and plugin system, testing standards.

---

# 03 Core Type Implementation

- **Document Series**: 03 Implementation Guide (Part 1/5)
- **Previous**: [Type Constraints and Generics](02_TYPE_SYSTEM.md#02-type-constraints-and-generics)
- **Next**: [Dependency Injection System Implementation](#03-dependency-injection-system-implementation)
- **Reading Time**: 25 minutes

## Document Notes

This document is Part 1 of the 03 series and focuses on **core type system** implementation:

- **Effect Monad**: pure composition abstraction (ctx + Result, Layer 1)
- **Result Monad**: type-safe error handling
- **Computation**: policy wrapper over Effect for dependency analysis (Layer 2)
- **DiagnosticsReport**: structured diagnostics payload for errors and validation
- **Validation**: ValidationIssue/ValidationReport for marker checks
- **Exception hierarchy**: unified error system (shared Error base class)

**Other parts**:

- [Dependency Injection System Implementation](#03-dependency-injection-system-implementation) - dependency injection system
  implementation
- [Utility Implementations](#03-utility-implementations) - utilities and testing standards

**Key ADRs applied**:

- ADR-001: Core Data Structure Immutability
- ADR-002: Five-Layer Effect Architecture
- ADR-007: Framework Exceptions Taxonomy
- ADR-008: Backports Integration

## Table of Contents

1. [Module structure](#module-structure)
1. [exceptions/base.py](#exceptionsbasepy) - exception system (ADR-007)
1. [result/base.py](#resultbasepy) - Result[E, T] monad
1. [runtime/effect.py](#runtimeeffectpy) - Effect[R, E, T] monad (Layer 1)
1. [computation/core.py](#computationcorepy) - Computation[R, E, T] (Layer 2)
1. [diagnostics/core.py](#diagnosticscorepy) - DiagnosticsReport payloads
1. [diagnostics/validation.py](#diagnosticsvalidationpy) - ValidationIssue/ValidationReport

## Module structure

> **Section Goal**: Show where core type modules sit in the DI + Effect framework, clarify
> responsibilities, estimated LOC, and dependencies.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Root["di_effect_core"]
  Root --> Init["__init__.py API"]
  Root --> Types["types.py TypeVar"]
  Root --> Exceptions["exceptions/"]
  Root --> Result["result/"]
  Root --> Runtime["runtime/"]
  Root --> Computation["computation/"]
  Root --> Diagnostics["diagnostics/"]
  Root --> Serde["serde/"]

  Exceptions --> ExBase["base.py error base"]
  Exceptions --> ExMissing["missing.py deps"]
  Exceptions --> ExCycle["cycle.py errors"]
  Exceptions --> ExScope["scope.py errors"]
  Exceptions --> ExContract["contract.py guard"]
  Exceptions --> ExInjection["injection.py DI"]
  Exceptions --> ExResource["resource.py limits"]

  Result --> ResBase["base.py Result"]
  Result --> ResSafe["safe.py wrappers"]
  Result --> ResLog["logging.py logs"]
  Result --> ResComb["combinators.py"]
  Result --> ResOut["outcomes.py"]
  Result --> ResInspect["inspectors.py"]

  Runtime --> RtEffect["effect.py Effect"]
  Runtime --> RtDi["di.py runtime"]

  Computation --> CompCore["core.py compute"]

  Diagnostics --> DiagCore["core.py diag"]
  Diagnostics --> DiagVal["validation.py"]

  Serde --> SerdeCore["core.py encode"]
  Serde --> SerdeEx["exceptions.py"]
```

Core types live under these modules; see 03.02/03.03 for injector, registry, scope, hooks, and other
subsystems.

**Dependency chain**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  ExBase["exceptions/base.py"] --> ResBase["result/base.py"] --> RtEffect["runtime/effect.py"] --> CompCore["computation/core"] --> InjCore["injector/core.py"]
```

## exceptions/base.py

> **Section Goal**: Implement the DI exception base with structured context and diagnostics. The
> concrete error types live in `exceptions/` (missing.py, cycle.py, scope.py, contract.py,
> injection.py, resource.py).

**ADR-007**: unified Error base class (exceptions/base.py)

```python
"""Core exception base with structured context."""

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.collections.pmap import pmap
from di_effect_core.diagnostics.core import DiagnosticsReport

__all__ = ["Error"]

MAX_CONTEXT_KEYS = 8

class Error(Exception):
    """Framework base error with structured context."""

    __slots__ = ("code", "context", "diagnostics", "message")
    default_code: Optional[str] = None

    def __init__(
        self, message: str, code: Optional[str] = None, **context: Any
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code if code is not None else self.default_code
        diagnostics = context.get("diagnostics")
        if diagnostics is not None:
            diagnostics = DiagnosticsReport.from_payload(
                diagnostics,
                code=self.code,
                message=message,
            )
            context["diagnostics"] = diagnostics
        self.diagnostics = diagnostics
        self.context = pmap(_limit_context(context))

def _limit_context(context: Mapping[str, Any]) -> Dict[str, Any]:
    """Return limit context."""
    if len(context) <= MAX_CONTEXT_KEYS:
        return dict(context)
    items = list(context.items())[-MAX_CONTEXT_KEYS:]
    return dict(items)
```

**Diagnostics integration**:

- `Error(..., diagnostics=payload)` stores a `DiagnosticsReport` and exposes it via
  `error.diagnostics`.
- `Error` context is immutable via persistent map; use `with_context()` in subclasses for merge.

## result/base.py

Moved to [Core Type Implementation Appendix](#03-core-type-implementation-appendix).

## runtime/effect.py

> **Section Goal**: Implement Effect[R, E, T] pure composition (Layer 1) with map, flat_map, and
> combinators for chaining.

**ADR-002**: Layer 1 - pure composition

```python
"""Effect type and combinators for pure composition."""

from typing import Callable
from typing import Generic
from typing import Tuple
from typing import TypeVar

from di_effect_compat import attrs
from di_effect_core.result.base import Result
from di_effect_core.types import E
from di_effect_core.types import R
from di_effect_core.types import T

U = TypeVar("U")
V = TypeVar("V")

@attrs.frozen
class Effect(Generic[R, E, T]):
    """Pure composition: Reader + Result."""

    _fn: Callable[[R], Result[E, T]] = attrs.field(repr=False)

    @staticmethod
    def pure(value: T) -> "Effect[R, E, T]":
        return Effect(lambda _ctx: Result.success(value))

    def map(self, f: Callable[[T], U]) -> "Effect[R, E, U]":
        return Effect(lambda ctx: self._fn(ctx).map(f))

    def flat_map(self, f: Callable[[T], "Effect[R, E, U]"]) -> "Effect[R, E, U]":
        def _chained(ctx: R) -> Result[E, U]:
            return self._fn(ctx).flat_map(lambda value: f(value)._fn(ctx))

        return Effect(_chained)

    def zip(self, other: "Effect[R, E, U]") -> "Effect[R, E, Tuple[T, U]]":
        return self.flat_map(lambda left: other.map(lambda right: (left, right)))

    def run(self, ctx: R) -> Result[E, T]:
        return self._fn(ctx)
```

## computation/core.py

Moved to [Core Type Implementation Appendix](#03-core-type-implementation-appendix).

## diagnostics/core.py

> **Section Goal**: Provide a structured diagnostics payload for errors and validation.

```python
from di_effect_core.diagnostics.core import DiagnosticsReport

report = DiagnosticsReport(
    code="DI-COMP-DEP", message="Marker coverage", payload={"coverage": 0.75}
)
payload = report.to_dict()
```

## diagnostics/validation.py

> **Section Goal**: Provide reusable validation primitives for marker and config checks.

```python
from di_effect_core.diagnostics.validation import (
    ValidationIssue,
    ValidationReport,
    issue,
)

item = issue("Missing Inject marker", code="DI-COMP-DEP-002", path=("deps", "db"))
report = ValidationReport((item,))
assert report.ok is False
```

## Code Statistics

```text
Module Path Purpose
exceptions/ base error types and structured context
result/ Result base + combinators + outcomes
runtime/effect.py Effect composition
computation/core.py Computation with dependency metadata
diagnostics/core.py DiagnosticsReport payloads
diagnostics/validation.py ValidationIssue/ValidationReport helpers
serde/core.py Safe encoding helpers
Line counts are tracked via `python -m scripts.checks.check_doc_metrics`.
```

## Test Coverage Requirements

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Tests["tests/"]
  Tests --> Unit["unit/"]
  Unit --> UnitCore["di_effect_core"]
  UnitCore --> TestExceptions["test_exceptions.py"]
  UnitCore --> TestResult["test_result.py"]
  UnitCore --> TestEffect["test_effect.py"]
  UnitCore --> TestTypes["test_types.py"]
  UnitCore --> TestComp["test_comp_core.py"]
```

Note: `test_comp_core.py` maps to `computation/test_computation_core.py`.

Coverage target: Line >=95%, Branch >=90% (see 00_STATUS.md) Critical paths: 100%

## Next Steps

Read [Dependency Injection System Implementation](#03-dependency-injection-system-implementation) for:

- DependencyGraph construction
- Injector core implementation
- ThreadSafeInjector implementation (Scope writes locked)
- AsyncInjector async injection (`asyncio.gather`)

## 03 Dependency Injection System Implementation

- **Document Series**: 03 Implementation Guide (Part 2/5)
- **Previous**: [Core Type Implementation](#03-core-type-implementation)
- **Next**: [Utility Implementations](#03-utility-implementations)
- **Reading Time**: 35 minutes

### Document Notes

This document is Part 2 of the 03 series and focuses on **dependency injection system**
implementation:

- **DependencyGraph**: graph construction, topological sort, cycle detection, visualization (Mermaid
  \+ JSON)
- **Injector**: core injector (Layer 4), supports Singleton/Transient/Request/Session scopes
- **ThreadSafeInjector**: thread-safe injector with lock-free reads and locked Scope writes
- **AsyncInjector**: async injector using asyncio.gather for concurrent resolution
- **Dependency markers**: Inject/Value/ConfigKey mark DI dependencies; Param marks explicit runtime
  inputs. Unmarked params are ignored by the dependency scanner.

**Related document**:

- [Core Type Implementation](#03-core-type-implementation) - core type definitions
  (Effect, Result, Computation)

**Key ADRs applied**:

- ADR-004: Injector.run Return Semantics - returns Result[E, T]
- ADR-012: Thread Safety Strategy - ThreadSafeInjector lock-free reads + Scope writes locked
- ADR-010: Async Injector Architecture - AsyncInjector uses asyncio.gather
- ADR-018: Dependency Graph Export Format - Mermaid + JSON export + statistics output
- ADR-014: Synchronous Parallel Dependency Resolution - no sync parallel; use AsyncInjector instead
- ADR-011: Observability Strategy - return data objects instead of printing
- ADR-003: Core Effect Type Standardization - Computation is a policy wrapper over Effect (not an FP
  abstraction)

### Table of Contents

1. [Module structure](#module-structure)
1. [graph/core.py](#graphcorepy) - dependency graph (ADR-018)
1. [injector/core.py](#injectorcorepy) - base injector
1. [injector/threading.py](#injectorthreadingpy) - thread safety (ADR-012)
1. [injector/asyncio.py](#injectorasynciopy) - async injection (ADR-010)

### Module structure

> **Section Goal**: Show where DI system modules sit in the framework, clarify responsibilities, and
> dependencies.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Root["di_effect_core"]
  Root --> Graph["graph/"]
  Root --> Registry["registry/"]
  Root --> Injector["injector/"]
  Root --> Compiler["compiler/"]
  Root --> Scope["scope/"]
  Root --> Hooks["hooks/"]
  Root --> Policy["policy/"]
  Root --> Keys["keys/"]
  Root --> Markers["markers/"]
  Root --> Diagnostics["diagnostics/"]
  Root --> Exceptions["exceptions/"]

  Graph --> GraphCore["core.py graph"]
  Graph --> GraphModels["models.py stats"]

  Registry --> RegStore["registry.py"]
  Registry --> RegBuilder["builder.py"]
  Registry --> RegScope["scope.py"]

  Injector --> InjCore["core.py"]
  Injector --> InjThread["threading.py"]
  Injector --> InjAsync["asyncio.py"]
  Injector --> InjResolution["resolution.py"]
  Injector --> InjConfig["config.py"]
  Injector --> InjMetrics["metrics.py"]
  Injector --> InjServices["services/"]
  Injector --> InjPlanCache["plan_cache/"]
  Injector --> InjPlanOps["plan_ops/"]
  Injector --> InjResolveOps["resolve_ops/"]

  Compiler --> CompCore["core.py plan"]
  Compiler --> CompSpec["spec_plan.py"]

  Scope --> ScopeManager["manager.py"]
  Scope --> ScopeBuilder["builder.py"]

  Hooks --> HooksCore["core.py hooks"]
  Hooks --> HooksPlugins["plugins.py"]

  Markers --> MarkersInjection["injection.py"]
  Markers --> MarkersValues["values.py"]
  Markers --> MarkersSpec["spec.py"]
```

DI system spans graph/registry/injector/compiler/scope/hook modules. See 03.01 for Result/Effect.

**Dependency chain**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Comp["computation/core"] --> InjCore["injector/core.py"]
  InjCore --> InjThread["injector/threading"]
  InjCore --> InjAsync["injector/asyncio"]
  Graph["graph/core.py"] --> InjCore
  Registry["registry/registry"] --> InjCore
  ScopeMgr["scope/manager.py"] --> InjCore
```

### graph/core.py

> **Section Goal**: Implement dependency graph analysis tooling: topological sort, cycle detection,
> Mermaid visualization, JSON export, and statistics output.

**ADR-018**: Mermaid + JSON export + statistics output, **ADR-011**: return statistics data objects

**Note**: Prefer `graphlib`/`graphlib_backport` for the minimal core path. `networkx` is optional
and used only for advanced analysis or richer diagnostics; do not make it a hard dependency for
export or topological sorting.

```python
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat import attrs
from di_effect_core.keys.core import DepKey

@attrs.frozen
class GraphStatistics:
    """Dependency graph statistics data object."""

    node_count: int
    edge_count: int
    scope_distribution: Dict[str, int]
    is_dag: bool
    avg_dependencies: float
    max_dependencies: Optional[Tuple[str, str, int]]

    def to_dict(self) -> dict:
        return {
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "scope_distribution": self.scope_distribution,
            "is_dag": self.is_dag,
            "avg_dependencies": self.avg_dependencies,
            "max_dependencies": (
                {
                    "id": self.max_dependencies[0],
                    "name": self.max_dependencies[1],
                    "count": self.max_dependencies[2],
                }
                if self.max_dependencies
                else None
            ),
        }
```

`DependencyGraph` is implemented in `graph/core.py` and owns the node/edge registry, export helpers
(`to_mermaid`, `to_json`), and statistics computation (`get_statistics`).

### injector/core.py

> **Section Goal**: Provide the primary DI facade responsible for resolution orchestration, plan
> compilation, and hook emission.

```python
from typing import Optional

from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.registry.registry import Registry

class Injector:
    """Resolve and execute dependency graphs (single-thread)."""

    def __init__(
        self,
        registry: Optional[Registry] = None,
        graph: Optional[DependencyGraph] = None,
        hooks: Optional[HookManager] = None,
        config: Optional[DIConfig] = None,
    ) -> None: ...
```

Injector delegates work to internal services (registry ops, resolver, executor, scopes) and keeps
policy/config enforcement centralized.

### injector/threading.py

> **Section Goal**: Provide a thread-safe injector with scoped locking for cache writes.

```python
from typing import Optional

from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector
from di_effect_core.registry.registry import Registry

class ThreadSafeInjector(Injector):
    """Read path lock-free, scope writes locked."""

    def __init__(
        self,
        config: Optional[DIConfig] = None,
        *,
        registry: Optional[Registry] = None,
        graph: Optional[DependencyGraph] = None,
        hooks: Optional[HookManager] = None,
    ) -> None: ...
```

### injector/asyncio.py

> **Section Goal**: Provide an async injector with concurrent resolution and async scopes.

```python
from typing import Optional

from di_effect_core.injector.config import DIConfig

class AsyncInjector:
    """Async injector with asyncio.gather resolution."""

    def __init__(self, config: Optional[DIConfig] = None) -> None: ...
```

### Code Statistics

```text
Module Path Purpose
graph/ Dependency graph + Mermaid/JSON + statistics
injector/ Core injector + thread/async variants + services
registry/ Registration and scope metadata
compiler/ ExecutionPlan and spec plan support
scope/ Scope manager + helpers
Line counts are tracked via `python -m scripts.checks.check_doc_metrics`.
```

### Test Coverage Requirements

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Tests["tests/"]
  Tests --> Unit["unit/"]
  Unit --> UnitCore["di_effect_core"]
  Tests --> Integration["integration/"]
  Integration --> IntCore["di_effect_core"]
  Tests --> Property["property/"]
  Property --> PropCore["di_effect_core"]
```

Coverage target: Line >=95%, Branch >=90% Critical paths: 100% Failure path coverage: >80%

### Next Steps

Read [Utility Implementations](#03-utility-implementations) for:

- Scope/Lazy/Registry utilities
- Hooks/Plugins extension mechanisms
- Testing standards (failure scenarios, performance checks)
- Completeness checks (ADR coverage, code stats)

## 03 Utility Implementations

- **Document Series**: 03 Implementation Guide (Part 3/5)
- **Previous**: [Dependency Injection System Implementation](#03-dependency-injection-system-implementation)
- **Next**: [Hooks and Plugin System](#03-hooks-and-plugin-system)
- **Reading Time**: 20 minutes

### Document Notes

This document is Part 3 of the 03 series and focuses on **supporting utilities**:

- **Scope**: scope manager (based on contextvars)
- **ContextBuilder**: scope binding helper for integration adapters
- **Lazy[T]**: lazy proxy (breaks cycles)
- **Registry**: dependency registry (versioning + progressive compilation)
- **Normalize**: canonicalization helpers (SSOT for string and path normalization)
- **PMap helpers**: shared persistent map helpers (SSOT for optional mapping -> pmap)

**Key ADRs applied**:

- ADR-005: Scope Lifecycle Abstraction
- ADR-013: Progressive Execution Plan Compilation
- B-3 decision: Lazy[T] as cycle-breaking solution

### Table of Contents

1. [scope/manager.py](#scopemanagerpy) - Scope management (ADR-005)
1. [runtime/lazy.py](#runtimelazypy) - Lazy[T] (B-3)
1. [registry/registry.py](#registryregistrypy) - registry (ADR-013)
1. [normalize/\*](#normalize) - canonicalization helpers (SSOT)
1. [collections/pmap.py](#collectionspmappy) - pmap conversion helper (SSOT)

### scope/manager.py

> **Section Goal**: Implement the Scope manager using contextvars to support nested scopes, lookup
> chains, and automatic cleanup for Request/Session isolation.

**ADR-005**: Scope manager

```python
from typing import Optional

from di_effect_compat import attrs
from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.state import _current_request_scope
from di_effect_core.scope.state import _current_session_scope

@attrs.frozen
class SessionToken:
    _state: "_SessionState" = attrs.field(alias="_state")

    @property
    def scope(self) -> ScopeContext:
        return self._state.scope

class ScopeManager:
    """Scope manager with version tracking and caches."""

    @staticmethod
    def current() -> Optional[ScopeContext]:
        return _current_request_scope.get()

    @staticmethod
    def current_session() -> Optional[ScopeContext]:
        state = _current_session_scope.get()
        if state is None:
            return None
        return state.scope
```

ContextBuilder (scope binding helper):

```python
from di_effect_core.scope.builder import ContextBuilder

builder = ContextBuilder(key="web.request", bindings={"tenant": tenant_id})
with builder.scope(context):
    handle_request(context)
```

### runtime/lazy.py

> **Section Goal**: Provide a Lazy[T] wrapper for deferred resolution and cycle breaking.

```python
from typing import Any
from typing import Callable
from typing import Generic
from typing import Optional

from di_effect_core.exceptions.contract import ContractError
from di_effect_core.keys.core import DepKey
from di_effect_core.types import T

class Lazy(Generic[T]):
    """Deferred dependency proxy."""

    def __init__(
        self,
        dep_key: DepKey,
        resolver: Callable[[], Any],
        *,
        is_async: bool = False,
    ) -> None: ...

    def get(self) -> T:
        if self._is_async:
            raise ContractError("Async Lazy requires await lazy.aget()")
        ...
```

### registry/registry.py

> **Section Goal**: Provide registry storage with version tracking and override control.

```python
from typing import Callable
from typing import Optional

from di_effect_core.keys.core import DepKey
from di_effect_core.registry.scope import Scope

class Registry:
    """Dependency registry with version tracking."""

    def __init__(self, *, map_backend_factory: Optional[object] = None) -> None: ...

    def register(
        self,
        dep_key: DepKey,
        factory: Callable,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> None: ...
```

### normalize/\*

> **Section Goal**: Centralize canonicalization helpers to eliminate duplicate normalization logic.

```python
from di_effect_core.normalize.sequence import normalize_choice
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.path import normalize_path
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str

name = normalize_non_empty_str("  Service  ", field="service", lower=True)
maybe = normalize_optional_str("  ", field="note")
tags = normalize_str_sequence(["  alpha ", "beta"], field="tags")
mode = normalize_choice("BATCH", field="mode", allowed=("batch", "stream"))
path = normalize_path(["data", "raw"], field="path")
```

### collections/pmap.py

> **Section Goal**: Provide a shared helper for optional mapping -> PMap conversion.

```python
from di_effect_core.collections.pmap import to_pmap

metadata = to_pmap({"owner": "data-platform"})
empty = to_pmap(None)
```

### Code Statistics

```text
Module Path Purpose
scope/ Scope management (contextvars, session tokens)
runtime/lazy.py Lazy[T] resolution helpers
registry/ Registry + versioning (ADR-013)
normalize/ Canonicalization helpers
collections/pmap.py Persistent map helpers
Line counts are tracked via `python -m scripts.checks.check_doc_metrics`.
```

### Test Coverage Requirements

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Tests["tests/"] --> Unit["unit/"]
  Unit --> Core["di_effect_core"]
  Core --> TestScope["test_scope.py"]
  Core --> TestLazy["test_lazy.py"]
  Core --> TestRegistry["test_registry.py"]
  Core --> TestScopeBld["test_scope_bld.py"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Tests,Unit,Core,TestScope,TestLazy,TestRegistry,TestScopeBld step
```

Note: `test_scope_bld.py` maps to `test_scope_builder.py`.

Coverage target: Line >=95%, Branch >=90%

### Next Steps

Read [Hooks and Plugin System](#03-hooks-and-plugin-system) for:

- Hooks/plugin system (Pluggy-based)
- OpenTelemetry integration plugin (extension-only)

## 03 Hooks and Plugin System

- **Document Series**: 03 Implementation Guide (Part 4/5)
- **Previous**: [Utility Implementations](#03-utility-implementations)
- **Next**: [Testing and Acceptance Standards](#03-testing-and-acceptance-standards)
- **Reading Time**: 25 minutes

### Document Notes

This document is Part 4 of the 03 series and focuses on **extension mechanisms**:

- **Hooks system**: Pluggy-based, event envelope + encoder hooks, sampler + fast-path
- **OpenTelemetry plugin**: event-driven observability integration (extension-only)

**Key ADRs applied**:

- ADR-011: Observability Strategy
- ADR-027: Hook Contracts and Event Taxonomy
- ADR-015: Optional OpenTelemetry Integration

### Table of Contents

1. [hooks.py](#hookspy) - hook system (ADR-027)
1. [plugins/opentelemetry.py](#pluginsopentelemetrypy---extension-only) - telemetry plugin
   (ADR-015, extension-only, di-effect-observability)

### hooks.py

> **Section Goal**: Implement the plugin hook system using Pluggy, define HookSpecs and HookManager,
> and support dependency resolution, Computation execution, and Scope lifecycle extension points.

**ADR-027**: Hook system (Pluggy-based, event envelope)

```python
"""Hooks - plugin hook system (ADR-027)."""

from typing import Any
import pluggy

from di_effect_core.events.envelope import EventEnvelope

## Hook markers
hookspec = pluggy.HookspecMarker("di_effect_core")
hookimpl = pluggy.HookimplMarker("di_effect_core")

class HookSpecs:
    """Hook specifications for extensions."""

    @hookspec
    def on_event(self, event: EventEnvelope):
        """Handle a standardized event envelope."""
        pass

    @hookspec
    def encode(self, obj: Any, obj_type: type):
        """Custom encoder used by serde.safe_encode."""
        pass
```

Continued (HookManager):

```python
import pluggy
from typing import Any, Callable, Optional
from di_effect_core.hooks.core import HookSpecs
from di_effect_core.events.envelope import EventEnvelope

class HookManager:
    """Hook manager.

    Usage:
        hooks = HookManager()
        hooks.register(MetricsPlugin())
        hooks.emit_event(dependency_event(...))
    """

    def __init__(
        self, sampler: Optional[Callable[[EventEnvelope], bool]] = None
    ) -> None:
        self.pm = pluggy.PluginManager("di_effect_core")
        self.pm.add_hookspecs(HookSpecs)
        self._sampler = sampler

    def register(self, plugin: Any) -> None:
        self.pm.register(plugin)
        try:
            if hasattr(plugin, "setup"):
                plugin.setup()
        except Exception:
            self.pm.unregister(plugin)

    def unregister(self, plugin: Any) -> None:
        try:
            if hasattr(plugin, "teardown"):
                plugin.teardown()
        finally:
            self.pm.unregister(plugin)

    def emit_event(self, event: EventEnvelope) -> None:
        if self._sampler is not None:
            try:
                if not self._sampler(event):
                    return
            except Exception:
                return
        self.call_hook("on_event", event=event)

    def call_hook(self, hook_name: str, **kwargs: Any) -> None:
        hook = getattr(self.pm.hook, hook_name, None)
        if hook is None:
            return
        for impl in hook.get_hookimpls():
            try:
                impl.function(**kwargs)
            except Exception:
                continue

    def call_hook_collect(self, hook_name: str, **kwargs: Any) -> list:
        hook = getattr(self.pm.hook, hook_name, None)
        if hook is None:
            return []
        results = []
        for impl in hook.get_hookimpls():
            try:
                result = impl.function(**kwargs)
            except Exception:
                continue
            if result is not None:
                results.append(result)
        return results

    def has_listeners(self) -> bool:
        if self._sampler is not None:
            return True
        try:
            return bool(self.pm.get_plugins())
        except Exception:
            return True

## Global HookManager (optional, for global hooks)
_global_hooks: Optional[HookManager] = None

def get_global_hooks() -> HookManager:
    """Get global HookManager."""
    global _global_hooks
    if _global_hooks is None:
        _global_hooks = HookManager()
    return _global_hooks
```

**Lifecycle + resilience**:

- `register()` validates plugin manifests and calls optional `setup()`; failures unregister the
  plugin.
- `unregister()` calls optional `teardown()` before removing the plugin.
- Hook handler exceptions are isolated per handler; one bad plugin does not block the rest.

**Event taxonomy (core emits)**:

- `di.resolve.start`, `di.resolve.end`, `di.resolve.error`
- `di.computation.start`, `di.computation.end`
- `di.plan.compile`, `di.plan.run` (includes plan_id + dependency counts)
- `di.scope.enter`, `di.scope.exit`
- `di.optional.resolve`

**Event context reuse**:

- When emitting related events, reuse a mutable context dict (via `event_context_map(...)` or by
  passing the same dict to `build_event`) so plugins can attach state across start/end/error flows.

**Plugin manifests**:

- Core helper: `di_effect_core.hooks.plugins.Manifest` + `manifest_schema_json()` for CI and
  tooling.
- Observability plugins can still expose `manifest()` returning `PluginManifest` (capabilities +
  event coverage).
- Contract helper: `di_effect_observability.contracts.assert_manifest(plugin)` (extension layer).

Example:

```python
from di_effect_core.hooks.plugins import Manifest

class MyPlugin:
    def manifest(self) -> Manifest:
        return Manifest(
            name="custom.plugin",
            plugin_type="observability",
            capabilities=("hooks.on_event",),
            events=("di.*",),
        )
```

**Serialization hook**:

- `serde.safe_encode()` calls `HookManager.call_hook_collect('encode', ...)`.
- The first non-None result wins; exceptions are swallowed.
- Use for custom JSON-safe encoding of domain objects.

**Performance note**:

- `Injector` uses `HookManager.has_listeners()` to short-circuit event emission on hot paths.

### plugins/opentelemetry.py - extension-only

> **Location**:
> `packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py` (extension
> package).
>
> **Section Goal**: Implement the OpenTelemetry plugin for distributed tracing (traces), metrics,
> slow dependency detection, and error tracking to support production observability (extension-only,
> di-effect-observability).
>
> **Note**: This plugin lives in the `di-effect-observability` extension package. Core does not
> depend on OpenTelemetry.

**ADR-015**: OpenTelemetry event-driven implementation

```python
"""OpenTelemetry Plugin (ADR-015: optional plugin)."""

from typing import Any

from di_effect_core.hooks.core import hookimpl

class OpenTelemetryPlugin:
    """OpenTelemetry integration plugin.

    Features:
    - Distributed tracing (Traces)
    - Performance metrics (Metrics)
    - Slow dependency detection
    - Error tracking

    ADR-015: Optional plugin, does not affect core runtime.

    Usage:
        from di_effect_core.hooks.core import get_global_hooks
        from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

        plugin = OpenTelemetryPlugin(service_name='my-service', slow_threshold_ms=100)
        get_global_hooks().register(plugin)
    """

    def __init__(
        self,
        service_name: str = "di-effect-core",
        slow_threshold_ms: float = 100.0,
        enabled: bool = True,
    ) -> None:
        self.service_name = service_name
        self.slow_threshold_ms = slow_threshold_ms
        self.enabled = enabled
        self._handlers = {
            "di.resolve.start": self._handle_resolve_start,
            "di.resolve.end": self._handle_resolve_end,
            "di.resolve.error": self._handle_resolve_error,
            "di.computation.start": self._handle_computation_start,
            "di.computation.end": self._handle_computation_end,
            "di.scope.enter": self._handle_scope_enter,
            "di.scope.exit": self._handle_scope_exit,
        }

    @hookimpl
    def on_event(self, event) -> Any:
        if not self.enabled:
            return
        handler = self._handlers.get(event.name)
        if handler is not None:
            handler(event)
```

Usage:

```python
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

hooks = get_global_hooks()
hooks.register(OpenTelemetryPlugin(service_name="my-service", slow_threshold_ms=100))
```

**Notes**:

- Implemented in `di-effect-observability` and loaded only when optional OpenTelemetry deps are
  present.
- Handles events by name; see
  `packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py` for full
  mapping.

### Code Statistics

```text
Module Path Purpose
hooks/core.py Hook system (Pluggy)
hooks/plugins.py Plugin helpers
packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py OpenTelemetry integration (extension-only)
Line counts are tracked via `python -m scripts.checks.check_doc_metrics`.
```

### Test Coverage Requirements

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Tests["tests/"] --> Unit["unit/"]
  Unit --> Core["di_effect_core"]
  Core --> TestHooks["test_hooks.py"]
  Core --> TestPlugins["test_plugins.py"]
  Unit --> Obs["di_effect_obs"]
  Obs --> TestOtel["test_otel.py"]
  Obs --> TestMetrics["test_metrics.py"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Tests,Unit,Core,TestHooks,TestPlugins,Obs,TestOtel,TestMetrics step
```

Note: `di_effect_obs` maps to `di_effect_observability`; `test_otel.py` maps to
`test_opentelemetry.py`.

Coverage target: Line >=95%, Branch >=90% Critical paths: 100% Failure path coverage: >80%

### Next Steps

Read [Testing and Acceptance Standards](#03-testing-and-acceptance-standards) for:

- Failure scenario testing (P1-5)
- Performance checks (P1-6)
- Completeness checks (ADR coverage, code stats)

## 03 Testing and Acceptance Standards

- **Document Series**: 03 Implementation Guide (Part 5/5)
- **Previous**: [Hooks and Plugin System](#03-hooks-and-plugin-system)
- **Next**: [Compilation Optimization and Caching](04_LIFECYCLE_AND_DIAGNOSTICS.md#04-compilation-optimization-and-caching)
- **Reading Time**: 30 minutes

### Document Notes

This document is the final part of the 03 series and focuses on **testing and quality assurance**:

- **Failure scenario testing**: P1-5 priority, covering factory exceptions, concurrent failures, and
  async cancellations
- **Completeness checks**: ADR coverage, code statistics, type checking

### Table of Contents

1. [Test suite overview](#test-suite-overview)
1. [P1-5: failure scenario tests](#failure-scenario-tests-p1-5)
1. [Completeness checks](#completeness-checks)

### Test suite overview

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Tests["tests/"]
  Tests --> Unit["unit/"]
  Unit --> UnitCore["di_effect_core"]
  Tests --> Integration["integration/"]
  Integration --> IntCore["di_effect_core"]
  Tests --> Property["property/"]
  Property --> PropCore["di_effect_core"]
```

Coverage targets: Line >=95%, Branch >=90% Critical paths: 100% Failure path coverage: >80% (P1-5
requirement)

**App-layer note**: Use a shared `build_test_injector()` harness pack with explicit overrides to
keep tests small and deterministic (see guides/usage/03_ENTERPRISE_POSITIONING.md Section 9 and
guides/usage/01_CODE_EXAMPLES.md Section 11).

**Injector state note**: There is no implicit global injector. Use a fresh Injector per test (or a
fixture-scoped injector) to avoid cross-test leakage.

### Failure Scenario Tests (P1-5)

- **Problem**: The original design only covered success paths, not failures.
- **Priority**: P1 - important (production stability)
- **Effort**: 3 days

#### test_factory_failures.py

**Goal**: Validate behavior when factories raise exceptions.

```python
from typing import Any
import pytest

from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

def test_factory_exception_during_singleton_creation() -> Any:
    """When a singleton factory raises, it should:
    1. Not cache the exception instance
    2. Retry on next call
    3. Propagate the exception to the caller
    """
    injector = Injector()
    call_count = {"count": 0}

    def failing_factory() -> Any:
        call_count["count"] += 1
        if call_count["count"] == 1:
            raise ValueError("First call fails")
        return "Success"

    injector.register(str, failing_factory, scope=Scope.SINGLETON)

    # First call should raise
    with pytest.raises(ValueError, match="First call fails"):
        injector.resolve(str)

    # Second call should retry and succeed
    result = injector.resolve(str)
    assert result == "Success"
    assert call_count["count"] == 2  # verify retry

def test_transient_factory_exception_propagation() -> Any:
    """Transient factory exceptions should propagate directly."""
    injector = Injector()

    def failing_factory() -> Any:
        raise RuntimeError("Always fails")

    injector.register(str, failing_factory, scope=Scope.TRANSIENT)

    # Every call should raise
    with pytest.raises(RuntimeError, match="Always fails"):
        injector.resolve(str)

    with pytest.raises(RuntimeError, match="Always fails"):
        injector.resolve(str)

def test_dependency_chain_failure_propagation() -> Any:
    """Missing dependency in a chain should surface with full path."""
    injector = Injector()

    class A:
        pass

    @injector.register
    class B:
        def __init__(self, a: Inject[A]) -> None:
            self.a = a

    @injector.register
    class C:
        def __init__(self, b: Inject[B]) -> None:
            self.b = b

    # Resolving C should show full dependency path: C -> B -> A (missing)
    with pytest.raises(DependencyNotFoundError) as exc_info:
        injector.resolve(C)

    assert "C -> B -> A" in str(exc_info.value)
```

#### test_concurrent_failures.py

**Goal**: Validate thread behavior when concurrent resolves fail.

```python
from typing import Any
import threading
import time

import pytest

from di_effect_core.injector.threading import ThreadSafeInjector
from di_effect_core.registry.scope import Scope

def test_concurrent_resolve_with_one_failure() -> Any:
    """One thread failure should not affect other threads in singleton creation."""
    injector = ThreadSafeInjector()
    barrier = threading.Barrier(10)  # 10 threads sync
    results = {}
    errors = {}
    lock = threading.Lock()

    def slow_factory() -> Any:
        barrier.wait()  # start together
        time.sleep(0.01)
        # Only thread 1 fails
        if threading.current_thread().name == "Thread-1":
            raise ValueError("Thread-1 fails")
        return "Success"

    injector.register(str, slow_factory, scope=Scope.SINGLETON)

    def resolve_in_thread() -> Any:
        thread_name = threading.current_thread().name
        try:
            value = injector.resolve(str)
            with lock:
                results[thread_name] = value
        except ValueError as exc:
            with lock:
                errors[thread_name] = exc

    threads = [
        threading.Thread(target=resolve_in_thread, name=f"Thread-{i}")
        for i in range(1, 11)
    ]

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Verify results
    assert len(errors) >= 1  # Thread-1 should fail
    assert len(results) >= 9  # others succeed
    assert all(v == "Success" for v in results.values())

def test_thread_safe_injector_exception_cleanup() -> Any:
    """ThreadSafeInjector should release locks after exceptions."""
    injector = ThreadSafeInjector()

    def failing_factory() -> Any:
        raise RuntimeError("Factory fails")

    injector.register(str, failing_factory, scope=Scope.SINGLETON)

    # First call fails
    with pytest.raises(RuntimeError):
        injector.resolve(str)

    # Verify lock released: second call should not deadlock
    start = time.time()
    with pytest.raises(RuntimeError):
        injector.resolve(str)
    duration = time.time() - start

    assert duration < 0.1, "Lock should be released immediately"
```

#### test_async_cancellation.py

**Goal**: Validate cleanup when AsyncInjector cancellation occurs.

```python
from typing import Any
import asyncio

import pytest

from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.keys.core import NameKey
from di_effect_core.registry.scope import Scope

def create_task_compat(coro):
    if hasattr(asyncio, "create_task"):
        return asyncio.create_task(coro)
    return asyncio.ensure_future(coro)

@pytest.mark.asyncio
async def test_async_cancellation_cleanup() -> Any:
    """Cancelling async resolve should clean up pending tasks."""
    async_injector = AsyncInjector()
    cleanup_called = []

    async def slow_factory() -> Any:
        try:
            await asyncio.sleep(10)  # long sleep
            return "Never reached"
        finally:
            cleanup_called.append(True)

    async_injector.register(str, slow_factory, scope=Scope.SINGLETON)

    # Start resolve and cancel
    task = create_task_compat(async_injector.resolve(str))
    await asyncio.sleep(0.01)  # let factory start
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task

    # Verify cleanup
    await asyncio.sleep(0.1)  # wait for finally
    assert cleanup_called, "Factory cleanup should be called"

@pytest.mark.asyncio
async def test_async_partial_failure_rollback() -> Any:
    """Partial failures in async concurrent resolution should roll back created instances."""
    async_injector = AsyncInjector()
    created_instances = []
    destroyed_instances = []

    class Resource:
        def __init__(self, name: Any) -> None:
            self.name = name
            created_instances.append(name)

        async def __aenter__(self) -> Any:
            return self

        async def __aexit__(self, *args: Any) -> Any:
            destroyed_instances.append(self.name)

    async def resource_a_factory() -> Any:
        return Resource("A")

    async def resource_b_factory() -> Any:
        await asyncio.sleep(0.01)
        raise ValueError("B failed")

    async def resource_c_factory() -> Any:
        return Resource("C")

    resource_a = NameKey("resource.A")
    resource_b = NameKey("resource.B")
    resource_c = NameKey("resource.C")

    async_injector.register(resource_a, resource_a_factory)
    async_injector.register(resource_b, resource_b_factory)
    async_injector.register(resource_c, resource_c_factory)

    # Concurrent resolve should fail
    with pytest.raises(ValueError, match="B failed"):
        await asyncio.gather(
            async_injector.resolve(resource_a),
            async_injector.resolve(resource_b),
            async_injector.resolve(resource_c),
        )

    # Verify rollback: created resources should be cleaned up
    await asyncio.sleep(0.1)
    assert created_instances
    assert destroyed_instances, "Created resources should be cleaned up"
```

#### Acceptance criteria

**P1-5 completion**:

- 3 test files implemented (around 25 test cases)
- Failure path coverage >80%
- All negative tests pass
- Documentation updated

### Completeness checks

#### ADR implementation checklist

| ADR | Decision                      | Location                                                                                              |
| --- | ----------------------------- | ----------------------------------------------------------------------------------------------------- |
| 001 | Immutability                  | di_effect_compat.attrs.frozen + collections/pmap.py (result/, graph/)                                 |
| 002 | Five-layer architecture       | result/ + runtime/effect.py + computation/core.py + registry/ + injector/                             |
| 004 | Injector.run() returns Result | injector/core.py                                                                                      |
| 005 | Scope abstraction             | scope/manager.py + scope/state.py                                                                     |
| 007 | Exception system              | exceptions/ (base.py + subclasses)                                                                    |
| 008 | Backports integration         | computation/core.py, injector/asyncio.py                                                              |
| 010 | AsyncInjector                 | injector/asyncio.py (asyncio.gather)                                                                  |
| 012 | ThreadSafeInjector            | injector/threading.py (Scope writes locked)                                                           |
| 013 | Progressive compilation       | compiler/core.py + injector/plan_ops                                                                  |
| 015 | OpenTelemetry plugin          | hooks/core.py + packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py |
| 018 | Graph export + visualization  | graph/core.py (Mermaid/JSON/stats)                                                                    |
| 023 | Result type definition        | result/base.py                                                                                        |
| B-3 | Lazy[T] cycle breaking        | runtime/lazy.py (lazy-object-proxy)                                                                   |

#### Code statistics

```text
Module Path Purpose
exceptions/ Error taxonomy + context
result/ Result base + combinators
runtime/effect.py Effect composition
computation/core.py Computation metadata
graph/ Graph analysis + export
registry/ Registry + versioning
injector/ Core injector + thread/async variants
scope/ Scope manager + helpers
runtime/lazy.py Lazy[T] resolution
hooks/ Hook system (Pluggy)
packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py OpenTelemetry integration (extension-only)
Line counts are tracked via `python -m scripts.checks.check_doc_metrics`.
```

#### Type checking

```bash
RUN-90
## Expected: 0 errors
```

### Next Steps

Read [Compilation Optimization and Caching](04_LIFECYCLE_AND_DIAGNOSTICS.md#04-compilation-optimization-and-caching) for:

- Progressive compilation (ADR-013)
- Global cache (ADR-016)
- Constructor injection (ADR-006)
- Lazy[T] cycle handling
- Lifecycle protocols (****post_init****, ****pre_destroy****)
- Detailed error diagnostics

## 03 Core Type Implementation Appendix

- **Document Series**: 03 Implementation Guide (Appendix)
- **Parent**: [Core Type Implementation](#03-core-type-implementation)

### result/base.py

> **Section Goal**: Implement the type-safe Result[E, T] base type and shared combinators. The
> Success/Failure outcomes live in `result/outcomes.py`.

**Result[E, T] monad** - type-safe error handling

```python
"""Result base type and core combinators."""

from typing import ClassVar
from typing import Generic
from typing import List
from typing import Optional
from typing import Set
from typing import TypeVar

from di_effect_compat import attrs
from di_effect_core.collections.pmap import PMap
from di_effect_core.collections.pmap import pmap
from di_effect_core.types import E
from di_effect_core.types import T

E2 = TypeVar("E2", bound=Exception)
U = TypeVar("U")

class UnwrapError(RuntimeError):
    """Raised when unwrapping a Failure."""

    def __init__(self, result: "Result", message: Optional[str] = None) -> None:
        self.result = result
        detail = message or "Attempted to unwrap Failure"
        super().__init__(f"{detail}: {result}")

@attrs.frozen
class Result(Generic[E, T]):
    """Result base type with tracing and audit metadata."""

    _sealed: ClassVar[bool] = False
    tracing_context: PMap[str, object] = attrs.field(
        factory=pmap, converter=pmap, kw_only=True
    )
    audit_metadata: PMap[str, object] = attrs.field(
        factory=pmap, converter=pmap, kw_only=True
    )

    def is_success(self) -> bool:
        success_type, _ = _resolve_outcomes()
        return isinstance(self, success_type)

    def is_failure(self) -> bool:
        _, failure_type = _resolve_outcomes()
        return isinstance(self, failure_type)

    @property
    def error_chain(self) -> List[Exception]:
        """Return a list of chained exceptions for failures."""
        _, failure_type = _resolve_outcomes()
        if not isinstance(self, failure_type):
            return []
        error = self.error
        if not isinstance(error, Exception):
            return []
        chain: List[Exception] = []
        seen: Set[int] = set()
        current: Optional[Exception] = error
        while current is not None and id(current) not in seen:
            chain.append(current)
            seen.add(id(current))
            current = current.__cause__ or current.__context__
        return chain
```

### computation/core.py

> **Section Goal**: Implement Computation[R, E, T] (Layer 2), combine Effect and dependency
> analysis, extract dependencies via inspect.signature, and apply ADR-008 caching optimization.

**Computation** - policy wrapper over Effect (Layer 2)

```python
"""Computation type with dependency metadata."""

from typing import Any
from typing import Callable
from typing import Dict
from typing import Generic
from typing import Optional
from typing import Tuple

from di_effect_compat import attrs
from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import map_backend
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E
from di_effect_core.types import R
from di_effect_core.types import T

@attrs.frozen(slots=False)
class Computation(Generic[R, E, T]):
    """Computation wraps a function with dependency metadata."""

    _fn: Callable[..., Result[E, T]]
    effect: Effect[R, E, T]
    metadata: MapBackend = attrs.field(factory=map_backend)
    policies: Tuple[Any, ...] = ()
    hooks: Tuple[Any, ...] = ()
    dep: MapBackend = attrs.field(init=False, repr=False)

    @classmethod
    def from_function(
        cls,
        fn: Callable[..., Result[E, T]],
        *,
        strict: Any = True,
        diagnostics_level: str = "summary",
        map_backend_selection: Optional[Any] = None,
    ) -> "Computation[Dict[str, Any], E, T]": ...
```

**Marker validation modes**:

- `strict=True` (default) raises `ContractError` on missing/invalid markers.
- `strict='warn'` emits `RuntimeWarning` and returns a `ValidationReport`.
- `strict=False` disables marker validation (no warnings/errors).
- `marker_coverage()` returns `{total, marked, missing, unmarked, coverage}` diagnostics.

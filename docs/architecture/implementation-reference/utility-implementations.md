# Utility Implementations

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Implementation Reference](../implementation-reference.md)
- **Back**: [Implementation Reference](../implementation-reference.md)
- **Document Series**: 03 Implementation Guide (Part 3/5)
- **Previous**: [Dependency Injection System Implementation](dependency-injection-system-implementation.md)
- **Next**: [Hooks and Plugin System](hooks-and-plugin-system.md)
- **Reading Time**: 20 minutes

## Document Notes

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

______________________________________________________________________

## Table of Contents

1. [scope/manager.py](#scopemanagerpy) - Scope management (ADR-005)
1. [runtime/lazy.py](#runtimelazypy) - Lazy[T] (B-3)
1. [registry/registry.py](#registryregistrypy) - registry (ADR-013)
1. [normalize/\*](#normalize) - canonicalization helpers (SSOT)
1. [collections/pmap.py](#collectionspmappy) - pmap conversion helper (SSOT)

______________________________________________________________________

## scope/manager.py

> **Section Goal**: Implement the Scope manager using contextvars to support nested scopes, lookup
> chains, and automatic cleanup for Request/Session isolation.

**ADR-005**: Scope manager

```python
from typing import Optional

import di_effect_compat.attrs as attrs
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

______________________________________________________________________

## runtime/lazy.py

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

______________________________________________________________________

## registry/registry.py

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

______________________________________________________________________

## normalize/\*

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

______________________________________________________________________

## collections/pmap.py

> **Section Goal**: Provide a shared helper for optional mapping -> PMap conversion.

```python
from di_effect_core.collections.pmap import pmap

metadata = pmap({"owner": "data-platform"})
empty = pmap(None)
```

______________________________________________________________________

## Code Statistics

Key module entrypoints:

- [`runtime/lazy.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/lazy.py)
- [`collections/pmap.py`](../../../packages/di-effect-core/src/di_effect_core/collections/pmap.py)

```text
Module Path Purpose
scope/ Scope management (contextvars, session tokens)
runtime/lazy.py Lazy[T] resolution helpers
registry/ Registry + versioning (ADR-013)
normalize/ Canonicalization helpers
collections/pmap.py Persistent map helpers
Line counts are tracked via `python -m scripts.checks.check_doc_metrics`.
```

______________________________________________________________________

## Test Coverage Requirements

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

______________________________________________________________________

## Next Steps

Read [Hooks and Plugin System](hooks-and-plugin-system.md) for:

- Hooks/plugin system (Pluggy-based)
- OpenTelemetry integration plugin (extension-only)

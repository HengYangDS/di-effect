# 03.03 - Utility Implementations

- **Document Series**: 03 Implementation Guide (Part 3/5)
- **Previous**: [../03/02_DI_SYSTEM.md](../03/02_DI_SYSTEM.md)
- **Next**: [../03/04_HOOKS_PLUGINS.md](../03/04_HOOKS_PLUGINS.md)
- **Reading Time**: 20 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-19
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Document Notes

This document is Part 3 of the 03 series and focuses on **supporting utilities**:

- **Scope**: scope manager (based on contextvars)
- **ContextBuilder**: scope binding helper for integration adapters
- **Lazy[T]**: lazy proxy (breaks cycles)
- **Registry**: dependency registry (versioning + progressive compilation)
- **Normalize**: canonicalization helpers (SSOT for string and path normalization)
- **PMap utils**: shared pyrsistent conversion helper (SSOT for optional mapping -> pmap)

**Key ADRs applied**:

- ADR-005: Scope Lifecycle Abstraction
- ADR-013: Progressive Execution Plan Compilation
- B-3 decision: Lazy[T] as cycle-breaking solution

______________________________________________________________________

## Table of Contents

1. [scope.py](#1-scopepy) - Scope management (ADR-005)
1. [lazy.py](#2-lazypy) - Lazy[T] (B-3)
1. [registry.py](#3-registrypy) - registry (ADR-013)
1. [normalize.py](#4-normalizepy) - canonicalization helpers (SSOT)
1. [pmap_utils.py](#5-pmap_utilspy) - pmap conversion helper (SSOT)

______________________________________________________________________

## 1. scope.py

> **Section Goal**: Implement the Scope manager using contextvars to support nested scopes, lookup chains, and automatic cleanup for Request/Session isolation.

**ADR-005**: Scope manager

```python
"""Scope - scope management (ADR-005)."""
from typing import Type, Any, Optional
from di_effect_compat.attrs import frozen, field, evolve
from di_effect_compat.map_backend import MapBackend, map_backend

@frozen(slots=True)
class ScopeContext:
    """Scope context (Request/Session level).

    Uses MapBackend for copy-on-write with lock-free reads.
    """
    _instances: MapBackend = field(factory=map_backend)
    _parent: Optional['ScopeContext'] = None

    def get(self, dep_type: Type) -> Optional[Any]:
        """Get instance."""
        if dep_type in self._instances:
            return self._instances[dep_type]
        if self._parent:
            return self._parent.get(dep_type)
        return None

    def set(self, dep_type: Type, instance: Any) -> 'ScopeContext':
        """Return a new ScopeContext (CoW)."""
        return evolve(self, _instances=self._instances.set(dep_type, instance))

```

Continued (ScopeManager):

```python
import contextvars
from contextlib import contextmanager
from typing import Any, Optional

from di_effect_compat import attrs
from di_effect_core.exceptions.contract import ContractError

class ScopeContext:
    def __init__(self, _parent: Optional['ScopeContext'] = None) -> None:
        self._instances: dict = {}
        self._parent = _parent

    def get(self, dep_type: Any) -> Optional[Any]:
        if dep_type in self._instances:
            return self._instances[dep_type]
        if self._parent is not None:
            return self._parent.get(dep_type)
        return None

    def set(self, dep_type: Any, instance: Any) -> 'ScopeContext':
        self._instances[dep_type] = instance
        return self

@attrs.frozen
class SessionToken:
    _state: '_SessionState' = attrs.field(alias='_state')

    @property
    def scope(self) -> ScopeContext:
        return self._state.scope

@attrs.mutable
class _SessionState:
    scope: ScopeContext

_current_request_scope: contextvars.ContextVar[Optional[ScopeContext]] = contextvars.ContextVar(
    'request_scope', default=None
)
_current_session_scope: contextvars.ContextVar[Optional[_SessionState]] = contextvars.ContextVar(
    'session_scope', default=None
)

class ScopeManager:
    """Scope manager."""

    def __init__(self, version_id: int) -> None:
        self._version_id = version_id

    def assert_version(self, version_id: int) -> None:
        if version_id != self._version_id:
            raise ContractError('Scope version mismatch')

    def current(self) -> Optional[ScopeContext]:
        return _current_request_scope.get()

    def current_session(self) -> Optional[ScopeContext]:
        state = _current_session_scope.get()
        return state.scope if state is not None else None

    @contextmanager
    def enter_scope(self, **bindings: Any) -> Any:
        parent = _current_request_scope.get()
        scope_context = ScopeContext(_parent=parent)
        for key, value in bindings.items():
            scope_context = scope_context.set(key, value)
        token = _current_request_scope.set(scope_context)
        try:
            yield scope_context
        finally:
            _current_request_scope.reset(token)

    def new_session(self, **bindings: Any) -> SessionToken:
        parent_state = _current_session_scope.get()
        parent_scope = parent_state.scope if parent_state is not None else None
        scope_context = ScopeContext(_parent=parent_scope)
        for key, value in bindings.items():
            scope_context = scope_context.set(key, value)
        return SessionToken(_SessionState(scope=scope_context))

    @contextmanager
    def bind_session(self, token: SessionToken) -> Any:
        token_var = _current_session_scope.set(token._state)
        try:
            yield token._state.scope
        finally:
            _current_session_scope.reset(token_var)

    @contextmanager
    def enter_session_scope(self, **bindings: Any) -> Any:
        token = self.new_session(**bindings)
        with self.bind_session(token) as scope_context:
            try:
                yield scope_context
            finally:
                self.clear_session(token)

    def clear_session(self, token: Optional[SessionToken] = None) -> None:
        state = token._state if token is not None else _current_session_scope.get()
        if state is None:
            return
        state.scope = ScopeContext()
```

ContextBuilder (scope binding helper):

```python
from di_effect_core.scope.builder import ContextBuilder

builder = ContextBuilder(key='web.request', bindings={'tenant': tenant_id})
with builder.scope(context):
    handle_request(context)

wrapped = builder.wrap(handler, context_factory=lambda req: RequestContext(request_id=req.id))
```

Convenience helper (avoids duplicate `ContextBuilder(..., bindings=bindings or {})`):

```python
from di_effect_core.scope.builder import context_builder

builder = context_builder('web.request', bindings={'tenant': tenant_id})
```

______________________________________________________________________

## 2. lazy.py

> **Section Goal**: Implement Lazy[T] proxy using lazy-object-proxy to break cycles and support explicit get() and transparent attribute access.

**B-3 decision**: Lazy[T] for delayed resolution and cycle breaking

```python
"""Lazy[T] - lazy dependency resolution (B-3: cycle breaking)."""
from typing import Generic, Type, Callable, Optional, Any
from lazy_object_proxy import Proxy # required dependency

from di_effect_core.markers.injection import Inject
from di_effect_core.types import T

class Lazy(Generic[T]):
    """Lazy dependency resolution.

    Usage (break cycles):
    class A:
        def __init__(self, b: Lazy[Inject[B]]) -> None:
            self.b = b # do not resolve immediately

    class B:
        def __init__(self, a: Inject[A]) -> None:
            self.a = a

    # Resolve only when needed
    a.b.get().do_something()

    Implementation:
    Uses lazy-object-proxy Proxy to delegate all method calls.
    """

    def __init__(self, dep_type: Type[T], resolver: Callable[[], T]) -> None:
        """
        Args:
        dep_type: dependency type
        resolver: resolver function (usually injector.resolve)
        """
        self._dep_type = dep_type
        self._resolver = resolver
        self._instance: Optional[T] = None
        self._proxy: Optional[Proxy] = None

    def get(self) -> T:
        """Explicitly get instance."""
        if self._instance is None:
            self._instance = self._resolver()
        return self._instance

    def __getattr__(self, name: str) -> Any:
        """Transparent attribute access.

        Example:
        lazy_db.query('SELECT 1') # resolves automatically
        """
        if self._proxy is None:
            self._proxy = Proxy(self.get)
        return getattr(self._proxy, name)

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        """Support callables."""
        return self.get()(*args, **kwargs)

    def __repr__(self) -> Any:
        if self._instance is None:
            return f"Lazy[{self._dep_type.__name__}](unresolved)"
        return f"Lazy[{self._dep_type.__name__}]({self._instance!r})"

def make_lazy(dep_type: Type[T], injector) -> Lazy[T]:
    """Factory function: create Lazy instance.

    Usage in Injector:
    if param_type is Lazy[Inject[SomeType]]:
        return make_lazy(SomeType, self)
    """
    return Lazy(dep_type, lambda: injector.resolve(dep_type))
```

______________________________________________________________________

## 3. registry.py

> **Section Goal**: Implement the dependency registry with ADR-013 versioning, support type-safe registration, override checks, version tracking, and snapshots for progressive compilation invalidation.

**ADR-013**: versioning + progressive compilation

```python
"""Registry - dependency registry + versioning (ADR-013)."""
from typing import Type, Callable, Optional, Any
from di_effect_compat.attrs import frozen
import threading
from di_effect_compat.map_backend import MapBackend, map_backend

from di_effect_core.registry.scope import Scope # ADR-005 SSOT: scope.py
from di_effect_core.types import T

@frozen(slots=True)
class Registration:
    """Dependency registration info (immutable)."""
    factory: Callable
    scope: Scope
    version: int

class Registry:
    """Dependency registry.

    Features:
    - Type-safe registration
    - Version tracking (ADR-013)
    - Override checks
    - Thread safety (P0-3 fix: use RLock for atomic version updates)
    - Freeze support to prevent mutation after bootstrap
    """

    def __init__(self) -> None:
        self._entries: MapBackend = map_backend()
        self._global_version = 0 # global version
        self._lock = threading.RLock() # P0-3 fix: protect version update and registration

    def register(
        self,
        dep_type: Type[T],
        factory: Callable[[], T],
        scope: Scope = Scope.SINGLETON,
        override: bool = False
    ):
        """Register dependency.

        Args:
            dep_type: dependency type
            factory: factory function
            scope: scope
            override: whether to override existing registration
        """
        with self._lock:
            if dep_type in self._entries and not override:
                raise ValueError(
                    f"{dep_type.__name__} already registered. "
                    f"Use override=True to replace."
                )

            registration = Registration(
                factory=factory,
                scope=scope,
                version=self._global_version,
            )
            self._entries = self._entries.set(dep_type, registration)

            # P0-3 fix: increment version last to ensure atomicity
            self._global_version += 1

    def get(self, dep_type: Type[T]) -> Optional[Registration]:
        """Get registration."""
        return self._entries.get(dep_type)

    def has(self, dep_type: Type) -> bool:
        """Check if dependency registered."""
        return dep_type in self._entries

    def unregister(self, dep_type: Type) -> Any:
        """Unregister dependency (P0-3 fix: atomic)."""
        with self._lock:
            if dep_type in self._entries:
                self._entries = self._entries.delete(dep_type)
                self._global_version += 1

    def get_global_version(self) -> int:
        """Get global version (ADR-013)."""
        with self._lock:
            return self._global_version

    def snapshot_versions(self) -> dict:
        """Snapshot all dependency versions (ADR-013)."""
        with self._lock:
            return {
                dep_type: reg.version
                for dep_type, reg in self._entries.items()
            }

    def all_types(self) -> list:
        """Get all registered types."""
        return [dep_type for dep_type, _ in self._entries.items()]

```

**Freeze support**:

- `Registry.freeze()` prevents further mutation (register/alias/unregister raise `ContractError`).
- Use after bootstrap to keep the registry stable while allowing reads/resolve.

**RegistryBuilder**:

- Fluent builder for composing a registry before freezing or handing to an injector.

```python
from di_effect_core.registry.registry import RegistryBuilder
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey

builder = RegistryBuilder()
builder.register(TypeKey(Service), lambda: Service())
builder.alias(NameKey('service'), TypeKey(Service))
registry = builder.freeze()  # returns frozen Registry
```

______________________________________________________________________

## 4. normalize.py

> **Section Goal**: Centralize canonicalization helpers to eliminate duplicate normalization logic.

```python
"""normalize.py - canonicalization utilities (SSOT)."""
from di_effect_core.normalize.sequence import normalize_choice
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_core.normalize.path import normalize_path
from di_effect_core.normalize.sequence import normalize_str_sequence

name = normalize_non_empty_str('  Service  ', field='service', lower=True)
maybe = normalize_optional_str('  ', field='note')
tags = normalize_str_sequence(['  alpha ', 'beta'], field='tags')
mode = normalize_choice('BATCH', field='mode', allowed=('batch', 'stream'))
path = normalize_path(['data', 'raw'], field='Path')
```

______________________________________________________________________

## 5. pmap_utils.py

> **Section Goal**: Provide a single shared helper for optional mapping -> PMap conversion to avoid duplicate `_to_pmap` utilities across core and extensions.

```python
"""pmap_utils.py - pyrsistent conversion helpers (SSOT)."""
from di_effect_core.collections.pmap import to_pmap

metadata = to_pmap({'owner': 'data-platform'})
empty = to_pmap(None)
```

______________________________________________________________________

## Code Statistics

```text
Module Lines Purpose
______________________________________________________________________
scope.py ~100 Scope management (contextvars)
lazy.py ~70 Lazy[T] resolution
registry.py ~130 Registry + versioning (ADR-013)
normalize.py ~40 Canonicalization helpers
pmap_utils.py ~20 PMap conversion helper
______________________________________________________________________
Total ~360 Utility implementations (5 modules)
```

______________________________________________________________________

## Test Coverage Requirements

```text
tests/di_effect_core/unit/
|-- test_scope.py # nested scopes, contextvars, cleanup
|-- test_lazy.py # lazy resolution, cycle breaking, proxy
+-- test_registry.py # versioning, override checks, snapshots

tests/di_effect_core/advanced/
+-- test_circular_dependencies.py # Lazy breaks cycles

Coverage target: Line >=95%, Branch >=90%
```

______________________________________________________________________

## Next Steps

Read [../03/04_HOOKS_PLUGINS.md](../03/04_HOOKS_PLUGINS.md) for:

- Hooks/plugin system (Pluggy-based)
- OpenTelemetry integration plugin (extension-only)

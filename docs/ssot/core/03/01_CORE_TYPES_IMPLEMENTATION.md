# 03.01 - Core Type Implementation

- **Document Series**: 03 Implementation Guide (Part 1/5)
- **Previous**: [../02/02_ADVANCED_TYPES.md](../02/02_ADVANCED_TYPES.md)
- **Next**: [../03/02_DI_SYSTEM.md](../03/02_DI_SYSTEM.md)
- **Reading Time**: 25 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-20
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## Document Notes

This document is Part 1 of the 03 series and focuses on **core type system** implementation:

- **Effect Monad**: pure composition abstraction (ctx + Result, Layer 1)
- **Result Monad**: type-safe error handling
- **Computation**: policy wrapper over Effect for dependency analysis (Layer 2)
- **DiagnosticsReport**: structured diagnostics payload for errors and validation
- **Validation**: ValidationIssue/ValidationReport for marker checks
- **Exception hierarchy**: unified error system (shared Error base class)

**Other parts**:
- [../03/02_DI_SYSTEM.md](../03/02_DI_SYSTEM.md) - dependency injection system implementation
- [../03/03_UTILITIES.md](../03/03_UTILITIES.md) - utilities and testing standards

**Key ADRs applied**:
- ADR-001: Core Data Structure Immutability
- ADR-002: Five-Layer Effect Architecture
- ADR-007: Framework Exceptions Taxonomy
- ADR-008: Backports Integration

---

## Table of Contents

1. [Module structure](#1-module-structure)
2. [exceptions.py](#2-exceptionspy) - exception system (ADR-007)
3. [result/core.py](#3-resultcorepy) - Result[E, T] monad
4. [effect.py](#4-effectpy) - Effect[R, E, T] monad (Layer 1)
5. [computation.py](#5-computationpy) - Computation[R, E, T] (Layer 2)
6. [diagnostics.py](#6-diagnosticspy) - DiagnosticsReport payloads
7. [validation.py](#7-validationpy) - ValidationIssue/ValidationReport

---

## 1. Module structure

> **Section Goal**: Show where core type modules sit in the DI + Effect framework, clarify responsibilities, estimated LOC, and dependencies.

```text
src/di_effect_core/
|-- __init__.py # public API exports
|-- types.py # TypeVar registry (ADR-009)
|-- exceptions.py # ADR-007: Error base (~120 lines)
|-- result/
| |-- __init__.py
| |-- core.py # Result[E, T] monad (~90 lines)
| |-- safe.py # Safe boundary (~60 lines)
| +-- logging.py # to_log_dict (delegates to serde.safe_encode)
|-- serde.py # ADR-026: safe_encode + SafeJSONEncoder
|-- effect.py # Layer 1: Effect[R, E, T] (~50 lines)
|-- computation.py # Layer 2: Computation[R, E, T] (~100 lines)
|-- diagnostics.py # DiagnosticsReport (structured diagnostics payload)
|-- validation.py # ValidationIssue/Report for marker checks
|-- graph.py # dependency graph (see 03.02)
|-- registry.py # registry (see 03.02)
|-- injector.py # injector (see 03.02)
|-- injector/threading.py # thread safety (see 03.02)
|-- injector/asyncio.py # async injector (see 03.02)
|-- scope.py # scope management (see 03.03)
|-- lazy.py # Lazy[T] (see 03.03)
|-- hooks.py # hook system (see 03.03)
+-- plugins/ # extension plugins (non-core)

Core types: ~870 lines of production code
```

**Dependency chain**:
```text
exceptions -> result/core -> effect -> computation -> injector (see 03.02)
```

---

## 2. exceptions.py

> **Section Goal**: Implement the DI exception system, providing a unified Error base class, spellcheck suggestions, cycle detection, and more.

**ADR-007**: unified Error base class

```python
"""DI exception system (ADR-007: unified Error base class)."""
from typing import Type, List, Dict
import difflib

__all__ = [
    'Error',
    'DependencyNotFoundError',
    'DependencyCycleError',
    'InvalidScopeError',
    'ContractError',
    'InjectionError',
]

def _suggest(dep_type: Type, registry: Dict) -> List[str]:
    """Spelling suggestions."""
    names = [t.__name__ for t in registry.keys()]
    return difflib.get_close_matches(dep_type.__name__, names, n=3)

class Error(Exception):
    """Framework-wide exception base class.

    Inherited features:
    - Immutable context (pyrsistent.pmap)
    - Fluent API: with_context(), with_code()
    - Hook integration: pluggy hooks on errors
    - Structured logging: to_log_dict()
    - DiagnosticsReport payloads (error.diagnostics)
    - Fingerprint de-duplication

    P1-9 security warning: Pickle deserialization risk
    -------------------------------------------------
    Error supports pickle serialization, but deserializing untrusted data can execute arbitrary code.

    Safety guidelines:
    1. Do not unpickle Error from untrusted sources (network, user input).
    2. Do not return pickled exceptions in web APIs.
    3. Only transfer between trusted environments (IPC, distributed task queues).
    4. Prefer JSON serialization: error.to_log_dict().

    Safe example:
    # JSON serialization (recommended)
    error_data = error.to_log_dict()
    json.dumps(error_data) # safe transport

    Dangerous example:
    # Unpickling untrusted data
    error = pickle.loads(untrusted_data) # can execute arbitrary code
    """
    pass

class DependencyNotFoundError(Error):
    """Dependency not found with spelling suggestions."""

    def __init__(self, dep_type: Type, path: List[Type], registry: Dict) -> None:
        suggestions = _suggest(dep_type, registry)
        path_str = ' -> '.join(t.__name__ for t in path)

        msg = f"Cannot resolve: {dep_type.__name__}"
        if suggestions:
            msg += "\n\nDid you mean?\n ' + '\n ".join(suggestions)

        super().__init__(
            msg, code='DI-REG-001',
            dep_type=dep_type.__name__,
            path=path_str,
            suggestions=suggestions,
        )

class DependencyCycleError(Error):
    """Circular dependency detection."""

    def __init__(self, cycle: List[Type]) -> None:
        cycle_str = ' -> '.join(t.__name__ for t in cycle)
        fix_hint = f"Fix: Use Lazy[{cycle[-2].__name__}] to break cycle" if len(cycle) > 1 else 'Fix: Use Lazy[T] to break cycle'
        msg = f"Circular dependency: {cycle_str}\n\n{fix_hint}"

        super().__init__(
            msg, code='DI-GRAPH-001',
            cycle=[t.__name__ for t in cycle],
        )

class InvalidScopeError(Error):
    """Invalid scope."""
    code = 'DI-SCOPE-001'

class ContractError(Error):
    """Contract violations (for example scope version mismatch)."""
    code = 'DI-CONTRACT-001'

class InjectionError(Error):
    """Injection/runtime errors."""
    code = 'DI-INJECT-001'
```

**Diagnostics integration**:

- `Error(..., diagnostics=payload)` stores a `DiagnosticsReport` and exposes it via `error.diagnostics`.
- `Error.to_log_dict()` emits `diagnostics.to_dict()` for structured logging.

---

## 3. result/core.py

> **Section Goal**: Implement the type-safe Result[E, T] monad, provide map/flat_map/map_error/or_else/fold and sequence/traverse combinators, and define Safe boundaries and observability metadata semantics.

**Result[E, T] monad** - type-safe error handling

```python
"""Result[E, T] - exact algebra (ADR-023)

- Success/Failure are the only constructors
- map/flat_map/map_error/or_else/fold are precise combinators, no exception capture
- sequence/traverse are fail-fast batch combinators
"""
from typing import Callable, List, TypeVar, Generic
from di_effect_compat.attrs import frozen, field, evolve
from pyrsistent import pmap
from pyrsistent.typing import PMap
from di_effect_core.types import E, T

F = TypeVar('F', bound=Exception)
U = TypeVar('U')

def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    return left.update(right)

@frozen(slots=True)
class Result(Generic[E, T]):
    tracing_context: PMap[str, object] = field(factory=pmap, converter=pmap)
    audit_metadata: PMap[str, object] = field(factory=pmap, converter=pmap)

    def is_success(self) -> bool:
        return isinstance(self, Success)

    def is_failure(self) -> bool:
        return isinstance(self, Failure)
    @property
    def error_chain(self) -> List[Exception]:
        if isinstance(self, Failure):
            chain = []
            err = self.error
            while err is not None:
                chain.append(err)
                err = err.__cause__ or err.__context__
            return chain
        return []

    def with_tracing(self, data: PMap[str, object]) -> 'Result[E, T]':
        return evolve(self, tracing_context=_merge(self.tracing_context, data))

    def with_audit(self, data: PMap[str, object]) -> 'Result[E, T]':
        return evolve(self, audit_metadata=_merge(self.audit_metadata, data))

    def map(self, f: Callable[[T], U]) -> 'Result[E, U]':
        if isinstance(self, Success):
            return evolve(self, value=f(self.value))
        return self

    def flat_map(self, f: Callable[[T], 'Result[E, U]']) -> 'Result[E, U]':
        if isinstance(self, Success):
            next_result = f(self.value)
            return evolve(
                next_result,
                tracing_context=_merge(self.tracing_context, next_result.tracing_context),
                audit_metadata=_merge(self.audit_metadata, next_result.audit_metadata),
            )
        return self

    def map_error(self, f: Callable[[E], F]) -> 'Result[F, T]':
        if isinstance(self, Failure):
            return evolve(self, error=f(self.error))
        return self

    def or_else(self, f: Callable[[E], 'Result[F, T]']) -> 'Result[F, T]':
        if isinstance(self, Failure):
            next_result = f(self.error)
            return evolve(
                next_result,
                tracing_context=_merge(self.tracing_context, next_result.tracing_context),
                audit_metadata=_merge(self.audit_metadata, next_result.audit_metadata),
            )
        return self

    def fold(self, on_failure: Callable[[E], U], on_success: Callable[[T], U]) -> U:
        if isinstance(self, Success):
            return on_success(self.value)
        return on_failure(self.error)

@frozen(slots=True)
class Success(Result[E, T]):
    value: T

@frozen(slots=True)
class Failure(Result[E, T]):
    error: E

```

Continued (batch combinators + concrete types):

```python
from typing import Callable, Iterable, List, TypeVar, Generic

from di_effect_compat.attrs import frozen, field, evolve
from pyrsistent import pmap
from pyrsistent.typing import PMap

from di_effect_core.types import E, T

U = TypeVar('U')

def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    return left.update(right)

@frozen(slots=True)
class Result(Generic[E, T]):
    tracing_context: PMap[str, object] = field(factory=pmap, converter=pmap)
    audit_metadata: PMap[str, object] = field(factory=pmap, converter=pmap)

    @classmethod
    def sequence(cls, results: Iterable['Result[E, T]']) -> 'Result[E, List[T]]':
        values: List[T] = []
        tracing = pmap()
        audit = pmap()
        for result in results:
            tracing = _merge(tracing, result.tracing_context)
            audit = _merge(audit, result.audit_metadata)
            if isinstance(result, Failure):
                return evolve(result, tracing_context=tracing, audit_metadata=audit)
            values.append(result.value)
        return Success(value=values, tracing_context=tracing, audit_metadata=audit)

    @classmethod
    def traverse(cls, items: Iterable[U], f: Callable[[U], 'Result[E, T]']) -> 'Result[E, List[T]]':
        return cls.sequence([f(item) for item in items])

@frozen(slots=True)
class Success(Result[E, T]):
    value: T

@frozen(slots=True)
class Failure(Result[E, T]):
    error: E
```

Safe boundaries (attempt/safe/map_safe/flat_map_safe) live in `di_effect_core.result.safe`. Extension combinators (map_or/map_or_else, apply, zip/zip_with, swap, ensure, inspect_*) live in `di_effect_core.result.extensions` and do not enter the core namespace. `swap` only applies when the Success value is an Exception to preserve the E: Exception constraint.

---

## 4. effect.py

> **Section Goal**: Implement Effect[R, E, T] pure composition (Layer 1) with map, flat_map, apply, sequence, and more, forming the five-layer foundation.

**ADR-002**: Layer 1 - pure composition

```python
"""Effect[R, E, T] - ctx + Result composition (ADR-002: Layer 1)."""
from typing import Callable, Generic, TypeVar
from di_effect_compat.attrs import frozen
from di_effect_core.result.core import Result
from di_effect_core.types import R, E, T
U = TypeVar('U')

@frozen(slots=True)
class Effect(Generic[R, E, T]):
    """Pure composition: ctx + Result.

    Type parameters:
    R: dependency context type
    E: error type (Exception subclass)
    T: success value type
    """
    _fn: Callable[[R], Result[E, T]]

    @classmethod
    def pure(cls, value: T) -> 'Effect[R, E, T]':
        return cls(lambda _ctx: Result.success(value))

    def map(self, f: Callable[[T], U]) -> 'Effect[R, E, U]':
        return Effect(lambda ctx: self._fn(ctx).map(f))

    def flat_map(self, f: Callable[[T], 'Effect[R, E, U]']) -> 'Effect[R, E, U]':
        """Correct: return Effect[R, E, U]."""
        def _chained(ctx: R) -> Result[E, U]:
            result = self._fn(ctx)
            if result.is_success():
                return f(result.value)._fn(ctx)
            return result
        return Effect(_chained)

    def run(self, ctx: R) -> Result[E, T]:
        return self._fn(ctx)
```

---

## 5. computation.py

> **Section Goal**: Implement Computation[R, E, T] (Layer 2), combine Effect and dependency analysis, extract dependencies via inspect.signature, and apply ADR-008 caching optimization.

**ADR-002**: Layer 2 - policy wrapper over Effect + dependency metadata + extensions

```python
"""Computation[R, E, T] - Effect with dependency metadata + extensions."""
from typing import Any, Callable, Dict, Generic, Mapping, Optional, Tuple, TypeVar, Union
import inspect
import di_effect_compat.attrs as attrs
from di_effect_compat.attrs import frozen, field
from di_effect_compat.cache import cached_property, cache # ADR-008
from di_effect_compat.map_backend import MapBackend, MapBackendSelection, map_backend, select_map_backend
from di_effect_core.runtime.effect import Effect
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result, is_result_instance
from di_effect_core.types import R, E, T
U = TypeVar('U')

@cache # ADR-008: reflection caching (targets in guides/perf/01_BENCHMARKS.md)
def _cached_signature(fn: Callable) -> inspect.Signature:
    """Cached signature analysis (50us -> 2.5us)."""
    return inspect.signature(fn)

@frozen(slots=True)
class Computation(Generic[R, E, T]):
    """Computation + dependencies + extension hooks.

    Computation wraps user functions and analyzes dependencies automatically.

    Example:
    def handler(db: Inject[Database], cache: Inject[Cache]) -> Result[Exception, str]:
        return Result.success(db.query(cache.key))

    comp = Computation.from_function(handler)
    dep_map = comp.dep # MapBackend snapshot {'db': Database, 'cache': Cache}
    """
    _fn: Callable[..., Result[E, T]]
    effect: Effect[R, E, T]
    map_backend_selection: MapBackendSelection = field(
        factory=lambda: select_map_backend('auto'),
        kw_only=True,
        repr=False,
    )
    metadata: MapBackend = field(factory=map_backend)
    policies: Tuple[Any, ...] = ()
    hooks: Tuple[Any, ...] = ()

    @classmethod
    def from_function(
        cls,
        fn: Callable[..., Result[E, T]],
        *,
        strict: Union[bool, str] = True,
        diagnostics_level: str = 'summary',
        diagnostics: Optional[Mapping[str, Any]] = None,
        map_backend_selection: Optional[MapBackendSelection] = None,
    ) -> 'Computation[Dict[str, Any], E, T]':
        def _run(ctx: Dict[str, Any]) -> Result[E, T]:
            value = fn(**ctx)
            if not is_result_instance(value):
                raise ContractError('Computation must return Result')
            return value
        comp = cls(fn=fn, effect=Effect(_run), map_backend_selection=map_backend_selection)
        mode = _normalize_marker_mode(strict)
        if mode == _MARKER_MODE_STRICT:
            comp.require_markers(diagnostics_level=diagnostics_level, diagnostics=diagnostics)
        elif mode == _MARKER_MODE_WARN:
            comp.warn_markers(diagnostics_level=diagnostics_level, diagnostics=diagnostics)
        return comp

    @cached_property # ADR-008: lazy + cached
    def dep(self) -> MapBackend:
        """Lazy dependency analysis.

        Algorithm:
        1. inspect.signature -> parameters
        2. get_type_hints -> types
        3. parse marker annotations (Inject/Value/ConfigKey)
        4. ignore unmarked or Param entries
        5. normalize Lazy[Inject[T]] and NameKey targets
        """
        from typing import get_type_hints
        from di_effect_core.runtime.lazy import Lazy
        from di_effect_core.markers.kinds import KIND_CONFIG, KIND_INJECT, KIND_VALUE
        from di_effect_core.markers.spec import parse_param_annotation

        sig = _cached_signature(self._fn)
        hints = get_type_hints(self._fn)

        dep = map_backend(selection=self.map_backend_selection)
        for name, param in sig.parameters.items():
            if name in ('self', 'cls'):
                continue
            if param.kind in (inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD):
                continue

            if name not in hints:
                continue

            spec = parse_param_annotation(name, hints[name])
            if spec.kind not in (KIND_INJECT, KIND_VALUE, KIND_CONFIG):
                continue

            target = spec.target
            if spec.kind == KIND_INJECT and spec.lazy and isinstance(target, type):
                target = Lazy[target]
            if target is None:
                continue

            dep = dep.set(name, target)

        return dep

    def map(self, f: Callable[[T], U]) -> 'Computation[R, E, U]':
        mapped_effect = self.effect.map(f)
        return attrs.evolve(
            self,
            effect=mapped_effect,
            metadata=self.metadata,
            policies=self.policies,
            hooks=self.hooks,
        )
```

**Marker validation modes**:

- `strict=True` (default) raises `ContractError` on missing/invalid markers.
- `strict='warn'` emits `RuntimeWarning` and returns a `ValidationReport`.
- `strict=False` disables marker validation (no warnings/errors).
- `marker_coverage()` returns `{total, marked, missing, unmarked, coverage}` diagnostics.

---

## 6. diagnostics.py

> **Section Goal**: Provide a structured diagnostics payload for errors and validation.

```python
from di_effect_core.diagnostics.core import DiagnosticsReport

report = DiagnosticsReport(code='DI-COMP-DEP', message='Marker coverage', payload={'coverage': 0.75})
payload = report.to_dict()
```

---

## 7. validation.py

> **Section Goal**: Provide reusable validation primitives for marker and config checks.

```python
from di_effect_core.diagnostics.validation import ValidationIssue, ValidationReport, issue

item = issue('Missing Inject marker', code='DI-COMP-DEP-002', path=('deps', 'db'))
report = ValidationReport((item,))
assert report.ok is False
```

---

## Code Statistics

```text
Module Lines Purpose
--------------------------------------------------------
exceptions.py ~165 Exception system (spellcheck + cycle detection)
 result/core.py ~196 Result[E, T]
 effect.py ~46 Effect[R, E, T] (Layer 1)
computation.py ~308 Computation[R, E, T] (Layer 2)
diagnostics.py ~65 DiagnosticsReport payloads
validation.py ~87 ValidationIssue/Report helpers
--------------------------------------------------------
Total ~867 Core type implementation (6 modules)
```

---

## Test Coverage Requirements

```text
tests/di_effect_core/unit/
|-- test_exceptions.py # exception inheritance, spelling suggestions, cycle detection
|-- test_result.py # monad laws (3 laws)
|-- test_effect.py # flat_map semantics, monad laws
+-- test_computation.py # dependency analysis, cached_property

Coverage target: Line >=95%, Branch >=90%
Critical paths: 100%
```

---

## Next Steps

Read [../03/02_DI_SYSTEM.md](../03/02_DI_SYSTEM.md) for:

- DependencyGraph construction
- Injector core implementation
- ThreadSafeInjector implementation (Scope writes locked)
- AsyncInjector async injection (`asyncio.gather`)

# 03.01 - Core Type Implementation

- **Document Series**: 03 Implementation Guide (Part 1/5)
- **Previous**: [../02/02_ADVANCED_TYPES.md](../02/02_ADVANCED_TYPES.md)
- **Next**: [../03/02_DI_SYSTEM.md](../03/02_DI_SYSTEM.md)
- **Reading Time**: 25 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-20
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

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

______________________________________________________________________

## Table of Contents

1. [Module structure](#1-module-structure)
1. [exceptions.py](#2-exceptionspy) - exception system (ADR-007)
1. [result/core.py](#3-resultcorepy) - Result[E, T] monad
1. [effect.py](#4-effectpy) - Effect[R, E, T] monad (Layer 1)
1. [computation.py](#5-computationpy) - Computation[R, E, T] (Layer 2)
1. [diagnostics.py](#6-diagnosticspy) - DiagnosticsReport payloads
1. [validation.py](#7-validationpy) - ValidationIssue/ValidationReport

______________________________________________________________________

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

______________________________________________________________________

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
    ______________________________________________________________________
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

______________________________________________________________________

## 3. result/core.py

Moved to [06_CORE_TYPES_IMPLEMENTATION_APPENDIX.md](06_CORE_TYPES_IMPLEMENTATION_APPENDIX.md).

______________________________________________________________________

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

______________________________________________________________________

## 5. computation.py

Moved to [06_CORE_TYPES_IMPLEMENTATION_APPENDIX.md](06_CORE_TYPES_IMPLEMENTATION_APPENDIX.md).

______________________________________________________________________

## 6. diagnostics.py

> **Section Goal**: Provide a structured diagnostics payload for errors and validation.

```python
from di_effect_core.diagnostics.core import DiagnosticsReport

report = DiagnosticsReport(code='DI-COMP-DEP', message='Marker coverage', payload={'coverage': 0.75})
payload = report.to_dict()
```

______________________________________________________________________

## 7. validation.py

> **Section Goal**: Provide reusable validation primitives for marker and config checks.

```python
from di_effect_core.diagnostics.validation import ValidationIssue, ValidationReport, issue

item = issue('Missing Inject marker', code='DI-COMP-DEP-002', path=('deps', 'db'))
report = ValidationReport((item,))
assert report.ok is False
```

______________________________________________________________________

## Code Statistics

```text
Module Lines Purpose
______________________________________________________________________
exceptions.py ~165 Exception system (spellcheck + cycle detection)
 result/core.py ~196 Result[E, T]
 effect.py ~46 Effect[R, E, T] (Layer 1)
computation.py ~308 Computation[R, E, T] (Layer 2)
diagnostics.py ~65 DiagnosticsReport payloads
validation.py ~87 ValidationIssue/Report helpers
______________________________________________________________________
Total ~867 Core type implementation (6 modules)
```

______________________________________________________________________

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

______________________________________________________________________

## Next Steps

Read [../03/02_DI_SYSTEM.md](../03/02_DI_SYSTEM.md) for:

- DependencyGraph construction
- Injector core implementation
- ThreadSafeInjector implementation (Scope writes locked)
- AsyncInjector async injection (`asyncio.gather`)

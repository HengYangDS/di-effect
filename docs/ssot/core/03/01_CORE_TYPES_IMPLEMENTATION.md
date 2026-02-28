# 03.01 - Core Type Implementation

- **Document Series**: 03 Implementation Guide (Part 1/5)
- **Previous**: [../02/02_ADVANCED_TYPES.md](../02/02_ADVANCED_TYPES.md)
- **Next**: [../03/02_DI_SYSTEM.md](../03/02_DI_SYSTEM.md)
- **Reading Time**: 25 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)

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
2. [exceptions/base.py](#2-exceptionsbasepy) - exception system (ADR-007)
3. [result/base.py](#3-resultbasepy) - Result[E, T] monad
4. [runtime/effect.py](#4-runtimeeffectpy) - Effect[R, E, T] monad (Layer 1)
5. [computation/core.py](#5-computationcorepy) - Computation[R, E, T] (Layer 2)
6. [diagnostics/core.py](#6-diagnosticscorepy) - DiagnosticsReport payloads
7. [diagnostics/validation.py](#7-diagnosticsvalidationpy) - ValidationIssue/ValidationReport

---

## 1. Module structure

> **Section Goal**: Show where core type modules sit in the DI + Effect framework, clarify
> responsibilities, estimated LOC, and dependencies.

```text
packages/di-effect-core/src/di_effect_core/
|-- __init__.py # public API exports
|-- types.py # TypeVar registry (ADR-009)
|-- exceptions/
| |-- base.py # Error base (ADR-007)
| |-- missing.py # missing dependency errors
| |-- cycle.py # cycle detection errors
| |-- scope.py # scope errors
| |-- contract.py # contract enforcement errors
| |-- injection.py # injection errors
| +-- resource.py # resource limit errors
|-- result/
| |-- base.py # Result[E, T] monad
| |-- safe.py # safe wrappers
| |-- logging.py # log serialization helpers
| |-- combinators.py # core combinators
| |-- outcomes.py # Success/Failure
| +-- inspectors.py # inspectors and helpers
|-- runtime/
| |-- effect.py # Effect[R, E, T]
| +-- di.py # runtime helpers
|-- computation/
| +-- core.py # Computation[R, E, T]
|-- diagnostics/
| |-- core.py # DiagnosticsReport
| +-- validation.py # ValidationIssue/ValidationReport
|-- serde/
| |-- core.py # safe encoding
| +-- exceptions.py # serde errors
```

Core types live under these modules; see 03.02/03.03 for injector, registry, scope, hooks, and other
subsystems.

**Dependency chain**:

```text
exceptions/base.py -> result/base.py -> runtime/effect.py -> computation/core.py -> injector/core.py
```

---

## 2. exceptions/base.py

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

---

## 3. result/base.py

Moved to [06_CORE_TYPES_IMPLEMENTATION_APPENDIX.md](06_CORE_TYPES_IMPLEMENTATION_APPENDIX.md).

---

## 4. runtime/effect.py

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

---

## 5. computation/core.py

Moved to [06_CORE_TYPES_IMPLEMENTATION_APPENDIX.md](06_CORE_TYPES_IMPLEMENTATION_APPENDIX.md).

---

## 6. diagnostics/core.py

> **Section Goal**: Provide a structured diagnostics payload for errors and validation.

```python
from di_effect_core.diagnostics.core import DiagnosticsReport

report = DiagnosticsReport(
    code="DI-COMP-DEP", message="Marker coverage", payload={"coverage": 0.75}
)
payload = report.to_dict()
```

---

## 7. diagnostics/validation.py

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

---

## Code Statistics

```text
Module Path Purpose
---
exceptions/ base error types and structured context
result/ Result base + combinators + outcomes
runtime/effect.py Effect composition
computation/core.py Computation with dependency metadata
diagnostics/core.py DiagnosticsReport payloads
diagnostics/validation.py ValidationIssue/ValidationReport helpers
serde/core.py Safe encoding helpers
---
Line counts are tracked via `python -m scripts.checks.check_doc_metrics`.
```

---

## Test Coverage Requirements

```text
tests/unit/di_effect_core/
|-- test_exceptions.py # Error base + taxonomy
|-- test_result.py # Result base behavior
|-- test_effect.py # Effect chaining semantics
|-- test_types.py # TypeVar registry
|-- computation/test_computation_core.py # Computation metadata

Coverage target: Line >=95%, Branch >=90% (see 00_STATUS.md)
Critical paths: 100%
```

---

## Next Steps

Read [../03/02_DI_SYSTEM.md](../03/02_DI_SYSTEM.md) for:

- DependencyGraph construction
- Injector core implementation
- ThreadSafeInjector implementation (Scope writes locked)
- AsyncInjector async injection (`asyncio.gather`)

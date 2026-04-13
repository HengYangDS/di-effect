# Core Type Implementation

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Implementation Reference](../implementation-reference.md)
- **Back**: [Implementation Reference](../implementation-reference.md)
- **Document Series**: 03 Implementation Guide (Part 1/5)
- **Previous**: [Type System Specification](../type-system.md#type-system-specification)
- **Next**: [Dependency Injection System Implementation](dependency-injection-system-implementation.md)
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

- [Dependency Injection System Implementation](dependency-injection-system-implementation.md) - dependency injection system
  implementation
- [Utility Implementations](utility-implementations.md) - utilities and testing standards

**Key ADRs applied**:

- ADR-001: Core Data Structure Immutability
- ADR-002: Five-Layer Effect Architecture
- ADR-007: Framework Exceptions Taxonomy
- ADR-008: Backports Integration

______________________________________________________________________

## Table of Contents

1. [Module structure](#module-structure)
1. [exceptions/base.py](#exceptionsbasepy) - exception system (ADR-007)
1. [result/base.py](#resultbasepy) - Result[E, T] monad
1. [runtime/effect.py](#runtimeeffectpy) - Effect[R, E, T] monad (Layer 1)
1. [computation/core.py](#computationcorepy) - Computation[R, E, T] (Layer 2)
1. [diagnostics/core.py](#diagnosticscorepy) - DiagnosticsReport payloads
1. [diagnostics/validation.py](#diagnosticsvalidationpy) - ValidationIssue/ValidationReport

______________________________________________________________________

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

______________________________________________________________________

## exceptions/base.py

> **Section Goal**: Implement the DI exception base with structured context and diagnostics. The
> concrete error types live in [`exceptions/`](../../../packages/di-effect-core/src/di_effect_core/exceptions/)
> (missing.py, cycle.py, scope.py, contract.py,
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

______________________________________________________________________

## result/base.py

Moved to [Core Type Implementation Appendix](core-type-implementation-appendix.md).

______________________________________________________________________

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

import di_effect_compat.attrs as attrs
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

______________________________________________________________________

## computation/core.py

Moved to [Core Type Implementation Appendix](core-type-implementation-appendix.md).

______________________________________________________________________

## diagnostics/core.py

> **Section Goal**: Provide a structured diagnostics payload for errors and validation.

```python
from di_effect_core.diagnostics.core import DiagnosticsReport

report = DiagnosticsReport(
    code="DI-COMP-DEP", message="Marker coverage", payload={"coverage": 0.75}
)
payload = report.to_dict()
```

______________________________________________________________________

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

______________________________________________________________________

## Code Statistics

Key module entrypoints:

- [`runtime/effect.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/effect.py)
- [`computation/core.py`](../../../packages/di-effect-core/src/di_effect_core/computation/core.py)
- [`diagnostics/core.py`](../../../packages/di-effect-core/src/di_effect_core/diagnostics/core.py)
- [`diagnostics/validation.py`](../../../packages/di-effect-core/src/di_effect_core/diagnostics/validation.py)
- [`serde/core.py`](../../../packages/di-effect-core/src/di_effect_core/serde/core.py)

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

______________________________________________________________________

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

Coverage target: Line >=95%, Branch >=90% (see status.md) Critical paths: 100%

______________________________________________________________________

## Next Steps

Read [Dependency Injection System Implementation](dependency-injection-system-implementation.md) for:

- DependencyGraph construction
- Injector core implementation
- ThreadSafeInjector implementation (Scope writes locked)
- AsyncInjector async injection (`asyncio.gather`)

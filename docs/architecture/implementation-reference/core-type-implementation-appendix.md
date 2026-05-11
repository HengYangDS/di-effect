---
Status: stable
Date: 2026-04-14
---

# Core Type Implementation Appendix

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Implementation Reference](../implementation-reference.md)
- **Back**: [Implementation Reference](../implementation-reference.md)
- **Document Series**: 03 Implementation Guide (Appendix)
- **Parent**: [Core Type Implementation](core-type-implementation.md)

## result/base.py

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

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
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
    tracing_context: MapBackend[str, object] = attrs.field(
        factory=map_backend, converter=map_backend, kw_only=True
    )
    audit_metadata: MapBackend[str, object] = attrs.field(
        factory=map_backend, converter=map_backend, kw_only=True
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

---

## computation/core.py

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

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.exceptions.configuration.violation import ContractError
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

# Appendix

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-023-RESULT_TYPE_DEFINITION.md](../ADR-023-RESULT_TYPE_DEFINITION.md)

### A. Design Prototypes - Illustrative Only

**Notes**: Prototypes illustrate boundary separation and naming; they are not authoritative.

#### A1. Core sum type - exact combinators

```python
from di_effect_compat.attrs import frozen, field, evolve
from abc import ABC, abstractmethod
from typing import Any, ClassVar, Generic, TypeVar
from typing_extensions import final
from pyrsistent import pmap
from pyrsistent.typing import PMap

from di_effect_core.types import E, T

F = TypeVar("F", bound=Exception)
U = TypeVar("U")


def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    return left.update(right)


class Result(ABC, Generic[E, T]):
    __slots__ = ()
    _sealed: ClassVar[bool] = False

    def __init_subclass__(cls, **kwargs: Any) -> Any:
        if Result._sealed:
            raise TypeError("Result is sealed")
        super().__init_subclass__(**kwargs)

    @abstractmethod
    def is_success(self) -> bool:
        raise NotImplementedError

    def is_failure(self) -> bool:
        return not self.is_success()

    def with_tracing(self, data: PMap[str, object]) -> "Result[E, T]":
        return evolve(self, tracing_context=_merge(self.tracing_context, data))

    def with_audit(self, data: PMap[str, object]) -> "Result[E, T]":
        return evolve(self, audit_metadata=_merge(self.audit_metadata, data))


@final
@frozen(slots=True)
class Success(Result[E, T]):
    value: T
    tracing_context: PMap[str, object] = field(factory=pmap, converter=pmap)
    audit_metadata: PMap[str, object] = field(factory=pmap, converter=pmap)

    def is_success(self) -> bool:
        return True


@final
@frozen(slots=True)
class Failure(Result[E, T]):
    error: E
    tracing_context: PMap[str, object] = field(factory=pmap, converter=pmap)
    audit_metadata: PMap[str, object] = field(factory=pmap, converter=pmap)

    def is_success(self) -> bool:
        return False


Result._sealed = True
```

Continued (combinators):

```python
from typing import Callable, Iterable, List, TypeVar, cast
from di_effect_compat.attrs import evolve
from pyrsistent import pmap
from pyrsistent.typing import PMap
from di_effect_core.types import E, T
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success, Failure

F = TypeVar("F", bound=Exception)
U = TypeVar("U")


def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    return left.update(right)


def map_result(result: Result[E, T], f: Callable[[T], U]) -> Result[E, U]:
    if isinstance(result, Success):
        return Success(
            f(result.value),
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
    return cast(Result[E, U], result)


def map_error_result(result: Result[E, T], f: Callable[[E], F]) -> Result[F, T]:
    if isinstance(result, Failure):
        return Failure(
            f(result.error),
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
    return cast(Result[F, T], result)


def flat_map_result(
    result: Result[E, T], f: Callable[[T], Result[E, U]]
) -> Result[E, U]:
    if isinstance(result, Success):
        next_result = f(result.value)
        return evolve(
            next_result,
            tracing_context=_merge(result.tracing_context, next_result.tracing_context),
            audit_metadata=_merge(result.audit_metadata, next_result.audit_metadata),
        )
    return cast(Result[E, U], result)


def or_else_result(
    result: Result[E, T], f: Callable[[E], Result[F, T]]
) -> Result[F, T]:
    if isinstance(result, Failure):
        next_result = f(result.error)
        return evolve(
            next_result,
            tracing_context=_merge(result.tracing_context, next_result.tracing_context),
            audit_metadata=_merge(result.audit_metadata, next_result.audit_metadata),
        )
    return cast(Result[F, T], result)


def fold_result(
    result: Result[E, T],
    on_failure: Callable[[E], U],
    on_success: Callable[[T], U],
) -> U:
    if isinstance(result, Success):
        return on_success(result.value)
    return on_failure(result.error)


def sequence(results: Iterable[Result[E, T]]) -> Result[E, List[T]]:
    values: List[T] = []
    tracing = pmap()
    audit = pmap()
    for result in results:
        if isinstance(result, Failure):
            return Failure(
                result.error,
                tracing_context=_merge(tracing, result.tracing_context),
                audit_metadata=_merge(audit, result.audit_metadata),
            )
        values.append(result.value)
        tracing = _merge(tracing, result.tracing_context)
        audit = _merge(audit, result.audit_metadata)
    return Success(values, tracing_context=tracing, audit_metadata=audit)


def traverse(items: Iterable[U], f: Callable[[U], Result[E, T]]) -> Result[E, List[T]]:
    return sequence([f(item) for item in items])
```

#### A2. Safe boundary - Exception capture

```python
from di_effect_compat.attrs import evolve
from typing import Any, Callable, Tuple, Type, TypeVar, cast
from pyrsistent.typing import PMap

from di_effect_core.types import T
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success, Failure

F = TypeVar("F", bound=Exception)
U = TypeVar("U")


def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    return left.update(right)


def attempt(fn: Callable[..., T], *args: Any, **kwargs: Any) -> Result[Exception, T]:
    try:
        return Success(fn(*args, **kwargs))
    except Exception as exc:
        return Failure(exc)


def safe(
    exceptions: Tuple[Type[F], ...] = (Exception,),
) -> Callable[[Callable[..., T]], Callable[..., Result[F, T]]]:
    def decorator(fn: Callable[..., T]) -> Callable[..., Result[F, T]]:
        def wrapper(*args: Any, **kwargs: Any) -> Result[F, T]:
            try:
                return Success(fn(*args, **kwargs))
            except exceptions as exc:
                return Failure(exc)

        return wrapper

    return decorator


def map_safe(
    result: Result[F, T],
    f: Callable[[T], U],
    exceptions: Tuple[Type[F], ...] = (Exception,),
) -> Result[F, U]:
    if isinstance(result, Failure):
        return cast(Result[F, U], result)
    try:
        return Success(
            f(result.value),
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
    except exceptions as exc:
        return Failure(
            exc,
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )


def flat_map_safe(
    result: Result[F, T],
    f: Callable[[T], Result[F, U]],
    exceptions: Tuple[Type[F], ...] = (Exception,),
) -> Result[F, U]:
    if isinstance(result, Failure):
        return cast(Result[F, U], result)
    try:
        next_result = f(result.value)
    except exceptions as exc:
        return Failure(
            exc,
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
    return evolve(
        next_result,
        tracing_context=_merge(result.tracing_context, next_result.tracing_context),
        audit_metadata=_merge(result.audit_metadata, next_result.audit_metadata),
    )
```

#### A3. Safe log encoding - delegates to serde

```python
from typing import Dict, Mapping, Set
from di_effect_core.serde.core import safe_encode
from di_effect_core.types import E, T
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success


def to_log_dict(
    result: Result[E, T],
    redact_keys: Set[str],
) -> Dict[str, object]:
    def _redact(metadata: Mapping[str, object]) -> Dict[str, object]:
        if not redact_keys:
            return {k: safe_encode(v) for k, v in metadata.items()}
        return {
            k: "***" if k in redact_keys else safe_encode(v)
            for k, v in metadata.items()
        }

    if isinstance(result, Success):
        return {
            "success": True,
            "value": safe_encode(result.value),
            "tracing": _redact(result.tracing_context),
            "audit": _redact(result.audit_metadata),
        }
    return {
        "success": False,
        "error": safe_encode(result.error),
        "tracing": _redact(result.tracing_context),
        "audit": _redact(result.audit_metadata),
    }
```

Notes:

- Safe encoder contract is defined in ADR-026; `safe_encode` never raises.
- Redaction applies only to metadata, never to value/error payloads.

#### A4. Boundary exception type - UnwrapError

```python
from typing import Any

from di_effect_core.result.base import Result


class UnwrapError(Exception):
    def __init__(self, result: Result[Exception, Any]) -> None:
        super().__init__("UnwrapError")
        self.result = result
```

### B. Algebraic Laws - Textual

- Functor identity: map(id) == id
- Functor composition: map(f) then map(g) == map(g o f)
- Monad left identity: pure(x).flat_map(f) == f(x)
- Monad right identity: m.flat_map(pure) == m
- Monad associativity: (m.flat_map(f)).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g))

### C. Boundary Rule

Core combinators must never catch exceptions. Exception capture is a separate boundary that returns
Failure explicitly.

### D. Metadata and Redaction

- Metadata is shallow key/value context and is immutable once attached.
- Merge is shallow and right-biased.
- Redaction applies only to metadata, never to the success or error payload.

### E. Error Chain Semantics

- Traverse ****cause**** first, then ****context**** when not suppressed.
- Apply cycle detection to prevent loops.
- Enforce a maximum depth to keep logs bounded.

### F. Metadata Limits - Illustrative Only

```python
from typing import Any

MAX_KEYS = 32


def enforce_limits(meta: Any) -> Any:
    if len(meta) <= MAX_KEYS:
        return meta
    return dict(list(meta.items())[:MAX_KEYS])
```

Notes:

- Limit keys and size at the boundary to avoid log bloat.
- Limits are configurable at the application boundary, not in core.

---

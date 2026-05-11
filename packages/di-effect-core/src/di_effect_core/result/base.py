"""Result base type and core combinators.

Responsibility: Define Result and shared combinator behavior so behavior stays consistent.
Usage: Use Result as the base for Success and Failure.
Boundary: No IO or effect execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import ClassVar
from typing import Generic
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple
from typing import TypeVar
from typing import cast

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.constants import DEFAULT_MAX_RECURSION_DEPTH
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Types and Constants
# ============================================================================

_E2 = TypeVar('_E2')
_U = TypeVar('_U')

# ============================================================================
# Exceptions
# ============================================================================


class UnwrapError(RuntimeError):
    """Raised when unwrapping a Failure."""

    def __init__(self, result: 'Result', message: Optional[str] = None) -> None:
        """Initialize an unwrap error."""
        self.result = result
        detail = message or 'Attempted to unwrap Failure'
        super().__init__(f'{detail}: {result}')


# ============================================================================
# Public API
# ============================================================================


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

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Prevent subclassing after sealing the Result type."""
        if Result._sealed:
            origin = getattr(cls, '__origin__', None)
            gorg = getattr(cls, '_gorg', None)
            if origin is not Result and gorg is not Result:
                raise TypeError('Result is sealed')
        super().__init_subclass__(**kwargs)

    def __attrs_post_init__(self) -> None:
        """Enforce Result to be abstract."""
        if type(self) is Result:
            raise TypeError('Result is abstract; use Success or Failure')

    def is_success(self) -> bool:
        """Return True when this Result is a success."""
        success_type, _ = _resolve_outcomes()
        return isinstance(self, success_type)

    def is_failure(self) -> bool:
        """Return True when this Result is a failure."""
        _, failure_type = _resolve_outcomes()
        return isinstance(self, failure_type)

    @property
    def error_chain(self) -> List[Exception]:
        """Return a list of chained exceptions for failures."""
        _, failure_type = _resolve_outcomes()
        if not isinstance(self, failure_type):
            return []
        error = cast(Any, self).error
        if not isinstance(error, Exception):
            return []
        chain: List[Exception] = []
        seen: Set[int] = set()
        current: Optional[Exception] = error
        depth = 0
        while (
            current is not None and id(current) not in seen and depth < DEFAULT_MAX_RECURSION_DEPTH
        ):
            chain.append(current)
            seen.add(id(current))
            depth += 1
            current = _next_error(current)
        return chain

    def with_tracing(self, data: Mapping[str, object]) -> 'Result[E, T]':
        """Return a copy with merged tracing context."""
        merged = _merge(self.tracing_context, map_backend(data))
        return cast('Result[E, T]', attrs.evolve(self, tracing_context=merged))

    def with_audit(self, data: Mapping[str, object]) -> 'Result[E, T]':
        """Return a copy with merged audit metadata."""
        merged = _merge(self.audit_metadata, map_backend(data))
        return cast('Result[E, T]', attrs.evolve(self, audit_metadata=merged))

    def map(self, f: Callable[[T], _U]) -> 'Result[E, _U]':
        """Map the success value while preserving metadata."""
        success_type, failure_type = _resolve_outcomes()
        success_ctor = cast(Any, success_type)
        failure_ctor = cast(Any, failure_type)
        if isinstance(self, success_type):
            return cast(
                'Result[E, U]',
                success_ctor(
                    f(cast(Any, self).value),
                    tracing_context=self.tracing_context,
                    audit_metadata=self.audit_metadata,
                ),
            )
        return cast(
            'Result[E, U]',
            failure_ctor(
                cast(Any, self).error,
                tracing_context=self.tracing_context,
                audit_metadata=self.audit_metadata,
            ),
        )

    def flat_map(self, f: Callable[[T], 'Result[E, _U]']) -> 'Result[E, _U]':
        """Flat-map the success value and merge metadata."""
        success_type, failure_type = _resolve_outcomes()
        if isinstance(self, success_type):
            next_result = f(cast(Any, self).value)
            tracing = _merge(self.tracing_context, next_result.tracing_context)
            audit = _merge(self.audit_metadata, next_result.audit_metadata)
            return cast(
                'Result[E, _U]',
                attrs.evolve(next_result, tracing_context=tracing, audit_metadata=audit),
            )
        failure_ctor = cast(Any, failure_type)
        return cast(
            'Result[E, U]',
            failure_ctor(
                cast(Any, self).error,
                tracing_context=self.tracing_context,
                audit_metadata=self.audit_metadata,
            ),
        )

    def map_error(self, f: Callable[[E], _E2]) -> 'Result[_E2, T]':
        """Map the error value while preserving metadata."""
        success_type, failure_type = _resolve_outcomes()
        success_ctor = cast(Any, success_type)
        failure_ctor = cast(Any, failure_type)
        if isinstance(self, failure_type):
            return cast(
                'Result[E2, T]',
                failure_ctor(
                    f(cast(Any, self).error),
                    tracing_context=self.tracing_context,
                    audit_metadata=self.audit_metadata,
                ),
            )
        return cast(
            'Result[E2, T]',
            success_ctor(
                cast(Any, self).value,
                tracing_context=self.tracing_context,
                audit_metadata=self.audit_metadata,
            ),
        )

    def or_else(self, f: Callable[[E], 'Result[_E2, T]']) -> 'Result[_E2, T]':
        """Replace a failure with another Result."""
        success_type, failure_type = _resolve_outcomes()
        if isinstance(self, failure_type):
            next_result = f(cast(Any, self).error)
            tracing = _merge(self.tracing_context, next_result.tracing_context)
            audit = _merge(self.audit_metadata, next_result.audit_metadata)
            return cast(
                'Result[_E2, T]',
                attrs.evolve(next_result, tracing_context=tracing, audit_metadata=audit),
            )
        success_ctor = cast(Any, success_type)
        return cast(
            'Result[E2, T]',
            success_ctor(
                cast(Any, self).value,
                tracing_context=self.tracing_context,
                audit_metadata=self.audit_metadata,
            ),
        )

    def fold(self, on_failure: Callable[[E], _U], on_success: Callable[[T], _U]) -> _U:
        """Fold the Result into a single value."""
        success_type, _ = _resolve_outcomes()
        if isinstance(self, success_type):
            return on_success(cast(Any, self).value)
        return on_failure(cast(Any, self).error)

    def unwrap(self) -> T:
        """Return the success value or raise UnwrapError."""
        success_type, _ = _resolve_outcomes()
        if isinstance(self, success_type):
            return cast(T, cast(Any, self).value)
        raise UnwrapError(self)

    def expect(self, message: str) -> T:
        """Return the success value or raise UnwrapError with a message."""
        success_type, _ = _resolve_outcomes()
        if isinstance(self, success_type):
            return cast(T, cast(Any, self).value)
        raise UnwrapError(self, message=message)

    @staticmethod
    def sequence(results: Iterable['Result[E, T]']) -> 'Result[E, List[T]]':
        """Sequence an iterable of Results into a Result of list."""
        success_type, failure_type = _resolve_outcomes()
        success_ctor = cast(Any, success_type)
        failure_ctor = cast(Any, failure_type)
        values: List[T] = []
        tracing = map_backend()
        audit = map_backend()
        for result in results:
            tracing = _merge(tracing, result.tracing_context)
            audit = _merge(audit, result.audit_metadata)
            if isinstance(result, failure_type):
                return failure_type(
                    cast(DynamicValue, result).error,
                    tracing_context=tracing,
                    audit_metadata=audit,
                )
            values.append(cast(T, cast(DynamicValue, result).value))
        return success_type(values, tracing_context=tracing, audit_metadata=audit)

    @staticmethod
    def traverse(
        items: Iterable[_U],
        f: Callable[[_U], 'Result[E, T]'],
    ) -> 'Result[E, List[T]]':
        """Map items to Results and sequence them."""
        return Result.sequence(f(item) for item in items)

    @classmethod
    def success(
        cls,
        value: T,
        *,
        tracing: Optional[Mapping[str, object]] = None,
        audit: Optional[Mapping[str, object]] = None,
    ) -> 'Result[E, T]':
        """Construct a Success Result with metadata."""
        success_type, _ = _resolve_outcomes()
        return success_type(
            value,
            tracing_context=map_backend(tracing or {}),
            audit_metadata=map_backend(audit or {}),
        )

    @classmethod
    def failure(
        cls,
        error: E,
        *,
        tracing: Optional[Mapping[str, object]] = None,
        audit: Optional[Mapping[str, object]] = None,
    ) -> 'Result[E, T]':
        """Construct a Failure Result with metadata."""
        _, failure_type = _resolve_outcomes()
        return failure_type(
            error,
            tracing_context=map_backend(tracing or {}),
            audit_metadata=map_backend(audit or {}),
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_outcomes() -> Tuple[DynamicValue, DynamicValue]:
    """Resolve Success and Failure types with first-call caching."""
    global _cached_outcomes  # noqa: PLW0603
    cached = _cached_outcomes
    import di_effect_core.result.outcomes as outcomes

    if cached is not None:
        cached_success, cached_failure = cached
        if cached_success is outcomes.Success and cached_failure is outcomes.Failure:
            return cached

    pair = (outcomes.Success, outcomes.Failure)
    _cached_outcomes = pair
    return pair


def _merge(
    left: MapBackend[str, object], right: MapBackend[str, object]
) -> MapBackend[str, object]:
    """Merge two maps."""
    return left.update(right)


def _next_error(error: Exception) -> Optional[Exception]:
    """Return next error."""
    cause = error.__cause__
    if isinstance(cause, Exception):
        return cause
    if getattr(error, '__suppress_context__', False):
        return None
    context = error.__context__
    if isinstance(context, Exception):
        return context
    return None


# ============================================================================
# Module State
# ============================================================================

_cached_outcomes: Optional[Tuple[DynamicValue, DynamicValue]] = None

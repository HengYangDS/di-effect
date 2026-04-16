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
from typing import Type
from typing import TypeVar
from typing import cast

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_compat.map_backend import MapBackend as PMap
from di_effect_compat.map_backend import map_backend as pmap
from di_effect_core.constants import DEFAULT_MAX_RECURSION_DEPTH
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Result',
    'UnwrapError',
]

# ============================================================================
# Types and Constants
# ============================================================================

E2 = TypeVar('E2', bound=Exception)
U = TypeVar('U')

# ============================================================================
# Public API
# ============================================================================


class UnwrapError(RuntimeError):
    """Raised when unwrapping a Failure."""

    def __init__(self, result: 'Result', message: Optional[str] = None) -> None:
        """Initialize an unwrap error.

        Args:
            result (Result): Result that failed to unwrap.
            message (Optional[str]): Optional override message.
        """
        self.result = result
        detail = message or 'Attempted to unwrap Failure'
        super().__init__(f'{detail}: {result}')


@attrs.frozen
class Result(Generic[E, T]):
    """Result base type with tracing and audit metadata.

    Attributes:
        tracing_context (PMap[str, object]): Stored tracing context.
        audit_metadata (PMap[str, object]): Stored audit metadata.
    """

    _sealed: ClassVar[bool] = False

    tracing_context: PMap[str, object] = attrs.field(factory=pmap, converter=pmap, kw_only=True)
    audit_metadata: PMap[str, object] = attrs.field(factory=pmap, converter=pmap, kw_only=True)

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Prevent subclassing after sealing the Result type.

        Args:
            **kwargs (Any): Keyword arguments.

        Raises:
            TypeError: Raised when the operation fails.
        """
        if Result._sealed:
            origin = getattr(cls, '__origin__', None)
            gorg = getattr(cls, '_gorg', None)
            if origin is not Result and gorg is not Result:
                raise TypeError('Result is sealed')
        super().__init_subclass__(**kwargs)

    def __attrs_post_init__(self) -> None:
        """Enforce Result to be abstract.

        Raises:
            TypeError: Raised when the operation fails.
        """
        if type(self) is Result:
            raise TypeError('Result is abstract; use Success or Failure')

    def is_success(self) -> bool:
        """Return True when this Result is a success.

        Returns:
            bool: Computed result.
        """
        success_type, _ = _resolve_outcomes()
        return isinstance(self, success_type)

    def is_failure(self) -> bool:
        """Return True when this Result is a failure.

        Returns:
            bool: Computed result.
        """
        _, failure_type = _resolve_outcomes()
        return isinstance(self, failure_type)

    @property
    def error_chain(self) -> List[Exception]:
        """Return a list of chained exceptions for failures.

        Returns:
            List[Exception]: List of exceptions starting from the failure error.
        """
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
        """Return a copy with merged tracing context.

        Args:
            data (Mapping[str, object]): Tracing metadata to merge.

        Returns:
            Result[E, T]: New Result with merged tracing context.
        """
        merged = _merge(self.tracing_context, pmap(data))
        return cast('Result[E, T]', attrs.evolve(self, tracing_context=merged))

    def with_audit(self, data: Mapping[str, object]) -> 'Result[E, T]':
        """Return a copy with merged audit metadata.

        Args:
            data (Mapping[str, object]): Audit metadata to merge.

        Returns:
            Result[E, T]: New Result with merged audit metadata.
        """
        merged = _merge(self.audit_metadata, pmap(data))
        return cast('Result[E, T]', attrs.evolve(self, audit_metadata=merged))

    def map(self, f: Callable[[T], U]) -> 'Result[E, U]':
        """Map the success value while preserving metadata.

        Args:
            f (Callable[[T], U]): Mapping function for the success value.

        Returns:
            Result[E, U]: Mapped Result.
        """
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

    def flat_map(self, f: Callable[[T], 'Result[E, U]']) -> 'Result[E, U]':
        """Flat-map the success value and merge metadata.

        Args:
            f (Callable[[T], 'Result[E, U]']): Function returning a Result from the success value.

        Returns:
            Result[E, U]: Flattened Result with merged metadata.
        """
        success_type, failure_type = _resolve_outcomes()
        if isinstance(self, success_type):
            next_result = f(cast(Any, self).value)
            tracing = _merge(self.tracing_context, next_result.tracing_context)
            audit = _merge(self.audit_metadata, next_result.audit_metadata)
            return cast(
                'Result[E, U]',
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

    def map_error(self, f: Callable[[E], E2]) -> 'Result[E2, T]':
        """Map the error value while preserving metadata.

        Args:
            f (Callable[[E], E2]): Mapping function for the error value.

        Returns:
            Result[E2, T]: Result with mapped error type.
        """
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

    def or_else(self, f: Callable[[E], 'Result[E2, T]']) -> 'Result[E2, T]':
        """Replace a failure with another Result.

        Args:
            f (Callable[[E], 'Result[E2, T]']): Function producing a replacement Result.

        Returns:
            Result[E2, T]: Original success or replacement Result for failures.
        """
        success_type, failure_type = _resolve_outcomes()
        if isinstance(self, failure_type):
            next_result = f(cast(Any, self).error)
            tracing = _merge(self.tracing_context, next_result.tracing_context)
            audit = _merge(self.audit_metadata, next_result.audit_metadata)
            return cast(
                'Result[E2, T]',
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

    def fold(self, on_failure: Callable[[E], U], on_success: Callable[[T], U]) -> U:
        """Fold the Result into a single value.

        Args:
            on_failure (Callable[[E], U]): Function applied to error value.
            on_success (Callable[[T], U]): Function applied to success value.

        Returns:
            U: Folded value.
        """
        success_type, _ = _resolve_outcomes()
        if isinstance(self, success_type):
            return on_success(cast(Any, self).value)
        return on_failure(cast(Any, self).error)

    def unwrap(self) -> T:
        """Return the success value or raise UnwrapError.

        Returns:
            T: Success value.

        Raises:
            UnwrapError: If the Result is a failure.
        """
        success_type, _ = _resolve_outcomes()
        if isinstance(self, success_type):
            return cast(T, cast(Any, self).value)
        raise UnwrapError(self)

    def expect(self, message: str) -> T:
        """Return the success value or raise UnwrapError with a message.

        Args:
            message (str): Error message for failures.

        Returns:
            T: Success value.

        Raises:
            UnwrapError: If the Result is a failure.
        """
        success_type, _ = _resolve_outcomes()
        if isinstance(self, success_type):
            return cast(T, cast(Any, self).value)
        raise UnwrapError(self, message=message)

    @staticmethod
    def sequence(results: Iterable['Result[E, T]']) -> 'Result[E, List[T]]':
        """Sequence an iterable of Results into a Result of list.

        Args:
            results (Iterable['Result[E, T]']): Iterable of Result items.

        Returns:
            Result[E, List[T]]: Success with list of values or first Failure.
        """
        success_type, failure_type = _resolve_outcomes()
        success_ctor = cast(Any, success_type)
        failure_ctor = cast(Any, failure_type)
        values: List[T] = []
        tracing = pmap()
        audit = pmap()
        for result in results:
            tracing = _merge(tracing, result.tracing_context)
            audit = _merge(audit, result.audit_metadata)
            if isinstance(result, failure_type):
                return cast(
                    'Result[E, List[T]]',
                    failure_ctor(
                        cast(Any, result).error,
                        tracing_context=tracing,
                        audit_metadata=audit,
                    ),
                )
            values.append(cast(T, cast(Any, result).value))
        return cast(
            'Result[E, List[T]]',
            success_ctor(values, tracing_context=tracing, audit_metadata=audit),
        )

    @staticmethod
    def traverse(items: Iterable[U], f: Callable[[U], 'Result[E, T]']) -> 'Result[E, List[T]]':
        """Map items to Results and sequence them.

        Args:
            items (Iterable[U]): Iterable of input items.
            f (Callable[[U], 'Result[E, T]']): Function producing a Result for each item.

        Returns:
            Result[E, List[T]]: Success with list of values or first Failure.
        """
        return Result.sequence(f(item) for item in items)

    @classmethod
    def success(
        cls,
        value: T,
        *,
        tracing: Optional[Mapping[str, object]] = None,
        audit: Optional[Mapping[str, object]] = None,
    ) -> 'Result[E, T]':
        """Construct a Success Result with metadata.

        Args:
            value (T): Success value.
            tracing (Optional[Mapping[str, object]]): Optional tracing metadata.
            audit (Optional[Mapping[str, object]]): Optional audit metadata.

        Returns:
            Result[E, T]: Success Result instance.
        """
        success_type, _ = _resolve_outcomes()
        success_ctor = cast(Any, success_type)
        return cast(
            'Result[E, T]',
            success_ctor(
                value,
                tracing_context=pmap(tracing or {}),
                audit_metadata=pmap(audit or {}),
            ),
        )

    @classmethod
    def failure(
        cls,
        error: E,
        *,
        tracing: Optional[Mapping[str, object]] = None,
        audit: Optional[Mapping[str, object]] = None,
    ) -> 'Result[E, T]':
        """Construct a Failure Result with metadata.

        Args:
            error (E): Error value.
            tracing (Optional[Mapping[str, object]]): Optional tracing metadata.
            audit (Optional[Mapping[str, object]]): Optional audit metadata.

        Returns:
            Result[E, T]: Failure Result instance.
        """
        _, failure_type = _resolve_outcomes()
        failure_ctor = cast(Any, failure_type)
        return cast(
            'Result[E, T]',
            failure_ctor(
                error,
                tracing_context=pmap(tracing or {}),
                audit_metadata=pmap(audit or {}),
            ),
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_outcomes() -> Tuple[Type['Result[Any, Any]'], Type['Result[Any, Any]']]:
    """Resolve Success and Failure types with first-call caching.

    Uses a module-level cache to avoid repeated function-call overhead on
    hot paths (map, flat_map, unwrap, etc.).

    Returns:
        Tuple[Type['Result[Any, Any]'], Type['Result[Any, Any]']]: Success and failure types.
    """
    global _cached_outcomes  # noqa: PLW0603 - deliberate hot-path cache
    cached = _cached_outcomes
    from . import outcomes

    if cached is not None:
        cached_success, cached_failure = cached
        if cached_success is outcomes.Success and cached_failure is outcomes.Failure:
            return cached

    pair = (outcomes.Success, outcomes.Failure)
    _cached_outcomes = pair
    return pair


def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    """Merge two maps.

    Args:
        left (PMap[str, object]): Input left.
        right (PMap[str, object]): Input right.

    Returns:
        PMap[str, object]: Computed result.
    """
    return left.update(right)


def _next_error(error: Exception) -> Optional[Exception]:
    """Return next error.

    Args:
        error (Exception): Input error.

    Returns:
        Optional[Exception]: Computed result.
    """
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

_cached_outcomes = None  # type: Optional[Tuple[Type['Result[Any, Any]'], Type['Result[Any, Any]']]]

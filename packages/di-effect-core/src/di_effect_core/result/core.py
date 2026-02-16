"""Result[E, T] - exact algebra (ADR-023)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import ClassVar
from typing import Generic
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import TypeVar

from pyrsistent import pmap
from pyrsistent.typing import PMap
from typing_extensions import final

from di_effect_compat import attrs
from di_effect_core.constants import DEFAULT_MAX_RECURSION_DEPTH
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Result',
    'Success',
    'Failure',
    'UnwrapError',
    'is_result_instance',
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
        self.result = result
        detail = message or 'Attempted to unwrap Failure'
        super().__init__(f'{detail}: {result}')


@attrs.frozen
class Result(Generic[E, T]):
    """Result base type with tracing and audit metadata."""

    _sealed: ClassVar[bool] = False

    tracing_context: PMap[str, object] = attrs.field(factory=pmap, converter=pmap, kw_only=True)
    audit_metadata: PMap[str, object] = attrs.field(factory=pmap, converter=pmap, kw_only=True)

    def __init_subclass__(cls, **kwargs):
        if Result._sealed:
            origin = getattr(cls, '__origin__', None)
            gorg = getattr(cls, '_gorg', None)
            if origin is not Result and gorg is not Result:
                raise TypeError('Result is sealed')
        super().__init_subclass__(**kwargs)

    def __attrs_post_init__(self) -> None:
        if type(self) is Result:
            raise TypeError('Result is abstract; use Success or Failure')

    def is_success(self) -> bool:
        return isinstance(self, Success)

    def is_failure(self) -> bool:
        return isinstance(self, Failure)

    @property
    def error_chain(self) -> List[Exception]:
        if not isinstance(self, Failure):
            return []
        error = self.error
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
        merged = _merge(self.tracing_context, pmap(data))
        return attrs.evolve(self, tracing_context=merged)

    def with_audit(self, data: Mapping[str, object]) -> 'Result[E, T]':
        merged = _merge(self.audit_metadata, pmap(data))
        return attrs.evolve(self, audit_metadata=merged)

    def map(self, f: Callable[[T], U]) -> 'Result[E, U]':
        if isinstance(self, Success):
            return Success(
                f(self.value),
                tracing_context=self.tracing_context,
                audit_metadata=self.audit_metadata,
            )
        return Failure(
            self.error,
            tracing_context=self.tracing_context,
            audit_metadata=self.audit_metadata,
        )

    def flat_map(self, f: Callable[[T], 'Result[E, U]']) -> 'Result[E, U]':
        if isinstance(self, Success):
            next_result = f(self.value)
            tracing = _merge(self.tracing_context, next_result.tracing_context)
            audit = _merge(self.audit_metadata, next_result.audit_metadata)
            return attrs.evolve(next_result, tracing_context=tracing, audit_metadata=audit)
        return Failure(
            self.error,
            tracing_context=self.tracing_context,
            audit_metadata=self.audit_metadata,
        )

    def map_error(self, f: Callable[[E], E2]) -> 'Result[E2, T]':
        if isinstance(self, Failure):
            return Failure(
                f(self.error),
                tracing_context=self.tracing_context,
                audit_metadata=self.audit_metadata,
            )
        return Success(
            self.value,
            tracing_context=self.tracing_context,
            audit_metadata=self.audit_metadata,
        )  # type: ignore[arg-type]

    def or_else(self, f: Callable[[E], 'Result[E2, T]']) -> 'Result[E2, T]':
        if isinstance(self, Failure):
            next_result = f(self.error)
            tracing = _merge(self.tracing_context, next_result.tracing_context)
            audit = _merge(self.audit_metadata, next_result.audit_metadata)
            return attrs.evolve(next_result, tracing_context=tracing, audit_metadata=audit)
        return Success(
            self.value,
            tracing_context=self.tracing_context,
            audit_metadata=self.audit_metadata,
        )  # type: ignore[arg-type]

    def fold(self, on_failure: Callable[[E], U], on_success: Callable[[T], U]) -> U:
        if isinstance(self, Success):
            return on_success(self.value)
        return on_failure(self.error)

    def unwrap(self) -> T:
        if isinstance(self, Success):
            return self.value
        raise UnwrapError(self)

    def expect(self, message: str) -> T:
        if isinstance(self, Success):
            return self.value
        raise UnwrapError(self, message=message)

    @staticmethod
    def sequence(results: Iterable['Result[E, T]']) -> 'Result[E, List[T]]':
        values: List[T] = []
        tracing = pmap()
        audit = pmap()
        for result in results:
            tracing = _merge(tracing, result.tracing_context)
            audit = _merge(audit, result.audit_metadata)
            if isinstance(result, Failure):
                return Failure(result.error, tracing_context=tracing, audit_metadata=audit)
            values.append(result.value)
        return Success(values, tracing_context=tracing, audit_metadata=audit)

    @staticmethod
    def traverse(items: Iterable[U], f: Callable[[U], 'Result[E, T]']) -> 'Result[E, List[T]]':
        return Result.sequence(f(item) for item in items)

    @classmethod
    def success(
        cls,
        value: T,
        *,
        tracing: Optional[Mapping[str, object]] = None,
        audit: Optional[Mapping[str, object]] = None,
    ) -> 'Result[E, T]':
        return Success(
            value,
            tracing_context=pmap(tracing or {}),
            audit_metadata=pmap(audit or {}),
        )

    @classmethod
    def failure(
        cls,
        error: E,
        *,
        tracing: Optional[Mapping[str, object]] = None,
        audit: Optional[Mapping[str, object]] = None,
    ) -> 'Result[E, T]':
        return Failure(
            error,
            tracing_context=pmap(tracing or {}),
            audit_metadata=pmap(audit or {}),
        )


@final
@attrs.frozen
class Success(Result[E, T]):
    """Successful Result."""

    value: T = attrs.field()


@final
@attrs.frozen
class Failure(Result[E, T]):
    """Failed Result."""

    error: E = attrs.field()


def is_result_instance(value: object) -> bool:
    return type(value) in (Success, Failure)


# ============================================================================
# Private Helpers
# ============================================================================


def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    return left.update(right)


def _next_error(error: Exception) -> Optional[Exception]:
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

Result._sealed = True

"""Result base type and core combinators.

Responsibility: Define Result and shared combinator behavior.
Usage: Use Result as the base for Success and Failure.
Boundary: No IO or effect execution.
"""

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

from di_effect_compat import attrs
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
        success_type, _ = _resolve_outcomes()
        return isinstance(self, success_type)

    def is_failure(self) -> bool:
        _, failure_type = _resolve_outcomes()
        return isinstance(self, failure_type)

    @property
    def error_chain(self) -> List[Exception]:
        _, failure_type = _resolve_outcomes()
        if not isinstance(self, failure_type):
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
        success_type, failure_type = _resolve_outcomes()
        if isinstance(self, success_type):
            return success_type(
                f(self.value),
                tracing_context=self.tracing_context,
                audit_metadata=self.audit_metadata,
            )
        return failure_type(
            self.error,
            tracing_context=self.tracing_context,
            audit_metadata=self.audit_metadata,
        )

    def flat_map(self, f: Callable[[T], 'Result[E, U]']) -> 'Result[E, U]':
        success_type, failure_type = _resolve_outcomes()
        if isinstance(self, success_type):
            next_result = f(self.value)
            tracing = _merge(self.tracing_context, next_result.tracing_context)
            audit = _merge(self.audit_metadata, next_result.audit_metadata)
            return attrs.evolve(next_result, tracing_context=tracing, audit_metadata=audit)
        return failure_type(
            self.error,
            tracing_context=self.tracing_context,
            audit_metadata=self.audit_metadata,
        )

    def map_error(self, f: Callable[[E], E2]) -> 'Result[E2, T]':
        success_type, failure_type = _resolve_outcomes()
        if isinstance(self, failure_type):
            return failure_type(
                f(self.error),
                tracing_context=self.tracing_context,
                audit_metadata=self.audit_metadata,
            )
        return success_type(
            self.value,
            tracing_context=self.tracing_context,
            audit_metadata=self.audit_metadata,
        )  # type: ignore[arg-type]

    def or_else(self, f: Callable[[E], 'Result[E2, T]']) -> 'Result[E2, T]':
        success_type, failure_type = _resolve_outcomes()
        if isinstance(self, failure_type):
            next_result = f(self.error)
            tracing = _merge(self.tracing_context, next_result.tracing_context)
            audit = _merge(self.audit_metadata, next_result.audit_metadata)
            return attrs.evolve(next_result, tracing_context=tracing, audit_metadata=audit)
        return success_type(
            self.value,
            tracing_context=self.tracing_context,
            audit_metadata=self.audit_metadata,
        )  # type: ignore[arg-type]

    def fold(self, on_failure: Callable[[E], U], on_success: Callable[[T], U]) -> U:
        success_type, _ = _resolve_outcomes()
        if isinstance(self, success_type):
            return on_success(self.value)
        return on_failure(self.error)

    def unwrap(self) -> T:
        success_type, _ = _resolve_outcomes()
        if isinstance(self, success_type):
            return self.value
        raise UnwrapError(self)

    def expect(self, message: str) -> T:
        success_type, _ = _resolve_outcomes()
        if isinstance(self, success_type):
            return self.value
        raise UnwrapError(self, message=message)

    @staticmethod
    def sequence(results: Iterable['Result[E, T]']) -> 'Result[E, List[T]]':
        success_type, failure_type = _resolve_outcomes()
        values: List[T] = []
        tracing = pmap()
        audit = pmap()
        for result in results:
            tracing = _merge(tracing, result.tracing_context)
            audit = _merge(audit, result.audit_metadata)
            if isinstance(result, failure_type):
                return failure_type(result.error, tracing_context=tracing, audit_metadata=audit)
            values.append(result.value)
        return success_type(values, tracing_context=tracing, audit_metadata=audit)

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
        success_type, _ = _resolve_outcomes()
        return success_type(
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
        _, failure_type = _resolve_outcomes()
        return failure_type(
            error,
            tracing_context=pmap(tracing or {}),
            audit_metadata=pmap(audit or {}),
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_outcomes():
    from di_effect_core.result import outcomes

    return outcomes.Success, outcomes.Failure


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


# 03.06 - Core Type Implementation Appendix

- **Document Series**: 03 Implementation Guide (Appendix)
- **Parent**: [01_CORE_TYPES_IMPLEMENTATION.md](01_CORE_TYPES_IMPLEMENTATION.md)
- **Status**: Complete
- **Last Updated**: 2026-02-21
- **Reference map**:
  [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)

---

## 3. result/core.py

> **Section Goal**: Implement the type-safe Result[E, T] monad, provide
> map/flat_map/map_error/or_else/fold and sequence/traverse combinators, and define Safe boundaries
> and observability metadata semantics.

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

F = TypeVar("F", bound=Exception)
U = TypeVar("U")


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

    def with_tracing(self, data: PMap[str, object]) -> "Result[E, T]":
        return evolve(self, tracing_context=_merge(self.tracing_context, data))

    def with_audit(self, data: PMap[str, object]) -> "Result[E, T]":
        return evolve(self, audit_metadata=_merge(self.audit_metadata, data))

    def map(self, f: Callable[[T], U]) -> "Result[E, U]":
        if isinstance(self, Success):
            return evolve(self, value=f(self.value))
        return self

    def flat_map(self, f: Callable[[T], "Result[E, U]"]) -> "Result[E, U]":
        if isinstance(self, Success):
            next_result = f(self.value)
            return evolve(
                next_result,
                tracing_context=_merge(
                    self.tracing_context, next_result.tracing_context
                ),
                audit_metadata=_merge(self.audit_metadata, next_result.audit_metadata),
            )
        return self

    def map_error(self, f: Callable[[E], F]) -> "Result[F, T]":
        if isinstance(self, Failure):
            return evolve(self, error=f(self.error))
        return self

    def or_else(self, f: Callable[[E], "Result[F, T]"]) -> "Result[F, T]":
        if isinstance(self, Failure):
            next_result = f(self.error)
            return evolve(
                next_result,
                tracing_context=_merge(
                    self.tracing_context, next_result.tracing_context
                ),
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

U = TypeVar("U")


def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    return left.update(right)


@frozen(slots=True)
class Result(Generic[E, T]):
    tracing_context: PMap[str, object] = field(factory=pmap, converter=pmap)
    audit_metadata: PMap[str, object] = field(factory=pmap, converter=pmap)

    @classmethod
    def sequence(cls, results: Iterable["Result[E, T]"]) -> "Result[E, List[T]]":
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
    def traverse(
        cls, items: Iterable[U], f: Callable[[U], "Result[E, T]"]
    ) -> "Result[E, List[T]]":
        return cls.sequence([f(item) for item in items])


@frozen(slots=True)
class Success(Result[E, T]):
    value: T


@frozen(slots=True)
class Failure(Result[E, T]):
    error: E
```

Safe boundaries (attempt/safe/map_safe/flat_map_safe) live in `di_effect_core.result.safe`.
Extension combinators (map_or/map_or_else, apply, zip/zip_with, swap, ensure, inspect\_\*) live in
`di_effect_core.result.extensions` and do not enter the core namespace. `swap` only applies when the
Success value is an Exception to preserve the E: Exception constraint.

---

## 5. computation.py

> **Section Goal**: Implement Computation[R, E, T] (Layer 2), combine Effect and dependency
> analysis, extract dependencies via inspect.signature, and apply ADR-008 caching optimization.

**ADR-002**: Layer 2 - policy wrapper over Effect + dependency metadata + extensions

```python
"""Computation[R, E, T] - Effect with dependency metadata + extensions."""

from typing import (
    Any,
    Callable,
    Dict,
    Generic,
    Mapping,
    Optional,
    Tuple,
    TypeVar,
    Union,
)
import inspect
import di_effect_compat.attrs as attrs
from di_effect_compat.attrs import frozen, field
from di_effect_compat.cache import cached_property, cache  # ADR-008
from di_effect_compat.map_backend import (
    MapBackend,
    MapBackendSelection,
    map_backend,
    select_map_backend,
)
from di_effect_core.runtime.effect import Effect
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result, is_result_instance
from di_effect_core.types import R, E, T

U = TypeVar("U")


@cache  # ADR-008: reflection caching (targets in guides/perf/01_BENCHMARKS.md)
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
        factory=lambda: select_map_backend("auto"),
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
        diagnostics_level: str = "summary",
        diagnostics: Optional[Mapping[str, Any]] = None,
        map_backend_selection: Optional[MapBackendSelection] = None,
    ) -> "Computation[Dict[str, Any], E, T]":
        def _run(ctx: Dict[str, Any]) -> Result[E, T]:
            value = fn(**ctx)
            if not is_result_instance(value):
                raise ContractError("Computation must return Result")
            return value

        comp = cls(
            fn=fn, effect=Effect(_run), map_backend_selection=map_backend_selection
        )
        mode = _normalize_marker_mode(strict)
        if mode == _MARKER_MODE_STRICT:
            comp.require_markers(
                diagnostics_level=diagnostics_level, diagnostics=diagnostics
            )
        elif mode == _MARKER_MODE_WARN:
            comp.warn_markers(
                diagnostics_level=diagnostics_level, diagnostics=diagnostics
            )
        return comp

    @cached_property  # ADR-008: lazy + cached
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
            if name in ("self", "cls"):
                continue
            if param.kind in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
            ):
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

    def map(self, f: Callable[[T], U]) -> "Computation[R, E, U]":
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

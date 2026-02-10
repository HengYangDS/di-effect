"""Computation[R, E, T] - Effect with dependency metadata."""

import inspect
from typing import Any
from typing import Callable
from typing import Dict
from typing import Generic
from typing import Tuple
from typing import TypeVar
from typing import Union

import di_effect_compat.patches as attrs
from di_effect_compat.patches import cache
from di_effect_compat.patches import cached_property
from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import map_backend
from di_effect_core.effect import Effect
from di_effect_core.result.core import Result
from di_effect_core.result.core import is_result_instance
from di_effect_core.types import E
from di_effect_core.types import R
from di_effect_core.types import T
from di_effect_core.typing_utils import PRIMITIVE_TYPES
from di_effect_core.typing_utils import get_type_hints_cached
from di_effect_core.validation import ValidationReport
from di_effect_core.validation import issue

U = TypeVar('U')


@cache
def _cached_signature(fn: Callable) -> inspect.Signature:
    return inspect.signature(fn)


@attrs.frozen(slots=False)
class Computation(Generic[R, E, T]):
    """Computation wraps a function with dependency metadata."""

    _fn: Callable[..., Union[T, Result[E, T]]]
    effect: Effect[R, E, T]
    metadata: MapBackend = attrs.field(factory=map_backend)
    policies: Tuple[Any, ...] = ()
    hooks: Tuple[Any, ...] = ()

    @classmethod
    def from_function(cls, fn: Callable[..., Union[T, Result[E, T]]]) -> 'Computation[Dict[str, Any], E, T]':
        def _run(ctx: Dict[str, Any]) -> Result[E, T]:
            value = fn(**ctx)
            if is_result_instance(value):
                return value
            return Result.success(value)
        return cls(fn=fn, effect=Effect(_run))

    @cached_property
    def dep(self) -> MapBackend:
        sig = _cached_signature(self._fn)
        hints = get_type_hints_cached(self._fn)

        dep_map = map_backend()
        for name, param in sig.parameters.items():
            if name in ('self', 'cls'):
                continue
            if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
                continue
            if name not in hints:
                continue

            param_type = hints[name]
            if param_type in PRIMITIVE_TYPES:
                continue

            dep_map = dep_map.set(name, param_type)

        return dep_map

    def validate_dependencies(self) -> ValidationReport:
        """Validate dependency annotations without changing runtime behavior."""
        sig = _cached_signature(self._fn)
        hints = get_type_hints_cached(self._fn)
        issues = []

        for name, param in sig.parameters.items():
            if name in ('self', 'cls'):
                continue
            if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
                continue

            if name not in hints:
                issues.append(
                    issue(
                        f"Missing type annotation for parameter '{name}'.",
                        code='DI-COMP-DEP-001',
                        path=('deps', name),
                        level='warning',
                        key=name,
                        meta={'parameter': name},
                    )
                )
                continue

            param_type = hints[name]
            if param_type in PRIMITIVE_TYPES:
                issues.append(
                    issue(
                        f"Primitive type '{param_type.__name__}' for parameter '{name}' is not injected.",
                        code='DI-COMP-DEP-002',
                        path=('deps', name),
                        level='warning',
                        key=name,
                        meta={'parameter': name, 'type': str(param_type)},
                    )
                )

        return ValidationReport(tuple(issues))

    def map(self, f: Callable[[T], U]) -> 'Computation[R, E, U]':
        def mapped(**resolved_dependencies: Any) -> Result[E, U]:
            value = self._fn(**resolved_dependencies)
            if is_result_instance(value):
                return value.map(f)
            return Result.success(f(value))
        mapped_comp = Computation.from_function(mapped)
        return attrs.evolve(
            mapped_comp,
            metadata=self.metadata,
            policies=self.policies,
            hooks=self.hooks,
        )


__all__ = [
    'Computation',
]

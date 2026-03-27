"""Computation type with dependency metadata.

Responsibility: Represent effects that carry dependency annotations so semantics stay explicit.
Usage: Use to declare computations with DI metadata.
Boundary: No execution; relies on injector runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
import warnings
from typing import Any
from typing import Callable
from typing import Dict
from typing import Generic
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import TypeVar
from typing import cast

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import MapBackendSelection
from di_effect_compat.map_backend import map_backend
from di_effect_compat.map_backend import select_map_backend
from di_effect_core.computation._shared import _MARKER_MODE_STRICT
from di_effect_core.computation._shared import _MARKER_MODE_WARN
from di_effect_core.computation._shared import _cached_signature
from di_effect_core.computation._shared import _dependency_contract_error
from di_effect_core.computation._shared import _format_dependency_contract_error
from di_effect_core.computation._shared import _infer_dep_map
from di_effect_core.computation._shared import _marker_coverage
from di_effect_core.computation._shared import _normalize_marker_mode
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.markers.kinds import KIND_CONFIG
from di_effect_core.markers.kinds import KIND_INJECT
from di_effect_core.markers.kinds import KIND_PARAM
from di_effect_core.markers.kinds import KIND_UNMARKED
from di_effect_core.markers.kinds import KIND_VALUE
from di_effect_core.markers.spec import parse_param_annotation
from di_effect_core.result.base import Result
from di_effect_core.result.result_predicates import is_result_instance
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E
from di_effect_core.types import R
from di_effect_core.types import T
from di_effect_core.typing.type_hints import PRIMITIVE_TYPES
from di_effect_core.typing.type_hints import get_type_hints_cached

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Computation',
]

# ============================================================================
# Types and Constants
# ============================================================================

U = TypeVar('U')
_DEFAULT_MAP_BACKEND_MODE = 'auto'

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen(slots=False)
class Computation(Generic[R, E, T]):
    """Computation wraps a function with dependency metadata.

    Attributes:
        effect (Effect[R, E, T]): Stored effect.
        metadata (MapBackend): Stored metadata.
        map_backend_selection (Optional[MapBackendSelection]): Stored map backend selection.
        policies (Tuple[Any, ...]): Stored policies.
        hooks (Tuple[Any, ...]): Stored hooks.
        dep (MapBackend): Stored dep.
    """

    _fn: Callable[..., Result[E, T]]
    effect: Effect[R, E, T]
    metadata: MapBackend = attrs.field(factory=map_backend)
    map_backend_selection: Optional[MapBackendSelection] = attrs.field(
        factory=lambda: select_map_backend(_DEFAULT_MAP_BACKEND_MODE),
        kw_only=True,
        repr=False,
    )
    policies: Tuple[Any, ...] = ()
    hooks: Tuple[Any, ...] = ()
    dep: MapBackend = attrs.field(init=False, repr=False)

    @classmethod
    def from_function(
        cls,
        fn: Callable[..., Result[E, T]],
        *,
        strict: Any = True,
        diagnostics_level: str = 'summary',
        diagnostics: Optional[Mapping[str, Any]] = None,
        map_backend_selection: Optional[MapBackendSelection] = None,
    ) -> 'Computation[Dict[str, Any], E, T]':
        """Create a Computation from a Result-returning callable.

        Args:
            fn (Callable[..., Result[E, T]]): Callable returning a Result.
            strict (Any): Marker enforcement mode (truthy/falsey or "warn").
            diagnostics_level (str): Diagnostics verbosity ("summary" or "debug").
            diagnostics (Optional[Mapping[str, Any]]): Optional extra diagnostic context.
            map_backend_selection (Optional[MapBackendSelection]): Optional MapBackend selection override.

        Returns:
            Computation[Dict[str, Any], E, T]: Computation wrapping the callable.

        Notes:
            Enforces marker contracts based on the strict mode.
        """

        def _run(ctx: Dict[str, Any]) -> Result[E, T]:
            value = fn(**ctx)
            if not is_result_instance(value):
                raise ContractError('Computation must return Result')
            return value

        init_kwargs = {}
        if map_backend_selection is not None:
            init_kwargs['map_backend_selection'] = map_backend_selection
        comp = cls(
            fn=fn,
            effect=Effect(_run),
            **init_kwargs,
        )
        mode = _normalize_marker_mode(strict)
        if mode == _MARKER_MODE_STRICT:
            comp.require_markers(diagnostics_level=diagnostics_level, diagnostics=diagnostics)
        elif mode == _MARKER_MODE_WARN:
            comp.warn_markers(diagnostics_level=diagnostics_level, diagnostics=diagnostics)
        return cast('Computation[Dict[str, Any], E, T]', comp)

    @classmethod
    def from_pure(
        cls,
        fn: Callable[..., T],
        *,
        map_backend_selection: Optional[MapBackendSelection] = None,
    ) -> 'Computation[Dict[str, Any], E, T]':
        """Create a Computation from a pure callable.

        Args:
            fn (Callable[..., T]): Callable returning a raw value.
            map_backend_selection (Optional[MapBackendSelection]): Optional MapBackend selection override.

        Returns:
            Computation[Dict[str, Any], E, T]: Computation that wraps the callable in a Success Result.
        """

        def _run(ctx: Dict[str, Any]) -> Result[E, T]:
            return Result.success(fn(**ctx))

        init_kwargs = {}
        if map_backend_selection is not None:
            init_kwargs['map_backend_selection'] = map_backend_selection
        comp = cls(
            fn=fn,
            effect=Effect(_run),
            **init_kwargs,
        )
        return cast('Computation[Dict[str, Any], E, T]', comp)

    def __attrs_post_init__(self) -> None:
        """Normalize map backend selection and inferred dependencies."""
        selection = self.map_backend_selection
        if selection is None:
            selection = select_map_backend(_DEFAULT_MAP_BACKEND_MODE)
            object.__setattr__(self, 'map_backend_selection', selection)
        metadata = map_backend(self.metadata.to_dict(), selection=selection)
        object.__setattr__(self, 'metadata', metadata)
        object.__setattr__(self, 'dep', _infer_dep_map(self._fn, selection=selection))

    def require_markers(
        self,
        *,
        diagnostics_level: str = 'summary',
        diagnostics: Optional[Mapping[str, Any]] = None,
    ) -> None:
        """Raise ContractError if dependency annotations are invalid.

        Args:
            diagnostics_level (str): Diagnostics verbosity ("summary" or "debug").
            diagnostics (Optional[Mapping[str, Any]]): Optional extra diagnostic context.

        Raises:
            _dependency_contract_error: When dependency annotations are invalid.
        """
        report = self.validate_dependencies()
        if report.ok:
            return
        diagnostic_payload = None
        if diagnostics_level == 'debug':
            diagnostic_payload = {
                'report': report.to_dict(),
                'markers': _marker_coverage(self._fn),
            }
            if diagnostics:
                diagnostic_payload.update(diagnostics)
        raise _dependency_contract_error(self._fn, report, diagnostics=diagnostic_payload)

    def warn_markers(
        self,
        *,
        diagnostics_level: str = 'summary',
        diagnostics: Optional[Mapping[str, Any]] = None,
    ) -> ValidationReport:
        """Warn when dependency annotations are invalid.

        Args:
            diagnostics_level (str): Diagnostics verbosity ("summary" or "debug").
            diagnostics (Optional[Mapping[str, Any]]): Optional extra diagnostic context.

        Returns:
            ValidationReport: ValidationReport describing missing or invalid markers.
        """
        report = self.validate_dependencies()
        if report.ok:
            return report
        message = _format_dependency_contract_error(self._fn, report)
        if diagnostics_level == 'debug':
            coverage = _marker_coverage(self._fn)
            message = '{base}\nMarker coverage: {marked}/{total} ({pct:.1f}%)'.format(
                base=message,
                marked=coverage['marked'],
                total=coverage['total'],
                pct=coverage['coverage'] * 100.0,
            )
            if diagnostics:
                message = '{base}\nDiagnostics: {extra}'.format(
                    base=message,
                    extra=dict(diagnostics),
                )
        warnings.warn(message, RuntimeWarning, stacklevel=2)
        return report

    def marker_coverage(self) -> dict:
        """Return dependency marker coverage statistics.

        Returns:
            dict: Computed result.
        """
        return _marker_coverage(self._fn)

    def validate_dependencies(self) -> ValidationReport:
        """Validate dependency annotations without changing runtime behavior.

        Returns:
            ValidationReport: ValidationReport describing missing or invalid markers.
        """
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
            spec = parse_param_annotation(name, param_type)
            if spec.kind == KIND_UNMARKED:
                issues.append(
                    issue(
                        f"Parameter '{name}' requires an explicit dependency marker.",
                        code='DI-COMP-DEP-002',
                        path=('deps', name),
                        level='warning',
                        key=name,
                        meta={'parameter': name},
                    )
                )
                continue

            if spec.kind == KIND_INJECT:
                if spec.target is None:
                    issues.append(
                        issue(
                            f"Inject marker for parameter '{name}' requires a type argument.",
                            code='DI-COMP-DEP-003',
                            path=('deps', name),
                            level='warning',
                            key=name,
                            meta={'parameter': name},
                        )
                    )
                    continue
                if spec.target in PRIMITIVE_TYPES:
                    issues.append(
                        issue(
                            f"Primitive type '{spec.target.__name__}' should use Value/ConfigKey.",
                            code='DI-COMP-DEP-004',
                            path=('deps', name),
                            level='warning',
                            key=name,
                            meta={'parameter': name, 'type': str(spec.target)},
                        )
                    )
                    continue

            if spec.lazy and spec.kind in (
                KIND_PARAM,
                KIND_VALUE,
                KIND_CONFIG,
            ):
                issues.append(
                    issue(
                        f"Lazy marker for parameter '{name}' is only supported with Inject.",
                        code='DI-COMP-DEP-005',
                        path=('deps', name),
                        level='warning',
                        key=name,
                        meta={'parameter': name},
                    )
                )

        return ValidationReport(tuple(issues))

    def map(self, f: Callable[[T], U]) -> 'Computation[R, E, U]':
        """Map the underlying effect while preserving metadata.

        Args:
            f (Callable[[T], U]): Mapping function for the success value.

        Returns:
            Computation[R, E, U]: New Computation with mapped effect.
        """
        mapped_effect = self.effect.map(f)
        updated = attrs.evolve(
            self,
            effect=mapped_effect,
            metadata=self.metadata,
            policies=self.policies,
            hooks=self.hooks,
        )
        return cast('Computation[R, E, U]', updated)

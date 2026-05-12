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
from typing import TYPE_CHECKING
from typing import Callable
from typing import Dict
from typing import Generic
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import TypeVar
from typing import cast

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import MapBackendSelection
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_compat.runtime.map_backend import select_map_backend
from di_effect_core.computation.marker_contracts import MARKER_MODE_STRICT
from di_effect_core.computation.marker_contracts import MARKER_MODE_WARN
from di_effect_core.computation.marker_contracts import build_dependency_contract_error
from di_effect_core.computation.marker_contracts import cached_signature
from di_effect_core.computation.marker_contracts import format_dependency_contract_error
from di_effect_core.computation.marker_contracts import infer_dependency_map
from di_effect_core.computation.marker_contracts import marker_coverage
from di_effect_core.computation.marker_contracts import normalize_marker_mode
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.markers.kinds import KIND_CONFIG
from di_effect_core.markers.kinds import KIND_INJECT
from di_effect_core.markers.kinds import KIND_PARAM
from di_effect_core.markers.kinds import KIND_UNMARKED
from di_effect_core.markers.kinds import KIND_VALUE
from di_effect_core.markers.spec import parse_param_annotation
from di_effect_core.result.base import Result
from di_effect_core.result.predicates import is_result_instance
from di_effect_core.runtime.effect import Effect
from di_effect_core.types import E
from di_effect_core.types import R
from di_effect_core.types import T
from di_effect_core.typing.type_hints import PRIMITIVE_TYPES
from di_effect_core.typing.type_hints import get_type_hints_cached

# ============================================================================
# Types and Constants
# ============================================================================

_U = TypeVar('_U')
_DEFAULT_MAP_BACKEND_MODE = 'auto'

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen(slots=False)
class Computation(Generic[R, E, T]):
    """Computation wraps a function with dependency metadata."""

    _fn: Callable[..., object]
    effect: Effect[R, E, T]
    metadata: MapBackend = attrs.field(factory=map_backend)
    map_backend_selection: Optional[MapBackendSelection] = attrs.field(
        factory=lambda: select_map_backend(_DEFAULT_MAP_BACKEND_MODE),
        kw_only=True,
        repr=False,
    )
    policies: Tuple[object, ...] = ()
    hooks: Tuple[object, ...] = ()
    dep: MapBackend = attrs.field(init=False, repr=False)

    if TYPE_CHECKING:

        def __init__(
            self,
            fn: Callable[..., object],
            effect: Effect[R, E, T],
            metadata: MapBackend = ...,
            *,
            map_backend_selection: Optional[MapBackendSelection] = ...,
            policies: Tuple[object, ...] = ...,
            hooks: Tuple[object, ...] = ...,
        ) -> None:
            """Initialize Computation."""
            ...

    @classmethod
    def from_function(
        cls,
        fn: Callable[..., Result[E, T]],
        *,
        strict: object = True,
        diagnostics_level: str = 'summary',
        diagnostics: Optional[Mapping[str, object]] = None,
        map_backend_selection: Optional[MapBackendSelection] = None,
    ) -> 'Computation[Dict[str, object], E, T]':
        """Create a Computation from a Result-returning callable."""

        def _run(ctx: Dict[str, object]) -> Result[E, T]:
            value = fn(**ctx)
            if not is_result_instance(value):
                raise ContractError('Computation must return Result')
            return value

        if map_backend_selection is None:
            comp = cls(fn=fn, effect=Effect(_run))
        else:
            comp = cls(
                fn=fn,
                effect=Effect(_run),
                map_backend_selection=map_backend_selection,
            )
        mode = normalize_marker_mode(strict)
        if mode == MARKER_MODE_STRICT:
            comp.require_markers(diagnostics_level=diagnostics_level, diagnostics=diagnostics)
        elif mode == MARKER_MODE_WARN:
            comp.warn_markers(diagnostics_level=diagnostics_level, diagnostics=diagnostics)
        return cast('Computation[Dict[str, object], E, T]', comp)

    @classmethod
    def from_pure(
        cls,
        fn: Callable[..., T],
        *,
        map_backend_selection: Optional[MapBackendSelection] = None,
    ) -> 'Computation[Dict[str, object], E, T]':
        """Create a Computation from a pure callable."""

        def _run(ctx: Dict[str, object]) -> Result[E, T]:
            return cast('Result[E, T]', Result.success(fn(**ctx)))

        if map_backend_selection is None:
            comp = cls(fn=fn, effect=Effect(_run))
        else:
            comp = cls(
                fn=fn,
                effect=Effect(_run),
                map_backend_selection=map_backend_selection,
            )
        return cast('Computation[Dict[str, object], E, T]', comp)

    def __attrs_post_init__(self) -> None:
        """Normalize map backend selection and inferred dependencies."""
        selection = self.map_backend_selection
        if selection is None:
            selection = select_map_backend(_DEFAULT_MAP_BACKEND_MODE)
            object.__setattr__(self, 'map_backend_selection', selection)
        metadata = map_backend(self.metadata.to_dict(), selection=selection)
        object.__setattr__(self, 'metadata', metadata)
        object.__setattr__(self, 'dep', infer_dependency_map(self._fn, selection=selection))

    def require_markers(
        self,
        *,
        diagnostics_level: str = 'summary',
        diagnostics: Optional[Mapping[str, object]] = None,
    ) -> None:
        """Raise ContractError if dependency annotations are invalid."""
        report = self.validate_dependencies()
        if report.ok:
            return
        diagnostic_payload: Optional[Dict[str, object]] = None
        if diagnostics_level == 'debug':
            diagnostic_payload = {
                'report': report.to_dict(),
                'markers': marker_coverage(self._fn),
            }
            if diagnostics:
                diagnostic_payload.update(diagnostics)
        raise build_dependency_contract_error(
            self._fn,
            report,
            diagnostics=diagnostic_payload,
        )

    def warn_markers(
        self,
        *,
        diagnostics_level: str = 'summary',
        diagnostics: Optional[Mapping[str, object]] = None,
    ) -> ValidationReport:
        """Warn when dependency annotations are invalid."""
        report = self.validate_dependencies()
        if report.ok:
            return report
        message = format_dependency_contract_error(self._fn, report)
        if diagnostics_level == 'debug':
            coverage = marker_coverage(self._fn)
            message = '{base}\nMarker coverage: {marked}/{total} ({pct:.1f}%)'.format(
                base=message,
                marked=coverage['marked'],
                total=coverage['total'],
                pct=coverage['coverage'] * 100.0,
            )
            if diagnostics:
                message = f'{message}\nDiagnostics: {dict(diagnostics)}'
        warnings.warn(message, RuntimeWarning, stacklevel=2)
        return report

    def marker_coverage(self) -> dict:
        """Return dependency marker coverage statistics."""
        return marker_coverage(self._fn)

    def validate_dependencies(self) -> ValidationReport:
        """Validate dependency annotations without changing runtime behavior."""
        sig = cached_signature(self._fn)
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
                target = spec.target
                if target is None:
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
                if target in PRIMITIVE_TYPES:
                    target_type = cast(type, target)
                    issues.append(
                        issue(
                            f"Primitive type '{target_type.__name__}' should use Value/ConfigKey.",
                            code='DI-COMP-DEP-004',
                            path=('deps', name),
                            level='warning',
                            key=name,
                            meta={'parameter': name, 'type': str(target_type)},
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

    def map(self, f: Callable[[T], _U]) -> 'Computation[R, E, _U]':
        """Map the underlying effect while preserving metadata."""
        mapped_effect = self.effect.map(f)
        updated = attrs.evolve(
            self,
            effect=mapped_effect,
            metadata=self.metadata,
            policies=self.policies,
            hooks=self.hooks,
        )
        return cast('Computation[R, E, _U]', updated)

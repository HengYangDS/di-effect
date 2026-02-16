"""Computation[R, E, T] - Effect with dependency metadata."""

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

from di_effect_compat import attrs
from di_effect_compat.cache import cache
from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import map_backend
from di_effect_core import markers
from di_effect_core.effect import Effect
from di_effect_core.exceptions import ContractError
from di_effect_core.lazy import Lazy
from di_effect_core.result.core import Result
from di_effect_core.result.core import is_result_instance
from di_effect_core.types import E
from di_effect_core.types import R
from di_effect_core.types import T
from di_effect_core.typing_utils import PRIMITIVE_TYPES
from di_effect_core.typing_utils import get_type_hints_cached
from di_effect_core.validation import ValidationIssue
from di_effect_core.validation import ValidationReport
from di_effect_core.validation import issue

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

_MARKER_FIX_HINTS = {
    'DI-COMP-DEP-001': 'Fix: add a type annotation and wrap with Param[...] or Inject[...].',
    'DI-COMP-DEP-002': 'Fix: wrap the annotation with Inject[...], Param[...], Value[...], or ConfigKey[...].',
    'DI-COMP-DEP-003': 'Fix: use Inject[Type] with a concrete type.',
    'DI-COMP-DEP-004': 'Fix: use Value[...] or ConfigKey[...] for primitive types.',
    'DI-COMP-DEP-005': 'Fix: use Lazy[Inject[T]] for lazy dependencies.',
}

_MARKER_MODE_OFF = 'off'
_MARKER_MODE_WARN = 'warn'
_MARKER_MODE_STRICT = 'strict'

# ============================================================================
# Public API
# ============================================================================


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
        diagnostics_level: str = 'summary',
        diagnostics: Optional[Mapping[str, Any]] = None,
    ) -> 'Computation[Dict[str, Any], E, T]':
        def _run(ctx: Dict[str, Any]) -> Result[E, T]:
            value = fn(**ctx)
            if not is_result_instance(value):
                raise ContractError('Computation must return Result')
            return value

        comp = cls(fn=fn, effect=Effect(_run))
        mode = _normalize_marker_mode(strict)
        if mode == _MARKER_MODE_STRICT:
            comp.require_markers(diagnostics_level=diagnostics_level, diagnostics=diagnostics)
        elif mode == _MARKER_MODE_WARN:
            comp.warn_markers(diagnostics_level=diagnostics_level, diagnostics=diagnostics)
        return cast('Computation[Dict[str, Any], E, T]', comp)

    @classmethod
    def from_pure(cls, fn: Callable[..., T]) -> 'Computation[Dict[str, Any], E, T]':
        def _run(ctx: Dict[str, Any]) -> Result[E, T]:
            return Result.success(fn(**ctx))

        comp = cls(fn=fn, effect=Effect(_run))
        return cast('Computation[Dict[str, Any], E, T]', comp)

    def __attrs_post_init__(self) -> None:
        object.__setattr__(self, 'dep', _infer_dep_map(self._fn))

    def require_markers(
        self,
        *,
        diagnostics_level: str = 'summary',
        diagnostics: Optional[Mapping[str, Any]] = None,
    ) -> None:
        """Raise ContractError if dependency annotations are invalid."""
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
        """Warn when dependency annotations are invalid."""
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
        """Return dependency marker coverage statistics."""
        return _marker_coverage(self._fn)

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
            spec = markers.parse_param_annotation(name, param_type)
            if spec.kind == markers.KIND_UNMARKED:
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

            if spec.kind == markers.KIND_INJECT:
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
                markers.KIND_PARAM,
                markers.KIND_VALUE,
                markers.KIND_CONFIG,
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
        mapped_effect = self.effect.map(f)
        updated = attrs.evolve(
            self,
            effect=mapped_effect,
            metadata=self.metadata,
            policies=self.policies,
            hooks=self.hooks,
        )
        return cast('Computation[R, E, U]', updated)


# ============================================================================
# Private Helpers
# ============================================================================


@cache
def _cached_signature(fn: Callable) -> inspect.Signature:
    return inspect.signature(fn)


def _infer_dep_map(fn: Callable[..., Any]) -> MapBackend:
    sig = _cached_signature(fn)
    hints = get_type_hints_cached(fn)

    dep_map = map_backend()
    for name, param in sig.parameters.items():
        if name in ('self', 'cls'):
            continue
        if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        if name not in hints:
            continue

        param_type = hints[name]
        spec = markers.parse_param_annotation(name, param_type)
        if spec.kind not in (markers.KIND_INJECT, markers.KIND_VALUE, markers.KIND_CONFIG):
            continue

        target = spec.target
        if spec.kind == markers.KIND_INJECT and spec.lazy and isinstance(target, type):
            target = Lazy[target]  # type: ignore[valid-type]

        if target is None:
            continue

        dep_map = dep_map.set(name, target)

    return dep_map


def _format_dependency_contract_error(
    fn: Callable[..., Any],
    report: ValidationReport,
) -> str:
    name = getattr(fn, '__qualname__', None) or getattr(fn, '__name__', None) or '<callable>'
    lines = [
        f'Dependency annotation contract violation for {name}().',
        'Use Inject[T], Param[T], Value[T], or ConfigKey[T] (Lazy only with Inject).',
        'Issues:',
    ]
    for issue_item in report.issues:
        lines.append(_format_dependency_issue(issue_item))
    return '\n'.join(lines)


def _dependency_contract_error(
    fn: Callable[..., Any],
    report: ValidationReport,
    *,
    diagnostics: Optional[Mapping[str, Any]] = None,
) -> ContractError:
    message = _format_dependency_contract_error(fn, report)
    if diagnostics:
        return ContractError(message, diagnostics=diagnostics)
    return ContractError(message)


def _format_dependency_issue(issue_item: ValidationIssue) -> str:
    code = issue_item.code or 'DI-COMP-DEP'
    message = issue_item.message
    hint = _MARKER_FIX_HINTS.get(code)
    if hint:
        message = f'{message} {hint}'
    return f'- {code}: {message}'


def _normalize_marker_mode(value: Any) -> str:
    if value is True:
        return _MARKER_MODE_STRICT
    if value is False or value is None:
        return _MARKER_MODE_OFF
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ('warn', 'warning'):
            return _MARKER_MODE_WARN
        if lowered in ('strict', 'error', 'on', 'true'):
            return _MARKER_MODE_STRICT
        if lowered in ('off', 'false', 'none', 'disable', 'disabled'):
            return _MARKER_MODE_OFF
    raise ValueError('strict_markers must be bool or "warn"')


def _marker_coverage(fn: Callable[..., Any]) -> dict:
    sig = _cached_signature(fn)
    hints = get_type_hints_cached(fn)
    total = 0
    marked = 0
    missing = 0
    unmarked = 0

    for name, param in sig.parameters.items():
        if name in ('self', 'cls'):
            continue
        if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        total += 1
        if name not in hints:
            missing += 1
            continue
        spec = markers.parse_param_annotation(name, hints[name])
        if spec.kind in (
            markers.KIND_INJECT,
            markers.KIND_PARAM,
            markers.KIND_VALUE,
            markers.KIND_CONFIG,
        ):
            marked += 1
        else:
            unmarked += 1

    coverage = (marked / total) if total else 1.0
    return {
        'total': total,
        'marked': marked,
        'missing': missing,
        'unmarked': unmarked,
        'coverage': coverage,
    }

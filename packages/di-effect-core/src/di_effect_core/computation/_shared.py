"""Shared helpers for computation dependency metadata.

Responsibility: Marker validation and dependency metadata helpers for consistent behavior.
Usage: Internal to di_effect_core.computation.
Boundary: No public API; not for external use.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional

from di_effect_compat.cache import cache
from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import MapBackendSelection
from di_effect_compat.map_backend import map_backend
from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.markers.kinds import KIND_CONFIG
from di_effect_core.markers.kinds import KIND_INJECT
from di_effect_core.markers.kinds import KIND_PARAM
from di_effect_core.markers.kinds import KIND_VALUE
from di_effect_core.markers.spec import parse_param_annotation
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.typing.type_hints import get_type_hints_cached

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_MARKER_FIX_HINTS = {
    'DI-COMP-DEP-001': 'Fix: add a type annotation and wrap with Param[...] or Inject[...].',
    'DI-COMP-DEP-002': (
        'Fix: wrap the annotation with Inject[...], Param[...], Value[...], or ConfigKey[...].'
    ),
    'DI-COMP-DEP-003': 'Fix: use Inject[Type] with a concrete type.',
    'DI-COMP-DEP-004': 'Fix: use Value[...] or ConfigKey[...] for primitive types.',
    'DI-COMP-DEP-005': 'Fix: use Lazy[Inject[T]] for lazy dependencies.',
}

_MARKER_MODE_OFF = 'off'
_MARKER_MODE_WARN = 'warn'
_MARKER_MODE_STRICT = 'strict'

# ============================================================================
# Private Helpers
# ============================================================================


@cache
def _cached_signature(fn: Callable) -> inspect.Signature:
    """Return cached callable signature.

    Args:
        fn (Callable): Input fn.

    Returns:
        inspect.Signature: Computed result.
    """
    return inspect.signature(fn)


def _infer_dep_map(
    fn: Callable[..., Any],
    *,
    selection: Optional[MapBackendSelection] = None,
) -> MapBackend:
    """Build a MapBackend of {param_name: target_type} from annotated params of *fn*.

    Args:
        fn (Callable[..., Any]): Input fn.
        selection (Optional[MapBackendSelection]): Input selection.

    Returns:
        MapBackend: Computed result.
    """
    sig = _cached_signature(fn)
    hints = get_type_hints_cached(fn)

    dep_map = map_backend(selection=selection)
    for name, param in sig.parameters.items():
        if name in ('self', 'cls'):
            continue
        if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        if name not in hints:
            continue

        param_type = hints[name]
        spec = parse_param_annotation(name, param_type)
        if spec.kind not in (KIND_INJECT, KIND_VALUE, KIND_CONFIG):
            continue

        target = spec.target
        if spec.kind == KIND_INJECT and spec.lazy and isinstance(target, type):
            target = Lazy[target]  # type: ignore[valid-type]

        if target is None:
            continue

        dep_map = dep_map.set(name, target)

    return dep_map


def _format_dependency_contract_error(
    fn: Callable[..., Any],
    report: ValidationReport,
) -> str:
    """Format a human-readable error message from a validation report.

    Args:
        fn (Callable[..., Any]): Input fn.
        report (ValidationReport): Input report.

    Returns:
        str: Computed result.
    """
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
    """Create a ContractError from a validation report with optional diagnostics.

    Args:
        fn (Callable[..., Any]): Input fn.
        report (ValidationReport): Input report.
        diagnostics (Optional[Mapping[str, Any]]): Input diagnostics.

    Returns:
        ContractError: Computed result.
    """
    message = _format_dependency_contract_error(fn, report)
    if diagnostics:
        return ContractError(message, diagnostics=diagnostics)
    return ContractError(message)


def _format_dependency_issue(issue_item: ValidationIssue) -> str:
    """Format a single ValidationIssue as ``- CODE: message [hint]``.

    Args:
        issue_item (ValidationIssue): Input issue item.

    Returns:
        str: Computed result.
    """
    code = issue_item.code or 'DI-COMP-DEP'
    message = issue_item.message
    hint = _MARKER_FIX_HINTS.get(code)
    if hint:
        message = f'{message} {hint}'
    return f'- {code}: {message}'


def _normalize_marker_mode(value: Any) -> str:
    """Normalize *value* (bool, str, or None) into 'off', 'warn', or 'strict'.

    Args:
        value (Any): Input value.

    Returns:
        str: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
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
    """Compute marker annotation coverage stats for *fn*'s parameters.

    Args:
        fn (Callable[..., Any]): Input fn.

    Returns:
        dict: Computed result.
    """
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
        spec = parse_param_annotation(name, hints[name])
        if spec.kind in (
            KIND_INJECT,
            KIND_PARAM,
            KIND_VALUE,
            KIND_CONFIG,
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

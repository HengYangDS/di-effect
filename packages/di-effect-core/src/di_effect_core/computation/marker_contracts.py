"""Computation marker contracts and dependency annotation helpers.

Responsibility: Normalize marker policy and interpret dependency annotations for computations.
Usage: Import from computation and injector flows that enforce dependency marker contracts.
Boundary: No computation execution or injector orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
from annotationlib import Format
from collections.abc import Callable
from collections.abc import Iterator
from collections.abc import Mapping

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.markers.kinds import KIND_CONFIG
from di_effect_core.markers.kinds import KIND_INJECT
from di_effect_core.markers.kinds import KIND_PARAM
from di_effect_core.markers.kinds import KIND_VALUE
from di_effect_core.markers.spec import parse_param_annotation
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import MapBackendSelection
from di_effect_core.runtime.maps.backend import map_backend
from di_effect_core.typing.dynamic import as_dynamic
from di_effect_core.typing.type_hints import get_type_hints_cached

# ============================================================================
# Types and Constants
# ============================================================================

_MARKER_FIX_HINTS = {
    "DI-COMP-DEP-001": "Fix: add a type annotation and wrap with Param[...] or Inject[...].",
    "DI-COMP-DEP-002": (
        "Fix: wrap the annotation with Inject[...], Param[...], Value[...], or ConfigKey[...]."
    ),
    "DI-COMP-DEP-003": "Fix: use Inject[Type] with a concrete type.",
    "DI-COMP-DEP-004": "Fix: use Value[...] or ConfigKey[...] for primitive types.",
    "DI-COMP-DEP-005": "Fix: use Lazy[Inject[T]] for lazy dependencies.",
}
MARKER_MODE_OFF = "off"
MARKER_MODE_WARN = "warn"
MARKER_MODE_STRICT = "strict"

# ============================================================================
# Public API
# ============================================================================


def injectable_parameters(fn: Callable[..., object]) -> Iterator[tuple[str, object]]:
    """Yield each parameter that the dependency rules read, with its type hint.

    The one walk of a callable's parameters: not ``self`` or ``cls``, not variadic. A parameter
    without a hint is yielded with ``inspect.Parameter.empty``.
    """
    hints = get_type_hints_cached(fn)
    signature = inspect.signature(fn, annotation_format=Format.FORWARDREF)
    for name, param in signature.parameters.items():
        if name in ("self", "cls"):
            continue
        if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        yield name, hints.get(name, inspect.Parameter.empty)


def dependency_items(
    dep: Mapping[str, object] | MapBackend[str, object],
) -> tuple[tuple[str, object], ...]:
    """Return the items of a dependency mapping in the one resolution order, by parameter name."""
    return tuple(sorted(dep.items(), key=lambda item: item[0]))


def infer_dependency_map(
    fn: Callable[..., object],
    *,
    selection: MapBackendSelection | None = None,
) -> MapBackend:
    """Build a MapBackend of ``{param_name: target_type}`` from annotated params."""
    dep_map = map_backend(selection=selection)
    for name, param_type in injectable_parameters(fn):
        if param_type is inspect.Parameter.empty:
            continue
        spec = parse_param_annotation(name, param_type)
        if spec.kind not in (KIND_INJECT, KIND_VALUE, KIND_CONFIG):
            continue

        target = spec.target
        if spec.kind == KIND_INJECT and spec.lazy and isinstance(target, type):
            target = as_dynamic(Lazy)[target]

        if target is None:
            continue

        dep_map = dep_map.set(name, target)

    return dep_map


def format_dependency_contract_error(
    fn: Callable[..., object],
    report: ValidationReport,
) -> str:
    """Format a human-readable error message from a validation report."""
    name = getattr(fn, "__qualname__", None) or getattr(fn, "__name__", None) or "<callable>"
    lines = [
        f"Dependency annotation contract violation for {name}().",
        "Use Inject[T], Param[T], Value[T], or ConfigKey[T] (Lazy only with Inject).",
        "Issues:",
    ]
    lines.extend(_format_dependency_issue(issue_item) for issue_item in report.issues)
    return "\n".join(lines)


def build_dependency_contract_error(
    fn: Callable[..., object],
    report: ValidationReport,
    *,
    diagnostics: Mapping[str, object] | None = None,
) -> ContractError:
    """Create a ContractError from a validation report with optional diagnostics."""
    message = format_dependency_contract_error(fn, report)
    if diagnostics:
        return ContractError(message, diagnostics=diagnostics)
    return ContractError(message)


def normalize_marker_mode(value: object) -> str:
    """Normalize *value* into ``off``, ``warn``, or ``strict``."""
    if value is True:
        return MARKER_MODE_STRICT
    if value is False or value is None:
        return MARKER_MODE_OFF
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("warn", "warning"):
            return MARKER_MODE_WARN
        if lowered in ("strict", "error", "on", "true"):
            return MARKER_MODE_STRICT
        if lowered in ("off", "false", "none", "disable", "disabled"):
            return MARKER_MODE_OFF
    raise ValueError('strict_markers must be bool or "warn"')


def marker_coverage(fn: Callable[..., object]) -> dict:
    """Compute marker annotation coverage stats for *fn*'s parameters."""
    total = 0
    marked = 0
    missing = 0
    unmarked = 0

    for name, param_type in injectable_parameters(fn):
        total += 1
        if param_type is inspect.Parameter.empty:
            missing += 1
            continue
        spec = parse_param_annotation(name, param_type)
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
        "total": total,
        "marked": marked,
        "missing": missing,
        "unmarked": unmarked,
        "coverage": coverage,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _format_dependency_issue(issue_item: ValidationIssue) -> str:
    """Format a single ValidationIssue as ``- CODE: message [hint]``."""
    code = issue_item.code or "DI-COMP-DEP"
    message = issue_item.message
    hint = _MARKER_FIX_HINTS.get(code)
    if hint:
        message = f"{message} {hint}"
    return f"- {code}: {message}"

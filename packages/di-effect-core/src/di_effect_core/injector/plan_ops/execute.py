"""Plan execution helpers.

Responsibility: Execute plans or interpret computations so execution paths stay unified.
Usage: Use within injector execution paths.
Boundary: No registry mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from collections.abc import Mapping
from typing import TYPE_CHECKING
from typing import Any
from typing import cast

from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.computation.core import Computation
from di_effect_core.events.names import PLAN_RUN
from di_effect_core.events.payloads import plan_event
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.plan_ops.hooks import run_with_hooks
from di_effect_core.injector.resolution import resolution_registry
from di_effect_core.injector.resolve_ops.resolve import make_lazy_instance
from di_effect_core.injector.resolve_ops.resolve import resolve_all
from di_effect_core.injector.resolve_ops.resolve import resolve_dependency
from di_effect_core.injector.resolve_ops.resolve import resolve_precompiled
from di_effect_core.result.base import Result
from di_effect_core.result.predicates import is_result_instance
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import InjectorContext

# ============================================================================
# Types and Constants
# ============================================================================

_PLAN_HOOK_EXCEPTIONS = (
    AttributeError,
    ContractError,
    KeyError,
    LookupError,
    RuntimeError,
    TypeError,
    ValueError,
)

# ============================================================================
# Public API
# ============================================================================


def require_result(value: object) -> Result:
    """Return the value an effect gave the run boundary, or refuse one that is not a Result."""
    if not is_result_instance(value):
        raise ContractError("Computation must return Result")
    return cast("Result", value)


def run_plan(
    injector: "InjectorContext",
    plan: ExecutionPlan,
    overrides: Mapping[str, Any],
    *,
    strict: bool = True,
) -> Result:
    """Execute a precompiled plan with optional compatibility checks for safety."""
    registry = resolution_registry(injector)
    if strict and not plan.is_compatible(
        registry,
        injector._version,
        injector._graph_version,
    ):
        report = plan.compatibility_report(
            registry,
            injector._version,
            injector._graph_version,
        )
        raise ContractError("Execution plan is not compatible with this injector", **report)
    return execute_plan(injector, plan, overrides)


def interpret(
    injector: "InjectorContext",
    computation: Computation,
    overrides: Mapping[str, Any],
) -> Result:
    """Interpret a computation by resolving dependencies and running effects."""
    resolved_dependencies = resolve_all(injector, computation.dep, overrides)
    ctx = dict(resolved_dependencies)
    ctx.update(overrides)

    return run_with_hooks(
        injector,
        computation,
        lambda: require_result(computation.effect.run(ctx)),
    )


def execute_plan(
    injector: "InjectorContext",
    plan: ExecutionPlan,
    overrides: Mapping[str, Any],
) -> Result:
    """Execute a plan with hook emission and error reporting."""
    if not injector.hooks.has_listeners():
        return run_with_hooks(
            injector,
            plan.computation,
            lambda: _run_execution_plan(injector, plan, overrides),
        )
    context = build_hook_context(
        injector._version,
        injector._graph_version,
        [],
        current_scope_name(),
        backend_info=injector._map_backend_info,
    )
    start = time.perf_counter()
    try:
        result = run_with_hooks(
            injector,
            plan.computation,
            lambda: _run_execution_plan(injector, plan, overrides),
        )
    except _PLAN_HOOK_EXCEPTIONS as exc:
        duration_ms = (time.perf_counter() - start) * 1000
        injector.hooks.emit_event(
            plan_event(
                PLAN_RUN,
                plan,
                context,
                duration_ms=duration_ms,
                error=exc,
            )
        )
        raise
    duration_ms = (time.perf_counter() - start) * 1000
    injector.hooks.emit_event(
        plan_event(
            PLAN_RUN,
            plan,
            context,
            duration_ms=duration_ms,
        )
    )
    return result


# ============================================================================
# Private Helpers
# ============================================================================


def _run_execution_plan(
    injector: "InjectorContext",
    plan: ExecutionPlan,
    overrides: Mapping[str, Any],
) -> Result:
    """Run execution plan."""
    if overrides:
        resolved = _resolve_plan_with_overrides(injector, plan, overrides)
        return require_result(plan.computation.effect.run(resolved))
    resolved = _resolve_plan_without_overrides(injector, plan)
    return require_result(plan.computation.effect.run(resolved))


def _resolve_plan_with_overrides(
    injector: "InjectorContext",
    plan: ExecutionPlan,
    overrides: Mapping[str, Any],
) -> dict:
    """Resolve plan dependencies while honoring overrides."""
    resolved: dict = {}
    override_keys = overrides
    for name, dep_key, reg in plan.precompiled:
        if name in override_keys:
            continue
        resolved[name] = resolve_precompiled(injector, dep_key, reg)
    for name, dep_key in plan.lazy:
        if name in override_keys:
            continue
        resolved[name] = make_lazy_instance(injector, dep_key)
    for name, dep_type in plan.dynamic:
        if name in override_keys:
            continue
        resolved[name] = resolve_dependency(injector, dep_type)
    resolved.update(overrides)
    return resolved


def _resolve_plan_without_overrides(
    injector: "InjectorContext",
    plan: ExecutionPlan,
) -> dict:
    """Resolve plan dependencies without overrides."""
    resolved: dict = {}
    for name, dep_key, reg in plan.precompiled:
        resolved[name] = resolve_precompiled(injector, dep_key, reg)
    for name, dep_key in plan.lazy:
        resolved[name] = make_lazy_instance(injector, dep_key)
    for name, dep_type in plan.dynamic:
        resolved[name] = resolve_dependency(injector, dep_type)
    return resolved

"""Plan execution helpers.

Responsibility: Execute plans or interpret computations so execution paths stay unified.
Usage: Use within injector execution paths.
Boundary: No registry mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import TYPE_CHECKING
from typing import Any
from typing import Mapping

from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.computation.core import Computation
from di_effect_core.events.payloads import plan_event
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.plan_ops.hooks import run_with_hooks
from di_effect_core.injector.resolve_ops.resolve import make_lazy_instance
from di_effect_core.injector.resolve_ops.resolve import resolve_all
from di_effect_core.injector.resolve_ops.resolve import resolve_dependency
from di_effect_core.injector.resolve_ops.resolve import resolve_precompiled
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'execute_plan',
    'interpret',
    'run_plan',
]

# ============================================================================
# Types and Constants
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import InjectorContext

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


def run_plan(
    injector: 'InjectorContext',
    plan: ExecutionPlan,
    overrides: Mapping[str, Any],
    *,
    strict: bool = True,
) -> Result:
    """Execute a precompiled plan with optional compatibility checks for safety.

    Args:
        injector (InjectorContext): Injector providing registry and hook context.
        plan (ExecutionPlan): Execution plan to run.
        overrides (Mapping[str, Any]): Dependency overrides by name.
        strict (bool): Whether to enforce plan compatibility before execution.

    Returns:
        Result: Result from executing the plan.

    Raises:
        ContractError: If strict is True and the plan is incompatible.

    Examples:
        >>> result = run_plan(injector, plan, overrides={}, strict=True)
    """
    if strict and not plan.is_compatible(
        injector._registry,
        injector._version,
        injector._graph_version,
    ):
        report = plan.compatibility_report(
            injector._registry,
            injector._version,
            injector._graph_version,
        )
        raise ContractError('Execution plan is not compatible with this injector', **report)
    return execute_plan(injector, plan, overrides)


def interpret(
    injector: 'InjectorContext',
    computation: Computation,
    overrides: Mapping[str, Any],
) -> Result:
    """Interpret a computation by resolving dependencies and running effects.

    Args:
        injector (InjectorContext): Injector providing resolution behavior.
        computation (Computation): Computation to interpret.
        overrides (Mapping[str, Any]): Dependency overrides by name.

    Returns:
        Result: Result produced by the computation effect.

    Examples:
        >>> result = interpret(injector, computation, overrides={})
    """
    resolved_dependencies = resolve_all(injector, computation.dep, overrides)
    ctx = dict(resolved_dependencies)
    ctx.update(overrides)

    return run_with_hooks(
        injector,
        computation,
        lambda: computation.effect.run(ctx),
    )


def execute_plan(
    injector: 'InjectorContext',
    plan: ExecutionPlan,
    overrides: Mapping[str, Any],
) -> Result:
    """Execute a plan with hook emission and error reporting.

    Args:
        injector (InjectorContext): Injector providing hooks and registry context.
        plan (ExecutionPlan): Execution plan to execute.
        overrides (Mapping[str, Any]): Dependency overrides by name.

    Returns:
        Result: Result from the plan execution.

    Raises:
        _PLAN_HOOK_EXCEPTIONS: Raised when the operation fails.

    Examples:
        >>> result = execute_plan(injector, plan, overrides={})
    """
    if not injector._hooks.has_listeners():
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
        injector._hooks.emit_event(
            plan_event(
                'di.plan.run',
                plan,
                context,
                duration_ms=duration_ms,
                error=exc,
            )
        )
        raise
    duration_ms = (time.perf_counter() - start) * 1000
    injector._hooks.emit_event(
        plan_event(
            'di.plan.run',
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
    injector: 'InjectorContext',
    plan: ExecutionPlan,
    overrides: Mapping[str, Any],
) -> Result:
    """Run execution plan.

    Args:
        injector (InjectorContext): Input injector.
        plan (ExecutionPlan): Input plan.
        overrides (Mapping[str, Any]): Override values.

    Returns:
        Result: Computed result.
    """
    if overrides:
        resolved = _resolve_plan_with_overrides(injector, plan, overrides)
        return plan.computation.effect.run(resolved)
    resolved = _resolve_plan_without_overrides(injector, plan)
    return plan.computation.effect.run(resolved)


def _resolve_plan_with_overrides(
    injector: 'InjectorContext',
    plan: ExecutionPlan,
    overrides: Mapping[str, Any],
) -> dict:
    """Resolve plan dependencies while honoring overrides.

    Args:
        injector (InjectorContext): Input injector.
        plan (ExecutionPlan): Input plan.
        overrides (Mapping[str, Any]): Override values.

    Returns:
        dict: Computed result.
    """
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
    injector: 'InjectorContext',
    plan: ExecutionPlan,
) -> dict:
    """Resolve plan dependencies without overrides.

    Args:
        injector (InjectorContext): Input injector.
        plan (ExecutionPlan): Input plan.

    Returns:
        dict: Computed result.
    """
    resolved: dict = {}
    for name, dep_key, reg in plan.precompiled:
        resolved[name] = resolve_precompiled(injector, dep_key, reg)
    for name, dep_key in plan.lazy:
        resolved[name] = make_lazy_instance(injector, dep_key)
    for name, dep_type in plan.dynamic:
        resolved[name] = resolve_dependency(injector, dep_type)
    return resolved

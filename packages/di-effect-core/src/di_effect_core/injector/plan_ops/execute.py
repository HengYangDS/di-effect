"""Plan execution helpers.

Responsibility: Execute plans or interpret computations.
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
from di_effect_core.injector.resolve_ops.resolve import resolve_all
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import current_scope_name

if TYPE_CHECKING:
    from di_effect_core.injector.core import Injector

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
    injector: 'Injector',
    plan: ExecutionPlan,
    overrides: Mapping[str, Any],
    *,
    strict: bool = True,
) -> Result:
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
    injector: 'Injector',
    computation: Computation,
    overrides: Mapping[str, Any],
) -> Result:
    resolved_dependencies = resolve_all(injector, computation.dep, overrides)
    ctx = dict(resolved_dependencies)
    ctx.update(overrides)

    return run_with_hooks(
        injector,
        computation,
        lambda: computation.effect.run(ctx),
    )


def execute_plan(injector: 'Injector', plan: ExecutionPlan, overrides: Mapping[str, Any]) -> Result:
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
    injector: 'Injector',
    plan: ExecutionPlan,
    overrides: Mapping[str, Any],
) -> Result:
    resolve_precompiled = injector._resolve_precompiled
    resolve_dependency = injector._resolve_dependency
    make_lazy_resolver = injector._make_lazy

    if overrides:
        resolved = {}
        override_keys = overrides
        for name, dep_key, reg in plan.precompiled:
            if name in override_keys:
                continue
            resolved[name] = resolve_precompiled(dep_key, reg)
        for name, dep_key in plan.lazy:
            if name in override_keys:
                continue
            resolved[name] = make_lazy_resolver(dep_key)
        for name, dep_type in plan.dynamic:
            if name in override_keys:
                continue
            resolved[name] = resolve_dependency(dep_type)
        resolved.update(overrides)
        return plan.computation.effect.run(resolved)

    resolved = {name: resolve_precompiled(dep_key, reg) for name, dep_key, reg in plan.precompiled}
    if plan.lazy:
        resolved.update({name: make_lazy_resolver(dep_key) for name, dep_key in plan.lazy})
    if plan.dynamic:
        resolved.update({name: resolve_dependency(dep_type) for name, dep_type in plan.dynamic})
    return plan.computation.effect.run(resolved)

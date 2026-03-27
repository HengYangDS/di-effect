"""Hook emission helpers for plan execution.

Responsibility: Emit computation and plan events via hooks so observability is consistent.
Usage: Use to wrap plan execution with hook reporting.
Boundary: No plan compilation or cache management.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import TYPE_CHECKING
from typing import Callable
from typing import Optional

from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.computation.core import Computation
from di_effect_core.events.payloads import computation_event
from di_effect_core.events.payloads import plan_event
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'emit_plan_event',
    'run_with_hooks',
]

# ============================================================================
# Types and Constants
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import InjectorContext

# ============================================================================
# Public API
# ============================================================================


def run_with_hooks(
    injector: 'InjectorContext',
    computation: Computation,
    runner: Callable[[], Result],
) -> Result:
    """Run a computation while emitting hook events.

    Args:
        injector (InjectorContext): Injector providing hook manager and versions.
        computation (Computation): Computation being executed.
        runner (Callable[[], Result]): Zero-arg callable that executes the computation.

    Returns:
        Result: Result returned by the runner.

    Examples:
        >>> result = run_with_hooks(injector, computation, runner)
    """
    if not injector._hooks.has_listeners():
        return runner()
    hook_context = build_hook_context(
        injector._version,
        injector._graph_version,
        [],
        current_scope_name(),
        backend_info=injector._map_backend_info,
    )
    injector._hooks.emit_event(
        computation_event(
            'di.computation.start',
            computation,
            hook_context,
        )
    )
    start = time.perf_counter()
    result = runner()
    duration_ms = (time.perf_counter() - start) * 1000
    injector._hooks.emit_event(
        computation_event(
            'di.computation.end',
            computation,
            hook_context,
            duration_ms=duration_ms,
        )
    )
    return result


def emit_plan_event(
    injector: 'InjectorContext',
    name: str,
    plan: ExecutionPlan,
    *,
    duration_ms: Optional[float] = None,
) -> None:
    """Emit a plan event through the hook system.

    Args:
        injector (InjectorContext): Injector providing hook manager and versions.
        name (str): Event name to emit.
        plan (ExecutionPlan): Execution plan associated with the event.
        duration_ms (Optional[float]): Optional duration to attach to the event.

    Examples:
        >>> emit_plan_event(injector, 'di.plan.compile', plan, duration_ms=12.3)
    """
    if not injector._hooks.has_listeners():
        return
    context = build_hook_context(
        injector._version,
        injector._graph_version,
        [],
        current_scope_name(),
        backend_info=injector._map_backend_info,
    )
    injector._hooks.emit_event(
        plan_event(
            name,
            plan,
            context,
            duration_ms=duration_ms,
        )
    )

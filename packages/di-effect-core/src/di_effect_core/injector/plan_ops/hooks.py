"""Hook emission helpers for plan execution.

Responsibility: Emit computation and plan events via hooks so observability is consistent.
Usage: Use to wrap plan execution with hook reporting.
Boundary: No plan compilation or cache management.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.computation.core import Computation
from di_effect_core.events.names import COMPUTATION_END
from di_effect_core.events.names import COMPUTATION_START
from di_effect_core.events.payloads import computation_event
from di_effect_core.events.payloads import plan_event
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import InjectorContext

# ============================================================================
# Public API
# ============================================================================


def run_with_hooks(
    injector: "InjectorContext",
    computation: Computation,
    runner: Callable[[], Result],
) -> Result:
    """Run a computation while emitting hook events."""
    if not injector.hooks.has_listeners():
        return runner()
    hook_context = build_hook_context(
        injector._version,
        injector._graph_version,
        [],
        current_scope_name(),
        backend_info=injector._map_backend_info,
    )
    injector.hooks.emit_event(
        computation_event(
            COMPUTATION_START,
            computation,
            hook_context,
        )
    )
    start = time.perf_counter()
    result = runner()
    duration_ms = (time.perf_counter() - start) * 1000
    injector.hooks.emit_event(
        computation_event(
            COMPUTATION_END,
            computation,
            hook_context,
            duration_ms=duration_ms,
        )
    )
    return result


def emit_plan_event(
    injector: "InjectorContext",
    name: str,
    plan: ExecutionPlan,
    *,
    duration_ms: float | None = None,
) -> None:
    """Emit a plan event through the hook system."""
    if not injector.hooks.has_listeners():
        return
    context = build_hook_context(
        injector._version,
        injector._graph_version,
        [],
        current_scope_name(),
        backend_info=injector._map_backend_info,
    )
    injector.hooks.emit_event(
        plan_event(
            name,
            plan,
            context,
            duration_ms=duration_ms,
        )
    )

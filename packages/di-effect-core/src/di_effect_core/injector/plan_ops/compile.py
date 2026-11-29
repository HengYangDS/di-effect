"""Plan compilation helpers.

Responsibility: Compile computations into execution plans so execution is repeatable and cacheable.
Usage: Use before plan execution or caching.
Boundary: No execution or cache mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from collections.abc import Callable
from typing import TYPE_CHECKING
from typing import Any

from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.compiler.core import compile_execution_plan
from di_effect_core.computation.core import Computation
from di_effect_core.events.names import PLAN_COMPILE
from di_effect_core.injector.plan_ops.hooks import emit_plan_event
from di_effect_core.injector.plan_ops.markers import prepare_computation
from di_effect_core.injector.resolution import resolution_registry

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import InjectorContext

# ============================================================================
# Public API
# ============================================================================


def compile_spec(
    injector: "InjectorContext",
    computation: Computation | Callable[..., Any],
) -> ExecutionPlan:
    """Compile a computation spec into an execution plan for deterministic execution."""
    computation = prepare_computation(injector, computation)
    plan, _compile_ms = compile_plan(injector, computation)
    return plan


def compile_plan(
    injector: "InjectorContext",
    computation: Computation,
) -> tuple[ExecutionPlan, float]:
    """Compile a computation into an execution plan and capture timing."""
    start = time.perf_counter()
    plan = compile_execution_plan(
        computation,
        registry=resolution_registry(injector),
        registry_version=injector._version,
        graph_version=injector._graph_version,
    )
    compile_ms = (time.perf_counter() - start) * 1000
    emit_plan_event(injector, PLAN_COMPILE, plan, duration_ms=compile_ms)
    return plan, compile_ms

"""Plan compilation helpers.

Responsibility: Compile computations into execution plans so execution is repeatable and cacheable.
Usage: Use before plan execution or caching.
Boundary: No execution or cache mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Tuple
from typing import Union

from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.compiler.core import compile_execution_plan
from di_effect_core.computation.core import Computation
from di_effect_core.injector.plan_ops.hooks import emit_plan_event
from di_effect_core.injector.plan_ops.markers import prepare_computation

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'compile_plan',
    'compile_spec',
]

# ============================================================================
# Types and Constants
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import InjectorContext

# ============================================================================
# Public API
# ============================================================================


def compile_spec(
    injector: 'InjectorContext',
    computation: Union[Computation, Callable[..., Any]],
) -> ExecutionPlan:
    """Compile a computation spec into an execution plan for deterministic execution.

    Args:
        injector (InjectorContext): Injector providing registry and graph context.
        computation (Union[Computation, Callable[..., Any]]): Computation or callable to compile.

    Returns:
        ExecutionPlan: Execution plan for the computation.

    Examples:
        >>> plan = compile_spec(injector, computation)
    """
    computation = prepare_computation(injector, computation)
    plan, _compile_ms = compile_plan(injector, computation)
    return plan


def compile_plan(
    injector: 'InjectorContext',
    computation: Computation,
) -> Tuple[ExecutionPlan, float]:
    """Compile a computation into an execution plan and capture timing.

    Args:
        injector (InjectorContext): Injector providing registry and graph context.
        computation (Computation): Computation to compile.

    Returns:
        Tuple[ExecutionPlan, float]: Tuple of (ExecutionPlan, compilation_time_ms).

    Examples:
        >>> plan, duration_ms = compile_plan(injector, computation)
    """
    start = time.perf_counter()
    plan = compile_execution_plan(
        computation,
        registry=injector._registry,
        registry_version=injector._version,
        graph_version=injector._graph_version,
    )
    compile_ms = (time.perf_counter() - start) * 1000
    emit_plan_event(injector, 'di.plan.compile', plan, duration_ms=compile_ms)
    return plan, compile_ms

"""Plan compilation helpers.

Responsibility: Compile computations into execution plans.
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

if TYPE_CHECKING:
    from di_effect_core.injector.core import Injector

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'compile_plan',
    'compile_spec',
]

# ============================================================================
# Public API
# ============================================================================


def compile_spec(
    injector: 'Injector',
    computation: Union[Computation, Callable[..., Any]],
) -> ExecutionPlan:
    computation = prepare_computation(injector, computation)
    plan, _compile_ms = compile_plan(injector, computation)
    return plan


def compile_plan(injector: 'Injector', computation: Computation) -> Tuple[ExecutionPlan, float]:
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

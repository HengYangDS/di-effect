"""Execution helpers for injector composition.

Responsibility: Coordinate planning and execution helpers on an injector context.
Usage: Used by Injector to compile, run, and emit plan events.
Boundary: No registry mutation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.computation.core import Computation
from di_effect_core.injector.config import ResolutionMetrics
from di_effect_core.injector.plan_cache.core import _PlanCacheEntry
from di_effect_core.injector.plan_cache.ops import emit_plan_cache_event
from di_effect_core.injector.plan_ops.cache import comp_cache_key
from di_effect_core.injector.plan_ops.compile import compile_plan
from di_effect_core.injector.plan_ops.compile import compile_spec
from di_effect_core.injector.plan_ops.execute import execute_plan
from di_effect_core.injector.plan_ops.execute import interpret
from di_effect_core.injector.plan_ops.execute import run_plan
from di_effect_core.injector.plan_ops.hooks import emit_plan_event
from di_effect_core.injector.plan_ops.hooks import run_with_hooks
from di_effect_core.injector.plan_ops.markers import prepare_computation
from di_effect_core.injector.plan_ops.markers import require_markers
from di_effect_core.injector.plan_ops.run import run
from di_effect_core.injector.plan_ops.run import run_computation
from di_effect_core.injector.plan_ops.run import run_with_metrics
from di_effect_core.injector.protocols import InjectorContext
from di_effect_core.result.base import Result

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Executor',
]

# ============================================================================
# Public API
# ============================================================================


class Executor:
    """Plan execution helpers bound to an injector context."""

    def __init__(self, ctx: InjectorContext) -> None:
        """Initialize execution helpers.

        Args:
            ctx: Injector context.
        """
        self._ctx = ctx

    def run(
        self,
        computation: Union[Computation, Callable[..., Any]],
        overrides: Mapping[str, Any],
    ) -> Result:
        """Run a computation with dependency resolution."""
        return run(self._ctx, computation, overrides)

    def run_with_metrics(
        self,
        computation: Union[Computation, Callable[..., Any]],
        overrides: Mapping[str, Any],
    ) -> Tuple[Result, ResolutionMetrics]:
        """Run a computation and capture resolution metrics."""
        return run_with_metrics(self._ctx, computation, overrides)

    def compile_spec(self, computation: Union[Computation, Callable[..., Any]]) -> ExecutionPlan:
        """Compile a computation into an execution plan."""
        return compile_spec(self._ctx, computation)

    def run_plan(
        self,
        plan: ExecutionPlan,
        overrides: Optional[Mapping[str, Any]] = None,
        *,
        strict: bool = True,
    ) -> Result:
        """Execute a compiled execution plan."""
        return run_plan(self._ctx, plan, overrides or {}, strict=strict)

    def interpret(
        self,
        computation: Computation,
        overrides: Mapping[str, Any],
    ) -> Result:
        """Interpret a computation into a plan."""
        return interpret(self._ctx, computation, overrides)

    def execute_plan(
        self,
        plan: ExecutionPlan,
        overrides: Mapping[str, Any],
    ) -> Result:
        """Execute a compiled plan."""
        return execute_plan(self._ctx, plan, overrides)

    def compile_plan(self, computation: Computation) -> Tuple[ExecutionPlan, float]:
        """Compile a resolution plan."""
        return compile_plan(self._ctx, computation)

    def run_computation(
        self,
        computation: Computation,
        overrides: Mapping[str, Any],
        *,
        comp_key: object,
        entry: Optional[_PlanCacheEntry] = None,
    ) -> Tuple[Result, float]:
        """Run a computation with resolved deps."""
        return run_computation(
            self._ctx,
            computation,
            overrides,
            comp_key=comp_key,
            entry=entry,
        )

    def run_with_hooks(
        self,
        computation: Computation,
        runner: Callable[[], Result],
    ) -> Result:
        """Run computation and emit hooks."""
        return run_with_hooks(self._ctx, computation, runner)

    def comp_cache_key(self, computation: Computation) -> object:
        """Build computation cache key."""
        return comp_cache_key(self._ctx, computation)

    def prepare_computation(
        self,
        computation: Union[Computation, Callable[..., Any]],
    ) -> Computation:
        """Prepare computation inputs."""
        return prepare_computation(self._ctx, computation)

    def require_markers(self, computation: Computation) -> None:
        """Require dependency markers."""
        return require_markers(self._ctx, computation)

    def emit_plan_event(
        self,
        name: str,
        plan: ExecutionPlan,
        *,
        duration_ms: Optional[float] = None,
    ) -> None:
        """Emit a plan event."""
        return emit_plan_event(self._ctx, name, plan, duration_ms=duration_ms)

    def emit_plan_cache_event(
        self,
        name: str,
        *,
        removed: int,
        remaining: int,
        mode: str,
        plan_ids: List[str],
        reason: str,
    ) -> None:
        """Emit a plan cache event."""
        return emit_plan_cache_event(
            self._ctx,
            name,
            removed=removed,
            remaining=remaining,
            mode=mode,
            plan_ids=plan_ids,
            reason=reason,
        )

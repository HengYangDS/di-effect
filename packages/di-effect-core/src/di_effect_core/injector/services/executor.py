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
            ctx (InjectorContext): Injector context.
        """
        self._ctx = ctx

    def run(
        self,
        computation: Union[Computation, Callable[..., Any]],
        overrides: Mapping[str, Any],
    ) -> Result:
        """Run a computation with dependency resolution.

        Args:
            computation (Union[Computation, Callable[..., Any]]): Computation or callable to run.
            overrides (Mapping[str, Any]): Dependency overrides for the run.

        Returns:
            Result: Execution result.
        """
        return run(self._ctx, computation, overrides)

    def run_with_metrics(
        self,
        computation: Union[Computation, Callable[..., Any]],
        overrides: Mapping[str, Any],
    ) -> Tuple[Result, ResolutionMetrics]:
        """Run a computation and capture resolution metrics.

        Args:
            computation (Union[Computation, Callable[..., Any]]): Computation or callable to run.
            overrides (Mapping[str, Any]): Dependency overrides for the run.

        Returns:
            Tuple[Result, ResolutionMetrics]: Execution result and collected resolution metrics.
        """
        return run_with_metrics(self._ctx, computation, overrides)

    def compile_spec(self, computation: Union[Computation, Callable[..., Any]]) -> ExecutionPlan:
        """Compile a computation into an execution plan.

        Args:
            computation (Union[Computation, Callable[..., Any]]): Computation or callable to plan.

        Returns:
            ExecutionPlan: Compiled execution plan.
        """
        return compile_spec(self._ctx, computation)

    def run_plan(
        self,
        plan: ExecutionPlan,
        overrides: Optional[Mapping[str, Any]] = None,
        *,
        strict: bool = True,
    ) -> Result:
        """Execute a compiled execution plan.

        Args:
            plan (ExecutionPlan): Compiled plan to execute.
            overrides (Optional[Mapping[str, Any]]): Optional dependency overrides.
            strict (bool): Whether to enforce strict execution checks.

        Returns:
            Result: Execution result.
        """
        return run_plan(self._ctx, plan, overrides or {}, strict=strict)

    def interpret(
        self,
        computation: Computation,
        overrides: Mapping[str, Any],
    ) -> Result:
        """Interpret a computation into a plan.

        Args:
            computation (Computation): Computation to interpret.
            overrides (Mapping[str, Any]): Dependency overrides for interpretation.

        Returns:
            Result: Interpretation result.
        """
        return interpret(self._ctx, computation, overrides)

    def execute_plan(
        self,
        plan: ExecutionPlan,
        overrides: Mapping[str, Any],
    ) -> Result:
        """Execute a compiled plan.

        Args:
            plan (ExecutionPlan): Compiled plan to execute.
            overrides (Mapping[str, Any]): Dependency overrides for plan execution.

        Returns:
            Result: Execution result.
        """
        return execute_plan(self._ctx, plan, overrides)

    def compile_plan(self, computation: Computation) -> Tuple[ExecutionPlan, float]:
        """Compile a resolution plan.

        Args:
            computation (Computation): Computation to compile.

        Returns:
            Tuple[ExecutionPlan, float]: Compiled plan and compile duration in milliseconds.
        """
        return compile_plan(self._ctx, computation)

    def run_computation(
        self,
        computation: Computation,
        overrides: Mapping[str, Any],
        *,
        comp_key: object,
        entry: Optional[_PlanCacheEntry] = None,
    ) -> Tuple[Result, float]:
        """Run a computation with resolved deps.

        Args:
            computation (Computation): Computation to execute.
            overrides (Mapping[str, Any]): Dependency overrides for execution.
            comp_key (object): Cache key for the computation.
            entry (Optional[_PlanCacheEntry]): Optional cached plan entry.

        Returns:
            Tuple[Result, float]: Execution result and execution duration in milliseconds.
        """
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
        """Run computation and emit hooks.

        Args:
            computation (Computation): Computation being executed.
            runner (Callable[[], Result]): Runner callable that performs execution.

        Returns:
            Result: Execution result.
        """
        return run_with_hooks(self._ctx, computation, runner)

    def comp_cache_key(self, computation: Computation) -> object:
        """Build computation cache key.

        Args:
            computation (Computation): Computation to key.

        Returns:
            object: Cache key for the computation.
        """
        return comp_cache_key(self._ctx, computation)

    def prepare_computation(
        self,
        computation: Union[Computation, Callable[..., Any]],
    ) -> Computation:
        """Prepare computation inputs.

        Args:
            computation (Union[Computation, Callable[..., Any]]): Computation or callable input.

        Returns:
            Computation: Prepared computation object.
        """
        return prepare_computation(self._ctx, computation)

    def require_markers(self, computation: Computation) -> None:
        """Require dependency markers.

        Args:
            computation (Computation): Computation that must expose dependency markers.
        """
        return require_markers(self._ctx, computation)

    def emit_plan_event(
        self,
        name: str,
        plan: ExecutionPlan,
        *,
        duration_ms: Optional[float] = None,
    ) -> None:
        """Emit a plan event.

        Args:
            name (str): Event name.
            plan (ExecutionPlan): Plan associated with the event.
            duration_ms (Optional[float]): Optional event duration in milliseconds.
        """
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
        """Emit a plan cache event.

        Args:
            name (str): Event name.
            removed (int): Number of removed cache entries.
            remaining (int): Number of remaining cache entries.
            mode (str): Cache prune mode.
            plan_ids (List[str]): Plan identifiers affected by the event.
            reason (str): Reason for the cache event.
        """
        return emit_plan_cache_event(
            self._ctx,
            name,
            removed=removed,
            remaining=remaining,
            mode=mode,
            plan_ids=plan_ids,
            reason=reason,
        )

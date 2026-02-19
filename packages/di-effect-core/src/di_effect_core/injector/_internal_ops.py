"""Injector internal helper operations mixin.

Responsibility: Provide internal helper wrappers for Injector execution flow.
Usage: Internal only; used by plan and resolution helpers.
Boundary: No direct registry mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Type
from typing import Union
from typing import cast

from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.computation.core import Computation
from di_effect_core.injector.plan_cache.ops import _plan_cache_prune
from di_effect_core.injector.plan_cache.ops import emit_plan_cache_event
from di_effect_core.injector.plan_ops.cache import comp_cache_key
from di_effect_core.injector.plan_ops.compile import compile_plan
from di_effect_core.injector.plan_ops.execute import execute_plan
from di_effect_core.injector.plan_ops.execute import interpret
from di_effect_core.injector.plan_ops.hooks import emit_plan_event
from di_effect_core.injector.plan_ops.hooks import run_with_hooks
from di_effect_core.injector.plan_ops.markers import prepare_computation
from di_effect_core.injector.plan_ops.markers import require_markers
from di_effect_core.injector.plan_ops.run import run_computation
from di_effect_core.injector.resolve_ops.factory import build_ctor_factory
from di_effect_core.injector.resolve_ops.factory import create_instance
from di_effect_core.injector.resolve_ops.resolve import make_lazy_instance
from di_effect_core.injector.resolve_ops.resolve import resolve_dependency
from di_effect_core.injector.resolve_ops.resolve import resolve_precompiled
from di_effect_core.injector.resolve_ops.resolve import resolve_registered
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.registration import Registration
from di_effect_core.result.base import Result

if TYPE_CHECKING:
    from di_effect_core.injector.core import Injector
    from di_effect_core.injector.plan_cache import _PlanCacheEntry

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


class _InternalOps:
    """Internal helper methods for Injector implementations."""

    # Internal Helpers
    def _as_injector(self) -> 'Injector':
        return cast('Injector', self)

    def _create_instance(self, _key: DepKey, reg: Registration) -> Any:
        """Create instance from a registration."""
        return create_instance(self._as_injector(), _key, reg)

    def _resolve_dependency(self, dep_type: Any) -> Any:
        """Resolve a dependency value."""
        return resolve_dependency(self._as_injector(), dep_type)

    def _make_lazy(self, dep_key: DepKey) -> Any:
        """Build a lazy dependency wrapper."""
        return make_lazy_instance(self._as_injector(), dep_key)

    def _resolve_precompiled(self, key: DepKey, reg: Registration) -> Any:
        """Resolve a precompiled plan."""
        return resolve_precompiled(self._as_injector(), key, reg)

    def _resolve_registered(
        self,
        key: DepKey,
        reg: Registration,
        *,
        stack: Tuple[DepKey, ...],
    ) -> Any:
        """Resolve a registered dependency."""
        return resolve_registered(self._as_injector(), key, reg, stack=stack)

    def _interpret(self, computation: Computation, **overrides: Any) -> Result:
        """Interpret a computation into a plan."""
        return interpret(self._as_injector(), computation, overrides)

    def _compile_plan(self, computation: Computation) -> Tuple[ExecutionPlan, float]:
        """Compile a resolution plan."""
        return compile_plan(self._as_injector(), computation)

    def _execute_plan(
        self,
        plan: ExecutionPlan,
        overrides: Mapping[str, Any],
    ) -> Result:
        """Execute a compiled plan."""
        return execute_plan(self._as_injector(), plan, overrides)

    def _run_computation(
        self,
        computation: Computation,
        overrides: Mapping[str, Any],
        *,
        comp_key: object,
        entry: Optional['_PlanCacheEntry'] = None,
    ) -> Tuple[Result, float]:
        """Run a computation with resolved deps."""
        return run_computation(
            self._as_injector(),
            computation,
            overrides,
            comp_key=comp_key,
            entry=entry,
        )

    def _run_with_hooks(
        self,
        computation: Computation,
        runner: Callable[[], Result],
    ) -> Result:
        """Run computation and emit hooks."""
        return run_with_hooks(self._as_injector(), computation, runner)

    def _comp_cache_key(self, computation: Computation) -> object:
        """Build computation cache key."""
        return comp_cache_key(self._as_injector(), computation)

    def _plan_cache_prune(self, *, strict: Optional[bool], reason: str) -> dict:
        """Prune the plan cache."""
        return _plan_cache_prune(self._as_injector(), strict=strict, reason=reason)

    def _emit_plan_event(
        self,
        name: str,
        plan: ExecutionPlan,
        *,
        duration_ms: Optional[float] = None,
    ) -> None:
        """Emit a plan event."""
        return emit_plan_event(self._as_injector(), name, plan, duration_ms=duration_ms)

    def _emit_plan_cache_event(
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
            self._as_injector(),
            name,
            removed=removed,
            remaining=remaining,
            mode=mode,
            plan_ids=plan_ids,
            reason=reason,
        )

    def _build_ctor_factory(
        self,
        cls: Type[Any],
    ) -> Tuple[Callable[[], Any], Mapping[str, Any]]:
        """Build a constructor factory."""
        return build_ctor_factory(self._as_injector(), cls)

    def _prepare_computation(
        self,
        computation: Union[Computation, Callable[..., Any]],
    ) -> Computation:
        """Prepare computation inputs."""
        return prepare_computation(self._as_injector(), computation)

    def _require_markers(self, computation: Computation) -> None:
        """Require dependency markers."""
        return require_markers(self._as_injector(), computation)

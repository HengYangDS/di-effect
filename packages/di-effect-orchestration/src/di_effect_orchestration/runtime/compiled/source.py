"""Compiled orchestration source wrapper.

Responsibility: expose one compiled orchestration plan plus executable task bindings.
Usage: import ``CompiledOrchestrationSource`` from orchestration runtime and provider adapters.
Boundary: immutable compiled-source contract only; authoring-spec state is compiled away.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from types import MappingProxyType
from typing import cast

from attrs import field
from attrs import frozen

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_orchestration.runtime.compiled.plan import CompiledOrchestrationPlan

# ============================================================================
# Public API
# ============================================================================


@frozen
class CompiledOrchestrationSource:
    """Reusable adapter input bundling compiled plan semantics with task callables."""

    plan: CompiledOrchestrationPlan
    _task_callables: Mapping[str, object] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Validate compiled-source fields."""
        if not isinstance(self.plan, CompiledOrchestrationPlan):
            raise TypeError('plan must be a compiled orchestration plan')
        callables: dict[str, Callable[..., object]] = {}
        for task_name, task_callable in dict(self._task_callables or {}).items():
            normalized_name = normalize_non_empty_str(task_name, field='task name')
            if normalized_name in callables:
                msg = f'duplicate task callable binding: {normalized_name}'
                raise ValueError(msg)
            if not callable(task_callable):
                raise TypeError('task callable bindings must be callable')
            callables[normalized_name] = cast('Callable[..., object]', task_callable)

        plan_task_names = _plan_task_names(self.plan)
        missing = tuple(name for name in plan_task_names if name not in callables)
        extras = tuple(sorted(name for name in callables if name not in plan_task_names))
        if missing or extras:
            msg = (
                'task callable bindings must match compiled plan tasks; '
                f'missing={missing} extra={extras}'
            )
            raise ValueError(msg)

        object.__setattr__(
            self,
            '_task_callables',
            MappingProxyType({name: callables[name] for name in plan_task_names}),
        )

    def to_payload(self) -> Mapping[str, object]:
        """Return the compiled plan payload."""
        return self.plan.to_payload()

    def callable_for_task(self, name: str) -> Callable[..., object]:
        """Return the executable callable bound to one compiled task name."""
        return cast(
            'Callable[..., object]',
            self._task_callables[normalize_non_empty_str(name, field='task name')],
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _plan_task_names(plan: CompiledOrchestrationPlan) -> tuple[str, ...]:
    """Return canonical task names for one compiled plan."""
    return tuple(task.name for task in plan.ordered_tasks())

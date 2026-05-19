"""Private pre-commit semantic step builders."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

from _hook.planning.steps import _build_hook_step
from _hook.planning.steps import _HookStep
from _hook.planning.steps import _HookStepRuntime

# ============================================================================
# Private Helpers
# ============================================================================


def _semantic_routing_step(*, enabled: bool, detail: str) -> _HookStep:
    """Return the semantic skill-routing step for one pre-commit plan."""
    return _build_hook_step(
        step_id='skill_activation_routing',
        label='skill activation routing',
        group='semantic',
        enabled=enabled,
        detail=detail,
        stage_key='hook_stage',
        runtime=_HookStepRuntime(host_safe=True, shared_shadow_safe=True),
    )


def _pre_commit_hook_step(
    *,
    enabled: bool,
    detail: str,
    host_safe: Callable[[str], bool],
) -> _HookStep:
    """Return the scoped pre-commit execution step for one plan."""
    return _build_hook_step(
        step_id='pre_commit_hook_stage',
        label='pre-commit hook stage',
        group='semantic',
        enabled=enabled,
        detail=detail,
        stage_key='hook_stage',
        runtime=_HookStepRuntime(
            host_safe=host_safe('pre_commit_hook_stage'),
            shared_shadow_safe=True,
        ),
    )
